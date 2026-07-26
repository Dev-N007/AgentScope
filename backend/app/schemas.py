import datetime
from pydantic import BaseModel, Field
from typing import List, Optional, Any

# Chat Message schemas
class MessageBase(BaseModel):
    role: str
    content: str

class MessageCreate(MessageBase):
    trace_id: Optional[str] = None
    latency_ms: Optional[float] = None
    tokens_used: Optional[int] = None
    estimated_cost: Optional[float] = None

class MessageResponse(MessageBase):
    id: int
    session_id: str
    created_at: datetime.datetime
    trace_id: Optional[str] = None
    latency_ms: Optional[float] = None
    tokens_used: Optional[int] = None
    estimated_cost: Optional[float] = None

    class Config:
        from_attributes = True

# Chat Session schemas
class SessionBase(BaseModel):
    title: str

class SessionCreate(SessionBase):
    pass

class SessionListItemResponse(BaseModel):
    id: str
    title: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True

class SessionDetailResponse(SessionListItemResponse):
    messages: List[MessageResponse] = []

    class Config:
        from_attributes = True

# Chat Requests/Responses
class ChatRequest(BaseModel):
    prompt: str
    session_id: Optional[str] = None

# Custom trace event structure for live UI visualization
class TraceEvent(BaseModel):
    name: str
    duration_ms: float
    status: str # 'success' or 'error'
    timestamp: datetime.datetime

class ObservabilityMetrics(BaseModel):
    trace_id: str
    total_latency_ms: float
    llm_latency_ms: Optional[float] = None
    tool_latency_ms: Optional[float] = None
    tokens_used: int = 0
    estimated_cost_usd: float = 0.0

class ChatResponse(BaseModel):
    session_id: str
    reply: str
    metrics: ObservabilityMetrics
    timeline: List[TraceEvent]

# Error Simulation Configuration
class ErrorSimulationConfig(BaseModel):
    simulate_gemini_fail: bool
    simulate_tool_fail: bool
    simulate_database_fail: bool
