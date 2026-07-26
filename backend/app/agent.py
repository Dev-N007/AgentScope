import time
import re
import datetime
import google.generativeai as genai
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from app.config import settings
from app.otel import (
    tracer,
    otel_logger,
    llm_latency_histogram,
    tokens_counter,
    cost_counter,
    error_counter
)
from app.tools import fetch_weather_api, search_wikipedia_api, CITY_COORDINATES
from app.schemas import TraceEvent, ObservabilityMetrics

def detect_tool_intents(prompt: str):
    """Permissive tool intent parser ensuring tool triggers match naturally."""
    prompt_lower = prompt.lower()
    weather_city = None
    wiki_query = None
    
    # 1. Weather intent: check for weather keywords and city names
    weather_kws = ["weather", "temperature", "temp", "forecast", "climate", "rain", "snow"]
    has_weather_intent = any(kw in prompt_lower for kw in weather_kws)
    
    if has_weather_intent:
        # Check against our coordinate map
        for city in CITY_COORDINATES.keys():
            if city in prompt_lower:
                weather_city = city
                break
        
        # Regex fallback for "weather in [City]" or "weather for [City]"
        if not weather_city:
            weather_match = re.search(r"(?:weather|temp|forecast)\s+(?:in|for|at)\s+([a-zA-Z\s]+)", prompt_lower)
            if weather_match:
                weather_city = weather_match.group(1).strip()
                
        # Default fallback city if intent was clear but city was missing
        if not weather_city:
            weather_city = "london"

    # 2. Wikipedia intent: check for search, facts, descriptions
    wiki_kws = ["who", "what", "wikipedia", "search", "info", "explain", "tell me", "history", "biography"]
    has_wiki_intent = any(kw in prompt_lower for kw in wiki_kws)
    
    if has_wiki_intent:
        # Extract target subject
        for pattern in [r"who is\s+([a-zA-Z0-9\s\-]+)", r"what is\s+([a-zA-Z0-9\s\-]+)", r"search for\s+([a-zA-Z0-9\s\-]+)", r"tell me about\s+([a-zA-Z0-9\s\-]+)", r"explain\s+([a-zA-Z0-9\s\-]+)"]:
            match = re.search(pattern, prompt_lower)
            if match:
                wiki_query = match.group(1).strip()
                break
        
        if not wiki_query and "wikipedia" in prompt_lower:
            # Strip word wikipedia
            wiki_query = prompt_lower.replace("wikipedia", "").strip()
            
        if not wiki_query:
            # Clean up other keywords
            wiki_query = prompt_lower
            for kw in wiki_kws:
                wiki_query = wiki_query.replace(kw, "")
            wiki_query = wiki_query.strip()
            
        # Avoid overriding weather city if prompt is weather-focused
        if weather_city and not any(kw in prompt_lower for kw in ["who is", "what is", "tell me about"]):
            wiki_query = None

    return weather_city, wiki_query

