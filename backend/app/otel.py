import logging
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry._logs import set_logger_provider
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from app.config import settings

# Global variables for tracers and meters
tracer = None
meter = None
otel_logger = None

def setup_opentelemetry():
    global tracer, meter, otel_logger
    
    # 1. Resource Attributes
    resource = Resource.create(attributes={
        "service.name": settings.OTEL_SERVICE_NAME,
        "environment": "production",
        "platform": "AgentScope"
    })
    
    try:
        # 2. Setup Tracing
        trace_provider = TracerProvider(resource=resource)
        trace_exporter = OTLPSpanExporter(endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT, insecure=True)
        span_processor = BatchSpanProcessor(trace_exporter)
        trace_provider.add_span_processor(span_processor)
        trace.set_tracer_provider(trace_provider)
        tracer = trace.get_tracer(settings.OTEL_SERVICE_NAME)
        
        # 3. Setup Metrics
        metric_exporter = OTLPMetricExporter(endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT, insecure=True)
        reader = PeriodicExportingMetricReader(metric_exporter, export_interval_millis=5000) # Fast export for demos
        metric_provider = MeterProvider(resource=resource, metric_readers=[reader])
        metrics.set_meter_provider(metric_provider)
        meter = metrics.get_meter(settings.OTEL_SERVICE_NAME)
        
        # 4. Setup Log Exporter
        log_provider = LoggerProvider(resource=resource)
        log_exporter = OTLPLogExporter(endpoint=settings.OTEL_EXPORTER_OTLP_ENDPOINT, insecure=True)
        log_processor = BatchLogRecordProcessor(log_exporter)
        log_provider.add_log_processor(log_processor)
        set_logger_provider(log_provider)
        
        # Integrate with standard Python logging
        handler = LoggingHandler(level=logging.INFO, logger_provider=log_provider)
        logging.getLogger().addHandler(handler)
        logging.getLogger().setLevel(logging.INFO)
        
        otel_logger = logging.getLogger(settings.OTEL_SERVICE_NAME)
        otel_logger.info("OpenTelemetry trace, metrics, and logs successfully configured.")
        
    except Exception as e:
        # Fail-safe local fallback logger
        logging.basicConfig(level=logging.INFO)
        fallback_logger = logging.getLogger("fallback")
        fallback_logger.error(f"Failed to initialize OpenTelemetry: {e}. Falling back to standard stdout logging.")
        
        # Create mock/dummy tracer and meter to prevent AttributeError
        tracer = trace.get_tracer("fallback-tracer")
        meter = metrics.get_meter("fallback-meter")
        otel_logger = fallback_logger

# Initialize OpenTelemetry configuration
setup_opentelemetry()

# Declaring custom metrics
# 1. Requests / Errors counters
request_counter = meter.create_counter(
    "agentscope_requests_total",
    description="Total API requests received",
    unit="1"
)

error_counter = meter.create_counter(
    "agentscope_errors_total",
    description="Total API errors/exceptions encountered",
    unit="1"
)

# 2. Latency Histograms
llm_latency_histogram = meter.create_histogram(
    "agentscope_llm_latency_seconds",
    description="Duration of LLM API requests in seconds",
    unit="s"
)

tool_latency_histogram = meter.create_histogram(
    "agentscope_tool_latency_seconds",
    description="Duration of tool executions (Weather, Wiki) in seconds",
    unit="s"
)

# 3. Cost & Tokens Tracking
tokens_counter = meter.create_counter(
    "agentscope_tokens_total",
    description="Total number of Gemini LLM tokens used",
    unit="1"
)

cost_counter = meter.create_counter(
    "agentscope_cost_total",
    description="Estimated API cost in USD based on input/output tokens",
    unit="USD"
)

# 4. User activity tracking
active_users_counter = meter.create_up_down_counter(
    "agentscope_active_users",
    description="Number of concurrent active chat sessions",
    unit="1"
)
