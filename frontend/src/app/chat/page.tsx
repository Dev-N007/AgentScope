'use client';

import React, { useEffect, useState } from 'react';
import Sidebar from '@/components/sidebar';
import ChatWindow from '@/components/chat-window';
import TraceTimeline from '@/components/trace-timeline';
import { 
  fetchSessions, 
  createSession, 
  fetchSessionDetail, 
  sendChatMessage, 
  fetchBackendStatus,
  SessionItem, 
  BackendStatus,
  Message,
  ObservabilityMetrics,
  TraceEvent
} from '@/lib/api';
import { Activity, LayoutGrid, Terminal } from 'lucide-react';
import Link from 'next/link';

export default function ChatPage() {
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [backendStatus, setBackendStatus] = useState<BackendStatus | null>(null);
  
  // Observability telemetry metrics
  const [metrics, setMetrics] = useState<ObservabilityMetrics | null>(null);
  const [timeline, setTimeline] = useState<TraceEvent[]>([]);
  
  // Loading & Error states
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);

  // 1. Initial Load: Fetch Sessions & Backend Health
  useEffect(() => {
    loadSessions();
    checkHealth();
    
    // Poll backend health every 8 seconds
    const interval = setInterval(checkHealth, 8000);
    return () => clearInterval(interval);
  }, []);

  // 2. Session Detail Sync: Fetch messages when session changes
  useEffect(() => {
    if (selectedSessionId) {
      loadSessionDetail(selectedSessionId);
    } else {
      setMessages([]);
      setMetrics(null);
      setTimeline([]);
    }
  }, [selectedSessionId]);

  const loadSessions = async () => {
    try {
      const data = await fetchSessions();
      setSessions(data);
      if (data.length > 0 && !selectedSessionId) {
        setSelectedSessionId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load chat history:', err);
    } finally {
      setSessionsLoading(false);
    }
  };

  const checkHealth = async () => {
    try {
      const data = await fetchBackendStatus();
      setBackendStatus(data);
    } catch (err) {
      console.warn('Backend is currently unreachable:', err);
      setBackendStatus(null);
    }
  };

  const loadSessionDetail = async (id: string) => {
    try {
      const detail = await fetchSessionDetail(id);
      setMessages(detail.messages);
      
      // Load trace data from the last assistant message if it exists
      const assistantMsgs = detail.messages.filter(m => msgIsAssistant(m));
      if (assistantMsgs.length > 0) {
        const lastMsg = assistantMsgs[assistantMsgs.length - 1];
        if (lastMsg.trace_id) {
          setMetrics({
            trace_id: lastMsg.trace_id,
            total_latency_ms: lastMsg.latency_ms || 0,
            llm_latency_ms: lastMsg.latency_ms ? lastMsg.latency_ms * 0.75 : undefined, // estimation for past loads
            tokens_used: lastMsg.tokens_used || 0,
            estimated_cost_usd: lastMsg.estimated_cost || 0
          });
          setTimeline([
            { name: "Historical Message Loaded", duration_ms: 0, status: "success", timestamp: "" },
            { name: "Trace Log Logged in Postgres", duration_ms: lastMsg.latency_ms || 0, status: "success", timestamp: "" }
          ]);
        }
      } else {
        setMetrics(null);
        setTimeline([]);
      }
    } catch (err) {
      console.error('Failed to retrieve session detail:', err);
    }
  };

  const msgIsAssistant = (msg: Message) => msg.role === 'assistant';

  const handleCreateSession = async () => {
    try {
      const newSession = await createSession();
      setSessions(prev => [newSession, ...prev]);
      setSelectedSessionId(newSession.id);
    } catch (err) {
      console.error('Failed to create new session:', err);
    }
  };

  const handleSendMessage = async (text: string) => {
    setChatLoading(true);
    setChatError(null);

    // 1. Optimistically append user message to local state
    const userMsg: Message = { role: 'user', content: text };
    setMessages(prev => [...prev, userMsg]);

    try {
      // 2. Transmit message
      const response = await sendChatMessage(text, selectedSessionId);
      
      // 3. Update active session list if new session was provisioned
      if (!selectedSessionId) {
        setSelectedSessionId(response.session_id);
        loadSessions();
      }

      // 4. Update messages and telemetry metrics
      setMessages(prev => [...prev, { role: 'assistant', content: response.reply }]);
      setMetrics(response.metrics);
      setTimeline(response.timeline);
      
    } catch (err: any) {
      console.error('Chat execution failed:', err);
      setChatError(err.message || 'Fatal exception running LLM chain');
      
      // Update telemetry panel to display error states
      setMetrics({
        trace_id: "error-span-trace-captured",
        total_latency_ms: 0,
        tokens_used: 0,
        estimated_cost_usd: 0
      });
      setTimeline([
        { name: "Request Received", duration_ms: 0, status: "success", timestamp: "" },
        { name: "Pipeline Exception Captured", duration_ms: 0, status: "error", timestamp: "" }
      ]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <div className="flex-1 flex overflow-hidden h-screen bg-[#050508]">
      {/* 1. Left Navigation Sidebar */}
      <Sidebar 
        sessions={sessions}
        selectedSessionId={selectedSessionId}
        onSelectSession={setSelectedSessionId}
        onCreateSession={handleCreateSession}
        status={backendStatus}
        onRefreshStatus={checkHealth}
      />

      {/* 2. Middle Interactive Chat Area */}
      <div className="flex-1 flex flex-col h-full border-r border-zinc-800/80">
        {/* Navigation Bar */}
        <div className="h-14 border-b border-zinc-800 bg-zinc-950 flex items-center justify-between px-6 shrink-0">
          <div className="flex items-center gap-3">
            <span className="font-semibold text-zinc-200">Chat Console</span>
          </div>
          
          <div className="flex items-center gap-4">
            <Link 
              href="/"
              className="text-xs text-zinc-400 hover:text-zinc-200 flex items-center gap-1.5 transition"
            >
              <LayoutGrid className="w-3.5 h-3.5 text-violet-400" />
              Metrics Dashboard
            </Link>
            <a 
              href="http://localhost:3301" 
              target="_blank" 
              rel="noopener noreferrer" 
              className="text-xs font-semibold text-violet-400 hover:text-violet-300 flex items-center gap-1.5 transition"
            >
              <Activity className="w-3.5 h-3.5 text-violet-400 animate-pulse" />
              SigNoz UI
            </a>
          </div>
        </div>

        {/* Dynamic Chat window */}
        {sessionsLoading ? (
          <div className="flex-1 flex items-center justify-center text-zinc-500">
            <div className="flex flex-col items-center gap-3">
              <Activity className="w-6 h-6 text-violet-500 animate-spin" />
              <span className="text-xs font-medium tracking-wide">Syncing conversation storage...</span>
            </div>
          </div>
        ) : (
          <ChatWindow 
            messages={messages}
            onSendMessage={handleSendMessage}
            isLoading={chatLoading}
            error={chatError}
          />
        )}
      </div>

      {/* 3. Right Observability Panel */}
      <div className="w-80 bg-zinc-950 flex flex-col h-full shrink-0">
        <TraceTimeline 
          metrics={metrics}
          timeline={timeline}
          isLoading={chatLoading}
        />
      </div>
    </div>
  );
}
