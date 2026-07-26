'use client';

import React, { useEffect, useState } from 'react';
import { 
  Plus, 
  MessageSquare, 
  Settings, 
  Flame, 
  Activity, 
  Database, 
  ShieldAlert, 
  CloudRain, 
  RefreshCw,
  Terminal
} from 'lucide-react';
import { SessionItem, BackendStatus, toggleErrorSimulation } from '../lib/api';

interface SidebarProps {
  sessions: SessionItem[];
  selectedSessionId: string | null;
  onSelectSession: (id: string) => void;
  onCreateSession: () => void;
  status: BackendStatus | null;
  onRefreshStatus: () => void;
}

export default function Sidebar({
  sessions,
  selectedSessionId,
  onSelectSession,
  onCreateSession,
  status,
  onRefreshStatus
}: SidebarProps) {
  const [geminiFail, setGeminiFail] = useState(false);
  const [toolFail, setToolFail] = useState(false);
  const [dbFail, setDbFail] = useState(false);
  const [updating, setUpdating] = useState(false);

  // Sync state with incoming status from parent
  useEffect(() => {
    if (status) {
      setGeminiFail(status.simulated_failures.gemini_fail);
      setToolFail(status.simulated_failures.tool_fail);
      setDbFail(status.simulated_failures.database_fail);
    }
  }, [status]);

  const handleToggle = async (type: 'gemini' | 'tool' | 'db', currentVal: boolean) => {
    setUpdating(true);
    const newConfig = {
      simulate_gemini_fail: type === 'gemini' ? !currentVal : geminiFail,
      simulate_tool_fail: type === 'tool' ? !currentVal : toolFail,
      simulate_database_fail: type === 'db' ? !currentVal : dbFail
    };

    // Optimistic Update
    if (type === 'gemini') setGeminiFail(!currentVal);
    if (type === 'tool') setToolFail(!currentVal);
    if (type === 'db') setDbFail(!currentVal);

    try {
      await toggleErrorSimulation(newConfig);
      onRefreshStatus(); // Fetch fresh status from backend
    } catch (err) {
      console.error('Failed to sync simulated errors:', err);
      // Revert on error
      if (type === 'gemini') setGeminiFail(currentVal);
      if (type === 'tool') setToolFail(currentVal);
      if (type === 'db') setDbFail(currentVal);
    } finally {
      setUpdating(false);
    }
  };

  return (
    <div className="w-80 border-r border-zinc-800/80 bg-zinc-950 flex flex-col h-full text-zinc-300">
      {/* Platform Branding */}
      <div className="p-4 border-b border-zinc-800/80 flex items-center justify-between bg-zinc-950/40">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-violet-600 flex items-center justify-center glow-text">
            <Terminal className="w-4 h-4 text-white" />
          </div>
          <div>
            <h1 className="font-bold text-sm text-zinc-100 tracking-tight leading-none mb-1">AgentScope</h1>
            <p className="text-[10px] text-zinc-500 uppercase tracking-widest leading-none">Observability App</p>
          </div>
        </div>
        
        {/* Connection Status indicator */}
        <div className="flex items-center gap-2">
          <button 
            onClick={onRefreshStatus}
            className="p-1 rounded text-zinc-500 hover:text-zinc-300 hover:bg-zinc-900 transition active:rotate-180 duration-300"
            title="Refresh Status"
          >
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
          
          <div className="flex items-center gap-1 bg-zinc-900 px-2 py-0.5 rounded-full border border-zinc-800 text-[10px]">
            <span className={`w-1.5 h-1.5 rounded-full ${status ? 'bg-emerald-500 glow-dot-green' : 'bg-rose-500 glow-dot-red'}`} />
            <span className="font-medium text-zinc-400">{status ? 'Online' : 'Offline'}</span>
          </div>
        </div>
      </div>

      {/* Action Button: Create New Conversation */}
      <div className="p-4 border-b border-zinc-800/40">
        <button 
          onClick={onCreateSession}
          className="w-full flex items-center justify-center gap-2 bg-zinc-900 border border-zinc-800 hover:bg-zinc-800 hover:border-zinc-700 py-2.5 px-4 rounded-xl text-zinc-200 hover:text-white text-sm font-semibold transition cursor-pointer active:translate-y-[1px]"
        >
          <Plus className="w-4 h-4 text-violet-400" />
          New Conversation
        </button>
      </div>

      {/* History Conversation List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-1">
        <span className="text-[10px] font-bold tracking-widest text-zinc-600 uppercase px-2 mb-2 block">
          History
        </span>
        
        {sessions.length === 0 ? (
          <div className="text-center py-8 text-zinc-600 text-xs">
            No active sessions. Start a new chat!
          </div>
        ) : (
          sessions.map((sess) => {
            const isSelected = sess.id === selectedSessionId;
            return (
              <button
                key={sess.id}
                onClick={() => onSelectSession(sess.id)}
                className={`w-full flex items-center gap-2 px-3 py-2.5 rounded-xl text-left text-sm transition-all duration-200 border cursor-pointer ${
                  isSelected 
                    ? 'bg-violet-950/20 border-violet-800/50 text-violet-200 font-medium' 
                    : 'bg-transparent border-transparent text-zinc-400 hover:bg-zinc-900/60 hover:text-zinc-200'
                }`}
              >
                <MessageSquare className={`w-4 h-4 ${isSelected ? 'text-violet-400' : 'text-zinc-500'}`} />
                <span className="truncate flex-1">{sess.title}</span>
              </button>
            );
          })
        )}
      </div>

      {/* Observability Fault Injector Drawer Panel */}
      <div className="p-4 border-t border-zinc-800 bg-zinc-950/80">
        <div className="flex items-center gap-2 mb-3">
          <Flame className="w-4 h-4 text-orange-500" />
          <h3 className="font-bold text-xs uppercase text-zinc-400 tracking-wider">Fault Injector</h3>
        </div>
        
        <p className="text-[10px] text-zinc-500 mb-4 leading-relaxed">
          Inject infrastructure anomalies to watch traces fail and check SRE metrics inside SigNoz.
        </p>

        <div className="space-y-3.5">
          {/* Toggle 1: Gemini Fail */}
          <div className="flex items-center justify-between gap-3 p-2 bg-zinc-900/40 rounded-lg border border-zinc-850">
            <div>
              <div className="flex items-center gap-1.5">
                <ShieldAlert className="w-3.5 h-3.5 text-zinc-500" />
                <span className="text-xs font-semibold text-zinc-300">Gemini LLM Failure</span>
              </div>
              <p className="text-[9px] text-zinc-500 mt-0.5 leading-snug">Simulates credentials/quota blocks.</p>
            </div>
            
            <button
              onClick={() => handleToggle('gemini', geminiFail)}
              disabled={updating}
              className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
                geminiFail ? 'bg-red-500' : 'bg-zinc-800'
              }`}
            >
              <span className={`pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                geminiFail ? 'translate-x-4' : 'translate-x-0'
              }`} />
            </button>
          </div>

          {/* Toggle 2: Weather/Wikipedia Tool Fail */}
          <div className="flex items-center justify-between gap-3 p-2 bg-zinc-900/40 rounded-lg border border-zinc-850">
            <div>
              <div className="flex items-center gap-1.5">
                <CloudRain className="w-3.5 h-3.5 text-zinc-500" />
                <span className="text-xs font-semibold text-zinc-300">Tool Lookup Fail</span>
              </div>
              <p className="text-[9px] text-zinc-500 mt-0.5 leading-snug">Injects timeouts/HTTP 504 errors.</p>
            </div>
            
            <button
              onClick={() => handleToggle('tool', toolFail)}
              disabled={updating}
              className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
                toolFail ? 'bg-red-500' : 'bg-zinc-800'
              }`}
            >
              <span className={`pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                toolFail ? 'translate-x-4' : 'translate-x-0'
              }`} />
            </button>
          </div>

          {/* Toggle 3: DB failure */}
          <div className="flex items-center justify-between gap-3 p-2 bg-zinc-900/40 rounded-lg border border-zinc-850">
            <div>
              <div className="flex items-center gap-1.5">
                <Database className="w-3.5 h-3.5 text-zinc-500" />
                <span className="text-xs font-semibold text-zinc-300">Database Offline</span>
              </div>
              <p className="text-[9px] text-zinc-500 mt-0.5 leading-snug">Disconnects PostgreSQL connection pool.</p>
            </div>
            
            <button
              onClick={() => handleToggle('db', dbFail)}
              disabled={updating}
              className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
                dbFail ? 'bg-red-500' : 'bg-zinc-800'
              }`}
            >
              <span className={`pointer-events-none inline-block h-4 w-4 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                dbFail ? 'translate-x-4' : 'translate-x-0'
              }`} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
