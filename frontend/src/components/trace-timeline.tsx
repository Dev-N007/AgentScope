'use client';

import React, { useState } from 'react';
import { 
  Activity, 
  Clock, 
  Cpu, 
  DollarSign, 
  ExternalLink, 
  Layers, 
  CheckCircle2, 
  XCircle, 
  Copy, 
  Check,
  AlertTriangle
} from 'lucide-react';
import { ObservabilityMetrics, TraceEvent } from '../lib/api';

interface TraceTimelineProps {
  metrics: ObservabilityMetrics | null;
  timeline: TraceEvent[];
  isLoading: boolean;
}

export default function TraceTimeline({ metrics, timeline, isLoading }: TraceTimelineProps) {
  const [copied, setCopied] = useState(false);

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-6 text-zinc-400">
        <Activity className="w-10 h-10 mb-4 text-violet-500 animate-pulse" />
        <p className="text-sm font-medium animate-pulse">Capturing live OpenTelemetry spans...</p>
        <p className="mt-2 text-xs text-zinc-500 text-center">Spans, logs, and metrics are being exported to SigNoz in the background.</p>
      </div>
    );
  }

  if (!metrics) {
    return (
      <div className="flex flex-col items-center justify-center h-full p-6 text-zinc-500 text-center">
        <Layers className="w-12 h-12 mb-4 text-zinc-700" />
        <h3 className="font-semibold text-zinc-300">Telemetry Inspector</h3>
        <p className="mt-2 text-xs max-w-[200px]">
          Submit a message in the chat to trace database queries, Wikipedia search API requests, and LLM completions.
        </p>
      </div>
    );
  }

  const cost = metrics.estimated_cost_usd;
  const costString = cost === 0 ? '$0.00' : cost < 0.0001 ? `<$0.0001` : `$${cost.toFixed(5)}`;

  // Dynamically points to local SigNoz instance trace visualizer
  const sigNozTraceUrl = `http://localhost:3301/trace/${metrics.trace_id}`;

  return (
    <div className="flex flex-col h-full overflow-hidden text-zinc-300">
      {/* Header */}
      <div className="p-4 border-b border-zinc-800/80 bg-zinc-950/40">
        <div className="flex items-center gap-2 mb-1">
          <Activity className="w-4 h-4 text-violet-400" />
          <h3 className="font-bold text-sm tracking-wider uppercase text-zinc-200">Trace Inspector</h3>
        </div>
        <p className="text-[11px] text-zinc-500">Service: <span className="text-zinc-400">agentscope-backend</span> | Env: <span className="text-zinc-400">production</span></p>
      </div>

      {/* Trace ID & External Link */}
      <div className="p-4 border-b border-zinc-800 bg-zinc-950/60 flex flex-col gap-3">
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[10px] uppercase font-semibold text-zinc-500 tracking-wider">Trace Context ID</span>
            <button 
              onClick={() => copyToClipboard(metrics.trace_id)}
              className="text-zinc-500 hover:text-zinc-300 p-0.5 rounded hover:bg-zinc-800 transition"
              title="Copy Trace ID"
            >
              {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>
          <code className="text-xs bg-zinc-900 border border-zinc-800 px-2 py-1.5 rounded block truncate text-violet-300 font-mono select-all">
            {metrics.trace_id}
          </code>
        </div>
        
        <a 
          href={sigNozTraceUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center justify-center gap-2 text-xs font-semibold text-white bg-violet-600 hover:bg-violet-500 py-2 px-3 rounded-lg shadow-lg hover:shadow-violet-600/10 active:translate-y-[1px] transition duration-200 cursor-pointer"
        >
          <ExternalLink className="w-3.5 h-3.5" />
          Open Trace in SigNoz
        </a>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 gap-px bg-zinc-800/80 border-b border-zinc-850">
        <div className="p-3 bg-zinc-950/20">
          <div className="flex items-center gap-1.5 text-zinc-500 text-[10px] uppercase font-medium mb-1">
            <Clock className="w-3 h-3 text-emerald-400" />
            <span>Total Latency</span>
          </div>
          <span className="text-sm font-bold text-zinc-100 font-mono">
            {metrics.total_latency_ms.toFixed(0)} ms
          </span>
        </div>
        
        <div className="p-3 bg-zinc-950/20">
          <div className="flex items-center gap-1.5 text-zinc-500 text-[10px] uppercase font-medium mb-1">
            <Cpu className="w-3 h-3 text-violet-400" />
            <span>LLM Response</span>
          </div>
          <span className="text-sm font-bold text-zinc-100 font-mono">
            {metrics.llm_latency_ms ? `${metrics.llm_latency_ms.toFixed(0)} ms` : 'N/A'}
          </span>
        </div>

        <div className="p-3 bg-zinc-950/20">
          <div className="flex items-center gap-1.5 text-zinc-500 text-[10px] uppercase font-medium mb-1">
            <Layers className="w-3 h-3 text-blue-400" />
            <span>Tokens Used</span>
          </div>
          <span className="text-sm font-bold text-zinc-100 font-mono">
            {metrics.tokens_used}
          </span>
        </div>

        <div className="p-3 bg-zinc-950/20">
          <div className="flex items-center gap-1.5 text-zinc-500 text-[10px] uppercase font-medium mb-1">
            <DollarSign className="w-3 h-3 text-yellow-500" />
            <span>Estimated Cost</span>
          </div>
          <span className="text-sm font-bold text-amber-300 font-mono">
            {costString}
          </span>
        </div>
      </div>

      {/* Timeline Steps */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <h4 className="text-[10px] font-bold tracking-widest text-zinc-500 uppercase mb-3">Span Call Stack</h4>
        
        <div className="relative border-l border-zinc-800 ml-3 pl-5 space-y-6">
          {timeline.map((event, index) => {
            const isError = event.status === 'error';
            return (
              <div key={index} className="relative group">
                {/* Connector Dot */}
                <div className={`absolute -left-[26px] top-1 w-3 h-3 rounded-full border border-zinc-950 flex items-center justify-center transition-all ${
                  isError 
                    ? 'bg-rose-500 glow-dot-red animate-pulse' 
                    : 'bg-emerald-500 glow-dot-green'
                }`} />

                {/* Event Detail */}
                <div>
                  <div className="flex items-start justify-between gap-2 mb-0.5">
                    <span className={`text-xs font-semibold ${isError ? 'text-rose-400 font-medium' : 'text-zinc-200'}`}>
                      {event.name}
                    </span>
                    {event.duration_ms > 0 && (
                      <span className="text-[10px] text-zinc-500 font-mono whitespace-nowrap">
                        +{event.duration_ms.toFixed(0)} ms
                      </span>
                    )}
                  </div>
                  
                  <div className="flex items-center gap-1.5">
                    {isError ? (
                      <span className="flex items-center gap-1 text-[9px] text-rose-500 font-medium uppercase tracking-wider">
                        <AlertTriangle className="w-2.5 h-2.5" />
                        Exception Recorded
                      </span>
                    ) : (
                      <span className="text-[9px] text-zinc-500 font-medium uppercase tracking-wider">
                        SPAN_STATUS_OK
                      </span>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
