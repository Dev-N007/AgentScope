import time
import httpx
import logging
from typing import Dict, Tuple
from opentelemetry.trace import Status, StatusCode
from app.otel import tracer, tool_latency_histogram, otel_logger
from app.config import settings

# Geocoding lookup for major cities to bypass extra API key needs
CITY_COORDINATES: Dict[str, Tuple[float, float]] = {
    "london": (51.5074, -0.1278),
    "new york": (40.7128, -74.0060),
    "tokyo": (35.6762, 139.6503),
    "paris": (48.8566, 2.3522),
    "delhi": (28.6139, 77.2090),
    "san francisco": (37.7749, -122.4194),
    "berlin": (52.5200, 13.4050),
    "sydney": (-33.8688, 151.2093),
    "tokyo": (35.6762, 139.6503),
    "rome": (41.9028, 12.4964),
    "beijing": (39.9042, 116.4074),
    "cairo": (30.0444, 31.2357),
    "toronto": (43.6532, -79.3832),
    "mumbai": (19.0760, 72.8777)
}

async def fetch_weather_api(city: str) -> str:
    """Fetch current weather for a city from Open-Meteo API. Fully instrumented."""
    start_time = time.time()
    city_clean = city.strip().lower()
    
    with tracer.start_as_current_span("weather_tool_execution") as span:
        span.set_attribute("tool.name", "weather")
        span.set_attribute("tool.input", city)
        
        otel_logger.info(f"Weather tool invoked for location: {city}")
        
        # Simulated Tool Failure Injection
        if settings.SIMULATE_TOOL_FAIL:
            span.set_status(Status(StatusCode.ERROR, "Simulated Tool Timeout"))
            otel_logger.error("Simulated tool failure triggered in weather tool.")
            tool_latency_histogram.record(time.time() - start_time, {"tool": "weather", "status": "error"})
            raise Exception("Tool Failure: Weather API timed out or returned HTTP 504 Gateway Timeout (simulated).")
            
        lat, lon = CITY_COORDINATES.get(city_clean, (51.5074, -0.1278)) # Default London
        span.set_attribute("weather.resolved_latitude", lat)
        span.set_attribute("weather.resolved_longitude", lon)
        
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                otel_logger.info(f"Sending HTTP GET to Open-Meteo: {url}")
                response = await client.get(url)
                
                span.set_attribute("http.status_code", response.status_code)
                
                if response.status_code != 200:
                    raise Exception(f"Open-Meteo returned status code {response.status_code}")
                
                data = response.json()
                current = data.get("current_weather", {})
                temp = current.get("temperature", "unknown")
                wind = current.get("windspeed", "unknown")
                code = current.get("weathercode", "unknown")
                
                result = f"Current weather in {city.capitalize()}: Temperature: {temp}°C, Wind Speed: {wind} km/h (Weather Code: {code})."
                span.set_attribute("weather.temperature", temp)
                span.set_attribute("tool.output", result)
                
                duration = time.time() - start_time
                tool_latency_histogram.record(duration, {"tool": "weather", "status": "success"})
                
                otel_logger.info(f"Weather tool success: temp={temp}°C, latency={duration:.3f}s")
                return result
                
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            
            duration = time.time() - start_time
            tool_latency_histogram.record(duration, {"tool": "weather", "status": "error"})
            otel_logger.error(f"Weather tool failed with exception: {e}")
            raise e

async def search_wikipedia_api(query: str) -> str:
    """Search factual info from Wikipedia Search API. Fully instrumented."""
    start_time = time.time()
    
    with tracer.start_as_current_span("wikipedia_tool_execution") as span:
        span.set_attribute("tool.name", "wikipedia")
        span.set_attribute("tool.input", query)
        
        otel_logger.info(f"Wikipedia search tool invoked for query: '{query}'")
        
        # Simulated Tool Failure Injection
        if settings.SIMULATE_TOOL_FAIL:
            span.set_status(Status(StatusCode.ERROR, "Simulated Tool Database Query Failure"))
            otel_logger.error("Simulated tool failure triggered in Wikipedia tool.")
            tool_latency_histogram.record(time.time() - start_time, {"tool": "wikipedia", "status": "error"})
            raise Exception("Tool Failure: Wikipedia search failed to query DB (simulated).")
            
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "utf8": 1
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                otel_logger.info(f"Sending HTTP GET to Wikipedia: {url} with query={query}")
                response = await client.get(url, params=params)
                
                span.set_attribute("http.status_code", response.status_code)
                
                if response.status_code != 200:
                    raise Exception(f"Wikipedia Search returned status code {response.status_code}")
                
                data = response.json()
                search_results = data.get("query", {}).get("search", [])
                
                if not search_results:
                    result = f"Wikipedia search returned no results for query '{query}'."
                else:
                    snippets = []
                    for idx, res in enumerate(search_results[:3]):
                        title = res.get("title", "")
                        snippet = res.get("snippet", "").replace("<span class=\"searchmatch\">", "").replace("</span>", "")
                        snippets.append(f"{idx+1}. {title}: {snippet}...")
                    result = f"Wikipedia search results for '{query}':\n" + "\n".join(snippets)
                
                span.set_attribute("tool.output", result)
                
                duration = time.time() - start_time
                tool_latency_histogram.record(duration, {"tool": "wikipedia", "status": "success"})
                
                otel_logger.info(f"Wikipedia search tool success: retrieved {len(search_results)} results, latency={duration:.3f}s")
                return result
                
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            
            duration = time.time() - start_time
            tool_latency_histogram.record(duration, {"tool": "wikipedia", "status": "error"})
            otel_logger.error(f"Wikipedia search tool failed with exception: {e}")
            raise e
