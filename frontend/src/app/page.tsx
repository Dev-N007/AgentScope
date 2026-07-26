'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { 
  Activity, 
  ArrowRight, 
  Terminal, 
  Cpu, 
  Database, 
  Layers, 
  LineChart, 
  ShieldCheck, 
  Zap, 
  BarChart3,
  ExternalLink
} from 'lucide-react';

export default function LandingPage() {
  const [requests, setRequests] = useState(14820);
  const [cost, setCost] = useState(0.4852);
  const [latency, setLatency] = useState(840);

  // Simulate real-time metrics stream jitter for high fidelity demo
  useEffect(() => {
    const interval = setInterval(() => {
      setRequests(prev => prev + Math.floor(Math.random() * 2) + 1);
      setCost(prev => prev + (Math.random() * 0.00005));
      setLatency(prev => {
        const delta = Math.floor(Math.random() * 40) - 20;
        const next = prev + delta;
        return next > 950 ? 950 : next < 720 ? 720 : next;
      });
    }, 3500);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-[#050508] text-zinc-100 flex flex-col relative overflow-hidden">
      
      {/* Decorative Glow Lights */}
      <div className="absolute top-0 left-1/4 w-[500px] h-[500px] bg-violet-900/10 rounded-full blur-[120px] animate-pulse-soft -z-10" />
      <div className="absolute bottom-10 right-1/4 w-[400px] h-[400px] bg-indigo-900/10 rounded-full blur-[100px] animate-pulse-soft -z-10" />

      {/* 1. Header Navigation */}
      <header className="h-16 border-b border-zinc-900/80 px-6 lg:px-12 flex items-center justify-between backdrop-blur-md bg-zinc-950/20 sticky top-0 z-50">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-violet-600 flex items-center justify-center shadow-lg shadow-violet-600/20">
            <Terminal className="w-4.5 h-4.5 text-white" />
          </div>
          <span className="font-bold text-base tracking-tight text-zinc-100">AgentScope</span>
        </div>
        
        <div className="flex items-center gap-4">
          <a 
            href="http://localhost:3301" 
            target="_blank" 
            rel="noopener noreferrer"
            className="text-xs text-zinc-400 hover:text-zinc-200 font-semibold flex items-center gap-1.5 transition"
          >
            Open SigNoz
            <ExternalLink className="w-3 h-3" />
          </a>
          <Link 
            href="/chat"
            className="text-xs glow-btn text-white font-semibold py-1.5 px-4 rounded-lg cursor-pointer"
          >
            Launch Console
          </Link>
        </div>
      </header>

      {/* 2. Hero Section */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-6 lg:px-12 py-12 lg:py-20 flex flex-col lg:flex-row gap-12 items-center justify-between">
        
        {/* Left Side Copy */}
        <div className="max-w-xl flex flex-col text-center lg:text-left items-center lg:items-start">
          <div className="inline-flex items-center gap-1.5 bg-violet-950/30 border border-violet-850 px-3 py-1 rounded-full text-violet-400 text-[10px] uppercase font-bold tracking-widest mb-6">
            <Zap className="w-3.5 h-3.5 fill-violet-400" />
            <span>OpenTelemetry Native</span>
          </div>

          <h1 className="text-4xl lg:text-5xl font-extrabold tracking-tight leading-tight lg:leading-none text-zinc-100 mb-6">
            Observability Built for <br className="hidden lg:inline" />
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-violet-400 to-indigo-500 glow-text">
              AI Agent Loops.
            </span>
          </h1>

          <p className="text-sm text-zinc-400 leading-relaxed mb-8 max-w-md">
            Unbox the AI agent black-box. Trace API queries, audit token spend, track latencies, and map failures using standard OpenTelemetry and SigNoz.
          </p>

          <div className="flex flex-col sm:flex-row gap-4 w-full sm:w-auto">
            <Link 
              href="/chat"
              className="glow-btn flex items-center justify-center gap-2 py-3 px-6 rounded-xl text-white font-semibold text-sm cursor-pointer shadow-lg"
            >
              Start Observing Chat
              <ArrowRight className="w-4 h-4" />
            </Link>
            
            <a 
              href="http://localhost:3301" 
              target="_blank" 
              rel="noopener noreferrer"
              className="bg-zinc-900 border border-zinc-800 hover:bg-zinc-800 hover:border-zinc-700 py-3 px-6 rounded-xl text-zinc-300 font-semibold text-sm flex items-center justify-center gap-2 transition"
            >
              <BarChart3 className="w-4 h-4 text-violet-400" />
              SigNoz Dashboards
            </a>
          </div>
        </div>

        {/* Right Side: Simulated Live Telemetry Dashboard */}
        <div className="w-full max-w-xl glass-panel rounded-2xl p-5 shadow-2xl border border-zinc-800/80 relative">
          {/* Dashboard Window Header */}
          <div className="flex items-center justify-between pb-4 border-b border-zinc-900/60 mb-5">
            <div className="flex items-center gap-2">
              <Activity className="w-4.5 h-4.5 text-violet-400 animate-pulse" />
              <span className="text-xs font-bold text-zinc-300 uppercase tracking-wider">Live System Health</span>
            </div>
            
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500 glow-dot-green animate-ping" />
              <span className="text-[10px] text-emerald-500 font-semibold tracking-wide uppercase">Telemetry Streaming</span>
            </div>
          </div>

          {/* Grid of Metric Cards */}
          <div className="grid grid-cols-3 gap-3 mb-6">
            <div className="p-3 bg-zinc-950/40 rounded-xl border border-zinc-900">
              <span className="text-[9px] text-zinc-500 uppercase tracking-wider font-semibold block mb-1">Total Requests</span>
              <span className="text-sm font-bold text-zinc-100 font-mono tracking-tight">{requests.toLocaleString()}</span>
            </div>
            <div className="p-3 bg-zinc-950/40 rounded-xl border border-zinc-900">
              <span className="text-[9px] text-zinc-500 uppercase tracking-wider font-semibold block mb-1">Avg Latency</span>
              <span className="text-sm font-bold text-zinc-100 font-mono tracking-tight">{latency}ms</span>
            </div>
            <div className="p-3 bg-zinc-950/40 rounded-xl border border-zinc-900">
              <span className="text-[9px] text-zinc-500 uppercase tracking-wider font-semibold block mb-1">Est. Spend</span>
              <span className="text-sm font-bold text-amber-300 font-mono tracking-tight">${cost.toFixed(4)}</span>
            </div>
          </div>

          {/* Simulated chart interface */}
          <div className="bg-zinc-950/60 rounded-xl p-4 border border-zinc-900/80 mb-5">
            <div className="flex items-center justify-between mb-3 text-[10px] text-zinc-500">
              <span>RESPONSE LATENCY TREND (LAST 5M)</span>
              <span className="text-violet-400 font-semibold font-mono">AVG: 812ms</span>
            </div>
            {/* Visual CSS-based mock line chart */}
            <div className="h-24 flex items-end gap-1.5 pt-3">
              {[45, 60, 52, 70, 85, 40, 55, 62, 72, 90, 80, 75, 65, 88, 62, 58, 70, 82, 95].map((val, idx) => (
                <div key={idx} className="flex-1 flex flex-col justify-end h-full group relative">
                  {/* Tooltip */}
                  <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 hidden group-hover:block bg-zinc-900 border border-zinc-800 text-[8px] px-1.5 py-0.5 rounded text-zinc-300 font-mono">
                    {val * 10}ms
                  </div>
                  {/* Bar */}
                  <div 
                    style={{ height: `${val}%` }} 
                    className="w-full bg-violet-600/30 group-hover:bg-violet-500 rounded-t-sm transition-all duration-200" 
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Flow list footer */}
          <div className="space-y-2">
            <span className="text-[9px] font-bold text-zinc-600 uppercase tracking-widest block px-1">Active Tool Pipes</span>
            
            <div className="flex items-center justify-between text-xs p-2.5 bg-zinc-900/30 rounded-xl border border-zinc-900/60">
              <div className="flex items-center gap-2">
                <Cpu className="w-3.5 h-3.5 text-violet-400" />
                <span className="text-zinc-300 font-medium">google-gemini-sdk</span>
              </div>
              <span className="text-[10px] text-emerald-500 font-semibold px-2 py-0.5 rounded bg-emerald-950/20 border border-emerald-900/40 uppercase">active</span>
            </div>

            <div className="flex items-center justify-between text-xs p-2.5 bg-zinc-900/30 rounded-xl border border-zinc-900/60">
              <div className="flex items-center gap-2">
                <Database className="w-3.5 h-3.5 text-blue-400" />
                <span className="text-zinc-300 font-medium">postgresql-database</span>
              </div>
              <span className="text-[10px] text-emerald-500 font-semibold px-2 py-0.5 rounded bg-emerald-950/20 border border-emerald-900/40 uppercase">active</span>
            </div>
          </div>
        </div>
      </main>

      {/* 3. Tech stack & features grid */}
      <section className="border-t border-zinc-900 py-16 bg-zinc-950/20">
        <div className="max-w-7xl mx-auto w-full px-6 lg:px-12 text-center">
          <h2 className="text-xs font-bold uppercase tracking-widest text-violet-500 mb-2">Architected for transparency</h2>
          <p className="text-2xl font-bold text-zinc-200 mb-12">Core Features Checklist</p>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="glass-card p-6 rounded-2xl text-left">
              <Activity className="w-8 h-8 text-violet-500 mb-4" />
              <h3 className="font-bold text-sm text-zinc-200 mb-2">Request Tracing</h3>
              <p className="text-xs text-zinc-500 leading-relaxed">
                Track full request lifecycles. Nest database queries and Wikipedia/Weather tool calls inside parent spans automatically.
              </p>
            </div>

            <div className="glass-card p-6 rounded-2xl text-left">
              <LineChart className="w-8 h-8 text-emerald-500 mb-4" />
              <h3 className="font-bold text-sm text-zinc-200 mb-2">Cost & Tokens Auditing</h3>
              <p className="text-xs text-zinc-500 leading-relaxed">
                Estimate API spend in real-time. Logs inputs and outputs token metrics directly to prometheus gauge maps.
              </p>
            </div>

            <div className="glass-card p-6 rounded-2xl text-left">
              <ShieldCheck className="w-8 h-8 text-blue-500 mb-4" />
              <h3 className="font-bold text-sm text-zinc-200 mb-2">Anomaly Simulation</h3>
              <p className="text-xs text-zinc-500 leading-relaxed">
                Inject mock timeouts, credentials loss, and postgres connection leaks to test resilience and verify alerts.
              </p>
            </div>

            <div className="glass-card p-6 rounded-2xl text-left">
              <Layers className="w-8 h-8 text-amber-500 mb-4" />
              <h3 className="font-bold text-sm text-zinc-200 mb-2">Unified Dashboard</h3>
              <p className="text-xs text-zinc-500 leading-relaxed">
                Consolidate your telemetry. Analyze backend logs, performance metrics, and traces inside a single pane in SigNoz.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="h-14 border-t border-zinc-900/60 px-6 lg:px-12 flex items-center justify-between text-xs text-zinc-600 bg-zinc-950/40">
        <span>AgentScope Observability Platform &copy; 2026</span>
        <span>Built for Hackathons</span>
      </footer>
    </div>
  );
}
