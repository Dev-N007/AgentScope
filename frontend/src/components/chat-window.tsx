'use client';

import React, { useRef, useEffect, useState } from 'react';
import { Send, Terminal, CloudSun, BookOpen, AlertCircle, Bot, User } from 'lucide-react';
import { Message } from '../lib/api';

interface ChatWindowProps {
  messages: Message[];
  onSendMessage: (text: string) => void;
  isLoading: boolean;
  error: string | null;
}

const QUICK_PROMPTS = [
  { label: "Weather in Tokyo", icon: CloudSun, text: "What is the weather in Tokyo?" },
  { label: "Weather in New York", icon: CloudSun, text: "What is the weather in New York?" },
  { label: "Who is Nikola Tesla?", icon: BookOpen, text: "Who is Nikola Tesla?" },
  { label: "Define OpenTelemetry", icon: Terminal, text: "What is OpenTelemetry and what are its core components?" }
];

export default function ChatWindow({ messages, onSendMessage, isLoading, error }: ChatWindowProps) {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;
    onSendMessage(input.trim());
    setInput('');
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleQuickPrompt = (text: string) => {
    if (isLoading) return;
    onSendMessage(text);
  };

  // Simple formatter to parse line breaks, bullet points, and code fragments
  const formatMessageContent = (content: string) => {
    return content.split('\n').map((line, idx) => {
      // Bold syntax **text**
      let formattedLine = line;
      const boldRegex = /\*\*(.*?)\*\*/g;
      const boldParts = [];
      let lastIndex = 0;
      let match;
      
      // Basic bold formatting
      formattedLine = formattedLine.replace(boldRegex, '<strong>$1</strong>');

      // Bullet points
      if (line.trim().startsWith('- ') || line.trim().startsWith('* ')) {
        return (
          <li key={idx} className="ml-4 list-disc mb-1 text-sm text-zinc-300" dangerouslySetInnerHTML={{ __html: formattedLine.trim().substring(2) }} />
        );
      }
      
      // Empty line
      if (line.trim() === '') {
        return <div key={idx} className="h-2" />;
      }

      return (
        <p key={idx} className="text-sm text-zinc-300 mb-1.5 leading-relaxed" dangerouslySetInnerHTML={{ __html: formattedLine }} />
      );
    });
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-zinc-900/10 text-zinc-300">
      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center p-8">
            <div className="w-12 h-12 rounded-2xl bg-zinc-950/40 border border-zinc-800 flex items-center justify-center mb-4 text-violet-400">
              <Bot className="w-6 h-6" />
            </div>
            <h2 className="text-lg font-bold text-zinc-200">AgentScope Interactive Chat</h2>
            <p className="text-xs text-zinc-500 max-w-sm mt-1.5 leading-relaxed">
              Interact with the weather and wikipedia search capabilities. Every action generates spans and logs pushed directly to SigNoz.
            </p>
            
            {/* Quick Actions Suggestions Grid */}
            <div className="grid grid-cols-2 gap-3 max-w-lg mt-8">
              {QUICK_PROMPTS.map((prompt, idx) => (
                <button
                  key={idx}
                  onClick={() => handleQuickPrompt(prompt.text)}
                  className="glass-card p-3.5 rounded-xl text-left transition text-xs flex gap-2.5 items-start cursor-pointer hover:border-violet-500/40"
                >
                  <prompt.icon className="w-4 h-4 text-violet-400 shrink-0 mt-0.5" />
                  <div>
                    <span className="font-semibold text-zinc-300 block mb-0.5">{prompt.label}</span>
                    <span className="text-[10px] text-zinc-500 line-clamp-1">{prompt.text}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto space-y-6">
            {messages.map((msg, index) => {
              const isUser = msg.role === 'user';
              return (
                <div 
                  key={index} 
                  className={`flex gap-4 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {/* Assistant Icon */}
                  {!isUser && (
                    <div className="w-8 h-8 rounded-full bg-violet-950/30 border border-violet-800/40 flex items-center justify-center text-violet-400 shrink-0">
                      <Bot className="w-4 h-4" />
                    </div>
                  )}

                  {/* Message Bubble */}
                  <div className={`max-w-[85%] rounded-2xl p-4 shadow-md ${
                    isUser 
                      ? 'bg-zinc-800/80 border border-zinc-700/50 text-zinc-100 rounded-tr-none' 
                      : 'bg-zinc-950/40 border border-zinc-800/60 rounded-tl-none'
                  }`}>
                    {/* Metadata Line */}
                    {!isUser && msg.latency_ms && (
                      <div className="flex items-center gap-2 mb-2 text-[9px] text-zinc-500 uppercase tracking-widest font-mono border-b border-zinc-850 pb-1.5">
                        <span>Latency: {msg.latency_ms.toFixed(0)}ms</span>
                        <span>•</span>
                        <span>Tokens: {msg.tokens_used || 0}</span>
                      </div>
                    )}
                    
                    <div className="space-y-1">
                      {formatMessageContent(msg.content)}
                    </div>
                  </div>

                  {/* User Icon */}
                  {isUser && (
                    <div className="w-8 h-8 rounded-full bg-zinc-800 border border-zinc-700 flex items-center justify-center text-zinc-300 shrink-0">
                      <User className="w-4 h-4" />
                    </div>
                  )}
                </div>
              );
            })}
            
            {/* Thinking / Loading indicator */}
            {isLoading && (
              <div className="flex gap-4 justify-start animate-pulse">
                <div className="w-8 h-8 rounded-full bg-violet-950/30 border border-violet-800/40 flex items-center justify-center text-violet-400 shrink-0">
                  <Bot className="w-4 h-4" />
                </div>
                <div className="bg-zinc-950/40 border border-zinc-800/60 rounded-2xl rounded-tl-none p-4 w-[60%] flex flex-col gap-2 shadow-sm">
                  <div className="h-3.5 bg-zinc-850 rounded-full w-2/3" />
                  <div className="h-3.5 bg-zinc-850 rounded-full w-1/2" />
                  <div className="flex items-center gap-1.5 text-[9px] text-zinc-500 mt-2 font-mono uppercase">
                    <span className="w-1.5 h-1.5 rounded-full bg-violet-400 animate-ping" />
                    <span>Resolving agent pipeline...</span>
                  </div>
                </div>
              </div>
            )}

            {/* Error Message block */}
            {error && (
              <div className="bg-rose-950/15 border border-rose-900/40 rounded-xl p-4 flex gap-3 text-rose-300 items-start max-w-xl mx-auto">
                <AlertCircle className="w-5 h-5 shrink-0 mt-0.5 text-rose-500" />
                <div>
                  <span className="text-xs font-semibold block mb-0.5">Pipeline Execution Interrupted</span>
                  <span className="text-[11px] text-rose-400/80 leading-relaxed font-mono block break-words">{error}</span>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Input panel Form */}
      <div className="p-4 border-t border-zinc-800/80 bg-zinc-950/30 backdrop-blur-sm">
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto relative flex items-center gap-3">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={isLoading ? "Executing observability trace..." : "Ask AgentScope anything (e.g. weather, biography)..."}
            rows={1}
            disabled={isLoading}
            className="flex-1 glass-input py-3 pl-4 pr-12 rounded-xl text-sm text-zinc-200 placeholder-zinc-500 resize-none max-h-32 focus:ring-1 focus:ring-violet-500 focus:border-violet-500 min-h-[44px]"
          />
          
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="absolute right-6 top-1/2 -translate-y-1/2 text-zinc-400 hover:text-white disabled:text-zinc-700 disabled:hover:text-zinc-700 p-1.5 rounded-lg transition"
            title="Send prompt"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
        
        {/* Suggestion hints */}
        <div className="max-w-3xl mx-auto flex items-center justify-between text-[10px] text-zinc-600 mt-2 px-1">
          <span>Press Enter to send, Shift+Enter for line break</span>
          <span className="flex items-center gap-1 font-medium text-zinc-500">
            <Bot className="w-3 h-3 text-violet-400" />
            Gemini-1.5-Flash Active
          </span>
        </div>
      </div>
    </div>
  );
}
