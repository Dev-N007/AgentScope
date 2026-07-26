import time
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry import trace

from app.config import settings
from app.db import get_db, init_db
import app.models as models
import app.schemas as schemas
from app.otel import (
    tracer,
    otel_logger,
    request_counter,
    error_counter,
    active_users_counter
)
from app.agent import execute_agent

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables on startup
    init_db()
    otel_logger.info("AgentScope backend startup complete.")
    yield
    otel_logger.info("AgentScope backend shutting down.")

app = FastAPI(
    title="AgentScope Observability Backend",
    description="FastAPI service instrumented with OpenTelemetry, powering AgentScope.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In development, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Apply FastAPI OpenTelemetry Auto-Instrumentation
try:
    FastAPIInstrumentor.instrument_app(app)
    logging.getLogger("agentscope-backend").info("FastAPI OpenTelemetry auto-instrumentation loaded.")
except Exception as e:
    logging.getLogger("agentscope-backend").error(f"Failed to load FastAPI OTel instrumentor: {e}")


@app.post("/api/chat", response_model=schemas.ChatResponse)
async def chat_endpoint(request: schemas.ChatRequest, db: Session = Depends(get_db)):
    """
    Core interactive endpoint. Runs agent tools, executes Gemini,
    saves history to database, and records OTel metrics/traces.
    """
    request_counter.add(1, {"endpoint": "/api/chat"})
    active_users_counter.add(1)
    
    # Get current trace context from FastAPI instrumentor
    current_span = trace.get_current_span()
    trace_context = current_span.get_span_context()
    trace_id = format(trace_context.trace_id, "032x") if trace_context.is_valid else "00000000000000000000000000000000"
    
    start_time = time.time()
    
    try:
        # DB simulated failure check
        if settings.SIMULATE_DATABASE_FAIL:
            otel_logger.critical("Simulated Database Failure triggered at session retrieval.")
            error_counter.add(1, {"type": "database_failure"})
            raise OperationalError(
                "SELECT * FROM sessions", 
                params=None, 
                orig=Exception("Database Connection Reset: OperationalError (simulated).")
            )

        # 1. Resolve or create chat session
        session_id = request.session_id
        if not session_id:
            db_session = models.Session(title=f"Chat: {request.prompt[:30]}...")
            db.add(db_session)
            db.commit()
            db.refresh(db_session)
            session_id = db_session.id
            otel_logger.info(f"Created new conversation session: {session_id}")
        else:
            db_session = db.query(models.Session).filter(models.Session.id == session_id).first()
            if not db_session:
                raise HTTPException(status_code=404, detail="Session not found")

        # 2. Get past message history
        messages_query = db.query(models.Message).filter(models.Message.session_id == session_id).order_by(models.Message.created_at).all()
        history = [{"role": msg.role, "content": msg.content} for msg in messages_query]
        
        # 3. Save User Message
        user_message = models.Message(
            session_id=session_id,
            role="user",
            content=request.prompt,
            trace_id=trace_id
        )
        db.add(user_message)
        db.commit()

        # 4. Execute Agent Execution Flow (Dynamic Tools + Gemini LLM)
        reply, metrics, timeline = await execute_agent(request.prompt, history)
        
        # Update metrics latency with overall time
        total_latency = (time.time() - start_time) * 1000
        metrics.total_latency_ms = total_latency

        # 5. Save Assistant Message and trace info to DB
        assistant_message = models.Message(
            session_id=session_id,
            role="assistant",
            content=reply,
            trace_id=trace_id,
            latency_ms=total_latency,
            tokens_used=metrics.tokens_used,
            estimated_cost=metrics.estimated_cost_usd
        )
        db.add(assistant_message)
        db.commit()
        
        # Return response
        return schemas.ChatResponse(
            session_id=session_id,
            reply=reply,
            metrics=metrics,
            timeline=timeline
        )

    except HTTPException as he:
        error_counter.add(1, {"type": "http_error"})
        otel_logger.error(f"HTTPException in chat: {he.detail}")
        raise he
    except Exception as e:
        error_counter.add(1, {"type": "uncaught_exception"})
        otel_logger.exception(f"Unhandled error in chat endpoint: {e}")
        current_span.record_exception(e)
        current_span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )
    finally:
        active_users_counter.add(-1)