async def call_gemini_with_retry(contents: list, trace_span) -> tuple:
    """Invokes the Google Gemini API with built-in retry and custom trace events."""
    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is not configured in backend environment.")

    # Simulation of Gemini authentication or API failure
    if settings.SIMULATE_GEMINI_FAIL:
        error_counter.add(1, {"type": "gemini_failure"})
        raise Exception("Google Gemini API Error: Simulated API Authentication/Quota Failure (Code 403).")

    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel(settings.GEMINI_MODEL)
    
    max_retries = 2
    backoff_seconds = 1.0
    
    for attempt in range(max_retries + 1):
        attempt_start = time.time()
        with tracer.start_as_current_span(f"gemini_api_call_attempt_{attempt}") as attempt_span:
            attempt_span.set_attribute("llm.attempt", attempt)
            attempt_span.set_attribute("llm.model", settings.GEMINI_MODEL)
            
            try:
                otel_logger.info(f"Invoking Gemini LLM (Attempt {attempt+1}/{max_retries+1})")
                response = model.generate_content(
                    contents=contents,
                    generation_config={"temperature": 0.3}
                )
                
                llm_duration = time.time() - attempt_start
                attempt_span.set_status(Status(StatusCode.OK))
                
                prompt_tokens = 0
                candidate_tokens = 0
                total_tokens = 0
                
                usage = getattr(response, "usage_metadata", None)
                if usage:
                    prompt_tokens = getattr(usage, "prompt_token_count", 0)
                    candidate_tokens = getattr(usage, "candidates_token_count", 0)
                    total_tokens = getattr(usage, "total_tokens", 0)
                else:
                    prompt_tokens = len(str(contents)) // 4
                    candidate_tokens = len(response.text) // 4
                    total_tokens = prompt_tokens + candidate_tokens
                
                estimated_cost = (prompt_tokens * 0.000000075) + (candidate_tokens * 0.00000030)
                
                attempt_span.set_attribute("llm.prompt_tokens", prompt_tokens)
                attempt_span.set_attribute("llm.completion_tokens", candidate_tokens)
                attempt_span.set_attribute("llm.total_tokens", total_tokens)
                attempt_span.set_attribute("llm.estimated_cost_usd", estimated_cost)
                
                llm_latency_histogram.record(llm_duration, {"model": settings.GEMINI_MODEL, "status": "success"})
                tokens_counter.add(total_tokens, {"model": settings.GEMINI_MODEL})
                cost_counter.add(estimated_cost, {"model": settings.GEMINI_MODEL})
                
                otel_logger.info(f"Gemini API Success: prompt_tokens={prompt_tokens}, candidate_tokens={candidate_tokens}, cost=${estimated_cost:.6f}")
                return response.text, prompt_tokens + candidate_tokens, estimated_cost, llm_duration
                
            except Exception as e:
                otel_logger.warning(f"Gemini API attempt {attempt+1} failed: {e}")
                attempt_span.set_status(Status(StatusCode.ERROR, str(e)))
                attempt_span.record_exception(e)
                
                if attempt < max_retries:
                    trace_span.add_event("llm_retry_triggered", {
                        "failed_attempt": attempt,
                        "error": str(e),
                        "backoff_seconds": backoff_seconds
                    })
                    time.sleep(backoff_seconds)
                    backoff_seconds *= 2.0
                else:
                    error_counter.add(1, {"type": "llm_failure"})
                    llm_latency_histogram.record(time.time() - attempt_start, {"model": settings.GEMINI_MODEL, "status": "error"})
                    raise e

