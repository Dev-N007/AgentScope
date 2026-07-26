from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from app.config import settings
import logging

logger = logging.getLogger("agentscope-backend")

Base = declarative_base()

# Initialize Engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

# OpenTelemetry SQL Auto-Instrumentation
try:
    SQLAlchemyInstrumentor().instrument(engine=engine, service_name=settings.OTEL_SERVICE_NAME)
    logger.info("SQLAlchemy OpenTelemetry instrumentation complete.")
except Exception as e:
    logger.warning(f"Failed to instrument SQLAlchemy: {e}")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Create database tables if they do not exist."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables initialized successfully.")
    except Exception as e:
        logger.error(f"Error during database initialization: {e}")

def get_db():
    """FastAPI Dependency for database session lifecycle management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
