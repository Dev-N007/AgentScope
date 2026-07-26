import time
import re
import datetime
import google.generativeai as genai
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from app.config import settings
from app.otel import (
    tracer,
    otel_logger,
    llm_latency_histogram,
    tokens_counter,
    cost_counter,
    error_counter
)
from app.tools import fetch_weather_api, search_wikipedia_api, CITY_COORDINATES
from app.schemas import TraceEvent, ObservabilityMetrics

def detect_tool_intents(prompt: str):
    """Detect if prompt requires Wikipedia or Weather tool call and extract parameters."""
    prompt_lower = prompt.lower()
    weather_city = None
    wiki_query = None
    
    # 1. Weather Detection
    # Match: "weather in London", "temperature in New York", "forecast for Paris"
    weather_match = re.search(r"(?:weather|temperature|forecast|rain|snow|climate)\s+(?:in|for|at)\s+([a-zA-Z\s]+)", prompt_lower)
    if weather_match:
        weather_city = weather_match.group(1).strip()
    else:
        # Fallback keyword match
        for city in CITY_COORDINATES.keys():
            if city in prompt_lower and any(kw in prompt_lower for kw in ["weather", "temp", "rain", "forecast"]):
                weather_city = city
                break

    # 2. Wikipedia / Factual Search Detection
    # Match: "who is Albert Einstein", "what is OpenTelemetry", "search wikipedia for black holes"
    wiki_match = re.search(r"(?:who is|what is|search wikipedia for|search for|tell me about|info on|history of|explain)\s+([a-zA-Z0-9\s\-]+)", prompt_lower)
    if wiki_match:
        # Filter out weather requests to prevent duplicate trigger if prompt is complex
        candidate = wiki_match.group(1).strip()
        if not any(w_kw in candidate for w_kw in ["weather", "temperature", "forecast"]):
            wiki_query = candidate
    else:
        if "wikipedia" in prompt_lower or ("info" in prompt_lower and not weather_city):
            # Strip keywords
            clean_q = prompt_lower.replace("wikipedia", "").replace("search", "").replace("info", "").replace("about", "").strip()
            if len(clean_q) > 2:
                wiki_query = clean_q
                
    return weather_city, wiki_query

async def call_gemini_with_retry(contents: list, trace_span) -> tuple:
    """Invokes the Google Gemini API with built-in retry and custom trace events."""
    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured in backend environment.")

    # Simulation of Gemini authentication or API failure
    if settings.SIMULATE_GEMINI_FAIL:
        error_counter.add(1, {"type": "gemini_failure"})
        raise Exception("Google Gemini API Error: Simulated API Authentication/Quota Failure (Code 403).")

    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel(settings.GEMINI_MODEL)
    
    max_retries = 2
    backoff_seconds = 1.0
    
    for attempt in range(max_retries + 1):
        attempt_start = time.time()
        with tracer.start_as_current_span(f"gemini_api_call_attempt_{attempt}") as attempt_span:
            attempt_span.set_attribute("llm.attempt", attempt)
            attempt_span.set_attribute("llm.model", settings.GEMINI_MODEL)
            
            try:
                otel_logger.info(f"Invoking Gemini LLM (Attempt {attempt+1}/{max_retries+1})")
                
                # Run standard blocking Gemini call in threadpool or directly
                # For safety, run directly as we are in async context (FastAPI handles thread context)
                response = model.generate_content(
                    contents=contents,
                    generation_config={"temperature": 0.3}
                )
                
                # Success path
                llm_duration = time.time() - attempt_start
                attempt_span.set_status(Status(StatusCode.OK))
                
                # Extract tokens usage if available
                prompt_tokens = 0
                candidate_tokens = 0
                total_tokens = 0
                
                usage = getattr(response, "usage_metadata", None)
                if usage:
                    prompt_tokens = getattr(usage, "prompt_token_count", 0)
                    candidate_tokens = getattr(usage, "candidates_token_count", 0)
                    total_tokens = getattr(usage, "total_tokens", 0)
                else:
                    # Fallback approximation if metadata is missing
                    prompt_tokens = len(str(contents)) // 4
                    candidate_tokens = len(response.text) // 4
                    total_tokens = prompt_tokens + candidate_tokens
                
                # Approximate cost calculation: $0.075/1M input, $0.30/1M output
                estimated_cost = (prompt_tokens * 0.000000075) + (candidate_tokens * 0.00000030)
                
                attempt_span.set_attribute("llm.prompt_tokens", prompt_tokens)
                attempt_span.set_attribute("llm.completion_tokens", candidate_tokens)
                attempt_span.set_attribute("llm.total_tokens", total_tokens)
                attempt_span.set_attribute("llm.estimated_cost_usd", estimated_cost)
                
                # Record metrics
                llm_latency_histogram.record(llm_duration, {"model": settings.GEMINI_MODEL, "status": "success"})
                tokens_counter.add(total_tokens, {"model": settings.GEMINI_MODEL})
                cost_counter.add(estimated_cost, {"model": settings.GEMINI_MODEL})
                
                otel_logger.info(f"Gemini API Success: prompt_tokens={prompt_tokens}, candidate_tokens={candidate_tokens}, cost=${estimated_cost:.6f}")
                
                return response.text, prompt_tokens + candidate_tokens, estimated_cost, llm_duration
                
            except Exception as e:
                otel_logger.warning(f"Gemini API attempt {attempt+1} failed: {e}")
                attempt_span.set_status(Status(StatusCode.ERROR, str(e)))
                attempt_span.record_exception(e)
                
                # If we have attempts left, sleep and try again
                if attempt < max_retries:
                    trace_span.add_event("llm_retry_triggered", {
                        "failed_attempt": attempt,
                        "error": str(e),
                        "backoff_seconds": backoff_seconds
                    })
                    time.sleep(backoff_seconds)
                    backoff_seconds *= 2.0
                else:
                    # No retries left, bubble up error
                    error_counter.add(1, {"type": "llm_failure"})
                    llm_latency_histogram.record(time.time() - attempt_start, {"model": settings.GEMINI_MODEL, "status": "error"})
                    raise e

