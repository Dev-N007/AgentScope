const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export interface Message {
  id?: number;
  role: 'user' | 'assistant';
  content: string;
  created_at?: string;
  trace_id?: string;
  latency_ms?: number;
  tokens_used?: number;
  estimated_cost?: number;
}

export interface SessionItem {
  id: string;
  title: string;
  created_at: string;
}

export interface SessionDetail extends SessionItem {
  messages: Message[];
}

export interface TraceEvent {
  name: string;
  duration_ms: number;
  status: 'success' | 'error';
  timestamp: string;
}

export interface ObservabilityMetrics {
  trace_id: string;
  total_latency_ms: number;
  llm_latency_ms?: number;
  tool_latency_ms?: number;
  tokens_used: number;
  estimated_cost_usd: number;
}

export interface ChatResponse {
  session_id: string;
  reply: string;
  metrics: ObservabilityMetrics;
  timeline: TraceEvent[];
}

export interface BackendStatus {
  status: string;
  database_connected: boolean;
  gemini_api_key_configured: boolean;
  simulated_failures: {
    gemini_fail: boolean;
    tool_fail: boolean;
    database_fail: boolean;
  };
}

export interface ErrorSimulationConfig {
  simulate_gemini_fail: boolean;
  simulate_tool_fail: boolean;
  simulate_database_fail: boolean;
}

export async function fetchSessions(): Promise<SessionItem[]> {
  const res = await fetch(`${API_URL}/api/sessions`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Failed to fetch chat sessions');
  return res.json();
}

export async function createSession(): Promise<SessionItem> {
  const res = await fetch(`${API_URL}/api/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) throw new Error('Failed to create chat session');
  return res.json();
}

export async function fetchSessionDetail(sessionId: string): Promise<SessionDetail> {
  const res = await fetch(`${API_URL}/api/sessions/${sessionId}`, { cache: 'no-store' });
  if (!res.ok) throw new Error(`Failed to fetch session detail for ${sessionId}`);
  return res.json();
}

export async function sendChatMessage(prompt: string, sessionId: string | null): Promise<ChatResponse> {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ prompt, session_id: sessionId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Unknown backend error' }));
    throw new Error(err.detail || 'Internal server error during chat execution');
  }
  return res.json();
}

export async function toggleErrorSimulation(config: ErrorSimulationConfig): Promise<any> {
  const res = await fetch(`${API_URL}/api/simulate-error`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config),
  });
  if (!res.ok) throw new Error('Failed to update error simulation configs');
  return res.json();
}

export async function fetchBackendStatus(): Promise<BackendStatus> {
  const res = await fetch(`${API_URL}/api/status`, { cache: 'no-store' });
  if (!res.ok) throw new Error('Backend is unreachable');
  return res.json();
}
