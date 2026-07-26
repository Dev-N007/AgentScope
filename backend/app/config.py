import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # Database Settings
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@db:5432/agentscope",
        description="PostgreSQL Database Connection URL"
    )

    # Gemini LLM Settings
    GEMINI_API_KEY: str = Field(
        default="",
        description="Google Gemini API Key"
    )
    GEMINI_MODEL: str = Field(
        default="gemini-1.5-flash",
        description="Gemini Model to use for generating assistant responses"
    )

    # OpenTelemetry Settings
    OTEL_EXPORTER_OTLP_ENDPOINT: str = Field(
        default="http://otel-collector:4317",
        description="OpenTelemetry OTLP Collector gRPC Endpoint (e.g., SigNoz)"
    )
    OTEL_SERVICE_NAME: str = Field(
        default="agentscope-backend",
        description="Service name for backend tracing in OpenTelemetry"
    )

    # Simulated Error Flags (Mutable in-memory via routes, read defaults here)
    SIMULATE_GEMINI_FAIL: bool = False
    SIMULATE_TOOL_FAIL: bool = False
    SIMULATE_DATABASE_FAIL: bool = False

    # Pydantic Settings Configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