@app.get("/api/sessions", response_model=list[schemas.SessionListItemResponse])
async def list_sessions(db: Session = Depends(get_db)):
    """List all available chat sessions, sorted by date."""
    request_counter.add(1, {"endpoint": "/api/sessions"})
    try:
        if settings.SIMULATE_DATABASE_FAIL:
            raise OperationalError("SELECT sessions", None, Exception("Simulated DB connection failure."))
            
        sessions = db.query(models.Session).order_by(models.Session.created_at.desc()).all()
        return sessions
    except Exception as e:
        otel_logger.error(f"Failed to list sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/sessions", response_model=schemas.SessionListItemResponse)
async def create_session(db: Session = Depends(get_db)):
    """Manually provision a new empty session."""
    request_counter.add(1, {"endpoint": "/api/sessions_create"})
    try:
        if settings.SIMULATE_DATABASE_FAIL:
            raise OperationalError("INSERT session", None, Exception("Simulated DB connection failure."))
            
        new_sess = models.Session(title="New Conversation")
        db.add(new_sess)
        db.commit()
        db.refresh(new_sess)
        return new_sess
    except Exception as e:
        otel_logger.error(f"Failed to create session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/sessions/{session_id}", response_model=schemas.SessionDetailResponse)
async def get_session_detail(session_id: str, db: Session = Depends(get_db)):
    """Retrieve details and complete message log of a session."""
    request_counter.add(1, {"endpoint": "/api/sessions_detail"})
    try:
        if settings.SIMULATE_DATABASE_FAIL:
            raise OperationalError("SELECT session detail", None, Exception("Simulated DB connection failure."))
            
        sess = db.query(models.Session).filter(models.Session.id == session_id).first()
        if not sess:
            raise HTTPException(status_code=404, detail="Session not found")
        return sess
    except HTTPException as he:
        raise he
    except Exception as e:
        otel_logger.error(f"Failed to retrieve session detail: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/simulate-error")
async def toggle_error_simulation(config: schemas.ErrorSimulationConfig):
    """Enable or disable simulated infrastructure failures to demo alert triggers."""
    settings.SIMULATE_GEMINI_FAIL = config.simulate_gemini_fail
    settings.SIMULATE_TOOL_FAIL = config.simulate_tool_fail
    settings.SIMULATE_DATABASE_FAIL = config.simulate_database_fail
    
    otel_logger.warning(
        f"Observability fault injector updated: "
        f"Gemini Fail={settings.SIMULATE_GEMINI_FAIL}, "
        f"Tool Fail={settings.SIMULATE_TOOL_FAIL}, "
        f"DB Fail={settings.SIMULATE_DATABASE_FAIL}"
    )
    return {
        "status": "success",
        "message": "Failure simulation configuration updated.",
        "config": {
            "simulate_gemini_fail": settings.SIMULATE_GEMINI_FAIL,
            "simulate_tool_fail": settings.SIMULATE_TOOL_FAIL,
            "simulate_database_fail": settings.SIMULATE_DATABASE_FAIL
        }
    }


@app.get("/api/status")
async def get_status(db: Session = Depends(get_db)):
    """Check connectivity and state of components for status reporting."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass
        
    return {
        "status": "healthy" if db_ok else "unhealthy",
        "database_connected": db_ok,
        "gemini_api_key_configured": len(settings.GEMINI_API_KEY) > 0,
        "simulated_failures": {
            "gemini_fail": settings.SIMULATE_GEMINI_FAIL,
            "tool_fail": settings.SIMULATE_TOOL_FAIL,
            "database_fail": settings.SIMULATE_DATABASE_FAIL
        }
    }