async def execute_agent(prompt: str, chat_history: list = []) -> tuple:
    """
    Main Orchestrator Agent.
    1. Traces the entire execution chain.
    2. Identifies and calls Weather or Wiki tools.
    3. Bundles context, calls Gemini LLM.
    4. Tracks token counters and timeline timings for UI observability visualization.
    """
    start_time = time.time()
    timeline_events = []
    
    # helper to append timeline events
    def add_timeline_event(name: str, duration_ms: float, status: str):
        timeline_events.append(TraceEvent(
            name=name,
            duration_ms=round(duration_ms, 2),
            status=status,
            timestamp=datetime.datetime.utcnow()
        ))

    # Add request received start event
    add_timeline_event("Request Received & Parsed", 0.0, "success")
    
    # Extract trace ID from current span
    current_span = trace.get_current_span()
    trace_context = current_span.get_span_context()
    trace_id = format(trace_context.trace_id, "032x") if trace_context.is_valid else "00000000000000000000000000000000"
    
    current_span.set_attribute("agent.prompt", prompt)
    current_span.set_attribute("agent.trace_id", trace_id)
    
    otel_logger.info(f"Agent executing request for trace_id={trace_id}")
    
    # 1. Detect tools
    weather_city, wiki_query = detect_tool_intents(prompt)
    
    tool_contexts = []
    total_tool_latency = 0.0
    
    # 2. Invoke Weather Tool if needed
    if weather_city:
        tool_start = time.time()
        try:
            weather_res = await fetch_weather_api(weather_city)
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Weather Tool ({weather_city})", tool_duration, "success")
            tool_contexts.append(f"[WEATHER TOOL DATA] {weather_res}")
        except Exception as e:
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Weather Tool Failure ({weather_city})", tool_duration, "error")
            tool_contexts.append(f"[WEATHER TOOL ERROR] Could not fetch weather information: {e}")
            otel_logger.error(f"Weather tool exception bubbled to Agent: {e}")

    # 3. Invoke Wikipedia Search if needed
    if wiki_query:
        tool_start = time.time()
        try:
            wiki_res = await search_wikipedia_api(wiki_query)
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Wikipedia Tool ({wiki_query})", tool_duration, "success")
            tool_contexts.append(f"[WIKIPEDIA SEARCH DATA] {wiki_res}")
        except Exception as e:
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Wikipedia Tool Failure ({wiki_query})", tool_duration, "error")
            tool_contexts.append(f"[WIKIPEDIA SEARCH ERROR] Could not query Wikipedia: {e}")
            otel_logger.error(f"Wikipedia search tool exception bubbled to Agent: {e}")

    # 4. Construct Prompt Context
    system_instruction = (
        "You are AgentScope, a helpful and precise observability demonstration assistant. "
        "Use the provided tool context to answer the user's question. If tools fail, explain the issue. "
        "Keep responses brief, professional, and well-structured. Highlight which search tool or context was used."
    )
    
    formatted_contents = []
    # Add history in chat format for Gemini (if provided)
    # Gemini generativeai SDK expects structured contents. We'll pass text contents.
    prompt_context = ""
    if tool_contexts:
        prompt_context += "\n--- CONTEXT FROM TOOLS ---\n" + "\n".join(tool_contexts) + "\n-------------------------\n"
    
    prompt_context += f"User Prompt: {prompt}"
    
    # We construct messages for the API call
    full_prompt = f"{system_instruction}\n\nChat History:\n"
    for msg in chat_history[-6:]: # Keep last 6 messages
        full_prompt += f"{msg['role'].capitalize()}: {msg['content']}\n"
    full_prompt += f"\n{prompt_context}"
    
    # 5. Call LLM (Gemini)
    llm_start = time.time()
    try:
        reply_text, total_tokens, estimated_cost, llm_dur = await call_gemini_with_retry([full_prompt], current_span)
        llm_duration_ms = llm_dur * 1000
        add_timeline_event("Gemini LLM Call", llm_duration_ms, "success")
    except Exception as e:
        llm_duration_ms = (time.time() - llm_start) * 1000
        add_timeline_event("Gemini LLM Failure", llm_duration_ms, "error")
        otel_logger.critical(f"Agent synthesis failed because Gemini LLM was unavailable: {e}")
        raise e
        
    # 6. Calculate overall metrics
    total_latency_ms = (time.time() - start_time) * 1000
    add_timeline_event("Response Compiled & Sent", 0.0, "success")
    
    metrics = ObservabilityMetrics(
        trace_id=trace_id,
        total_latency_ms=total_latency_ms,
        llm_latency_ms=llm_duration_ms,
        tool_latency_ms=total_tool_latency if total_tool_latency > 0 else None,
        tokens_used=total_tokens,
        estimated_cost_usd=estimated_cost
    )
    
    current_span.set_attribute("agent.total_latency_ms", total_latency_ms)
    current_span.set_attribute("agent.tokens_used", total_tokens)
    current_span.set_attribute("agent.cost_usd", estimated_cost)
    current_span.set_status(Status(StatusCode.OK))
    
    otel_logger.info(f"Agent finished request successfully in {total_latency_ms:.2f}ms")
    return reply_text, metrics, timeline_events