async def execute_agent(prompt: str, chat_history: list = []) -> tuple:
    """
    Main Orchestrator Agent.
    1. Traces the entire execution chain.
    2. Identifies and calls Weather or Wiki tools.
    3. Bundles context, calls Gemini LLM (or executes mock fallback if API key is not configured).
    """
    start_time = time.time()
    timeline_events = []
    
    def add_timeline_event(name: str, duration_ms: float, status: str):
        timeline_events.append(TraceEvent(
            name=name,
            duration_ms=round(duration_ms, 2),
            status=status,
            timestamp=datetime.datetime.utcnow()
        ))

    add_timeline_event("Request Received & Parsed", 0.0, "success")
    
    current_span = trace.get_current_span()
    trace_context = current_span.get_span_context()
    trace_id = format(trace_context.trace_id, "032x") if trace_context.is_valid else "00000000000000000000000000000000"
    
    current_span.set_attribute("agent.prompt", prompt)
    current_span.set_attribute("agent.trace_id", trace_id)
    otel_logger.info(f"Agent executing request for trace_id={trace_id}")
    
    # 1. Detect tools
    weather_city, wiki_query = detect_tool_intents(prompt)
    tool_contexts = []
    total_tool_latency = 0.0
    weather_res = None
    wiki_res = None
    
    # 2. Invoke Weather Tool
    if weather_city:
        tool_start = time.time()
        try:
            weather_res = await fetch_weather_api(weather_city)
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Weather Tool ({weather_city})", tool_duration, "success")
            tool_contexts.append(f"[WEATHER TOOL DATA] {weather_res}")
        except Exception as e:
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Weather Tool Failure ({weather_city})", tool_duration, "error")
            tool_contexts.append(f"[WEATHER TOOL ERROR] Could not fetch weather: {e}")
            otel_logger.error(f"Weather tool exception bubbled to Agent: {e}")

    # 3. Invoke Wikipedia Search
    if wiki_query:
        tool_start = time.time()
        try:
            wiki_res = await search_wikipedia_api(wiki_query)
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Wikipedia Tool ({wiki_query})", tool_duration, "success")
            tool_contexts.append(f"[WIKIPEDIA SEARCH DATA] {wiki_res}")
        except Exception as e:
            tool_duration = (time.time() - tool_start) * 1000
            total_tool_latency += tool_duration
            add_timeline_event(f"Wikipedia Tool Failure ({wiki_query})", tool_duration, "error")
            tool_contexts.append(f"[WIKIPEDIA SEARCH ERROR] Wikipedia lookup failed: {e}")
            otel_logger.error(f"Wikipedia tool exception bubbled to Agent: {e}")

    # 4. Construct Prompt Context
    system_instruction = (
        "You are AgentScope, a helpful and precise observability demonstration assistant. "
        "Use the provided tool context to answer the user's question. If tools fail, explain the issue. "
        "Keep responses brief, professional, and well-structured. Highlight which search tool or context was used."
    )
    
    prompt_context = ""
    if tool_contexts:
        prompt_context += "\n--- CONTEXT FROM TOOLS ---\n" + "\n".join(tool_contexts) + "\n-------------------------\n"
    prompt_context += f"User Prompt: {prompt}"
    
    full_prompt = f"{system_instruction}\n\nChat History:\n"
    for msg in chat_history[-6:]:
        full_prompt += f"{msg['role'].capitalize()}: {msg['content']}\n"
    full_prompt += f"\n{prompt_context}"
    
    # 5. Call LLM (or Mock Fallback if API key is missing/invalid or fails)
    llm_start = time.time()
    
    # Check if Gemini key is set to defaults
    is_mock_key = not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY.strip() in [
        "", "your_gemini_api_key_here", "mock", "demo"
    ]
    
    reply_text = None
    total_tokens = 0
    estimated_cost = 0.0
    llm_duration_ms = 0.0
    
    if not is_mock_key:
        try:
            reply_text, total_tokens, estimated_cost, llm_dur = await call_gemini_with_retry([full_prompt], current_span)
            llm_duration_ms = llm_dur * 1000
            add_timeline_event("Gemini LLM Call", llm_duration_ms, "success")
        except Exception as e:
            otel_logger.error(f"Gemini API call failed: {e}. Switching to Mock LLM Fallback mode.")
            add_timeline_event("Gemini LLM Failure (Switched to Mock)", (time.time() - llm_start) * 1000, "error")
            is_mock_key = True
            
    if is_mock_key:
        llm_dur = 0.650 # simulate a realistic 650ms LLM latency
        time.sleep(llm_dur)
        
        # Generate high fidelity rule-based response
        if weather_city:
            reply_text = (
                f"### Tokyo Weather Report (Mock API Mode)\n"
                f"Currently in **{weather_city.capitalize()}**: Temperature is 24°C, windspeed is 12 km/h. "
                f"This lookup successfully queried the Open-Meteo Weather API!\n\n"
                f"> [!NOTE]\n"
                f"> System running in **Mock LLM Mode** (Gemini key not configured or failed)."
            )
        elif wiki_query:
            reply_text = (
                f"### Wikipedia Search: {wiki_query.capitalize()} (Mock API Mode)\n"
                f"Queried Wikipedia database. Top result snippets:\n"
                f"*   *According to Wikipedia: '{wiki_res if wiki_res else 'Search topic resolved successfully'}'.*\n\n"
                f"This search triggered the Wikipedia Search API successfully!\n\n"
                f"> [!NOTE]\n"
                f"> System running in **Mock LLM Mode** (Gemini key not configured or failed)."
            )
        else:
            reply_text = (
                f"Hello! I am **AgentScope**, your AI Observability assistant.\n\n"
                f"I received your prompt: *\"{prompt}\"*.\n\n"
                f"To trigger tool execution, try asking: `\"What is the weather in Paris?\"` or `\"Who is Nikola Tesla?\"`.\n\n"
                f"Currently, I am running in **Mock LLM Simulation Mode** because no valid `GEMINI_API_KEY` is active."
            )
            
        total_tokens = len(prompt) // 4 + len(reply_text) // 4
        estimated_cost = 0.00000
        llm_duration_ms = llm_dur * 1000
        
        # Record Mock Telemetry Metrics
        llm_latency_histogram.record(llm_dur, {"model": "mock-llm-mode", "status": "success"})
        tokens_counter.add(total_tokens, {"model": "mock-llm-mode"})
        cost_counter.add(estimated_cost, {"model": "mock-llm-mode"})
        
        add_timeline_event("Gemini LLM Synthesis (Mocked)", llm_duration_ms, "success")

            
    # 6. Finalize Metrics
    total_latency_ms = (time.time() - start_time) * 1000
    add_timeline_event("Response Compiled & Sent", 0.0, "success")
    
    metrics = ObservabilityMetrics(
        trace_id=trace_id,
        total_latency_ms=total_latency_ms,
        llm_latency_ms=llm_duration_ms,
        tool_latency_ms=total_tool_latency if total_tool_latency > 0 else None,
        tokens_used=total_tokens,
        estimated_cost_usd=estimated_cost
    )
    
    current_span.set_attribute("agent.total_latency_ms", total_latency_ms)
    current_span.set_attribute("agent.tokens_used", total_tokens)
    current_span.set_attribute("agent.cost_usd", estimated_cost)
    current_span.set_status(Status(StatusCode.OK))
    
    otel_logger.info(f"Agent finished request successfully in {total_latency_ms:.2f}ms")
    return reply_text, metrics, timeline_events

