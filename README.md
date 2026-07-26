# AgentScope – AI Agent Observability Platform

AgentScope is a production-ready, highly polished AI agent observability platform. It demonstrates how developers can transition AI agent execution flows from a "black box" to a "glass pane" using **OpenTelemetry** and **SigNoz**.

The platform integrates a dynamic interactive chat interface built in Next.js, an orchestrator agent in FastAPI using Google Gemini, and a full observability pipeline capturing traces, custom metrics, and warning logs.

---

## 🏗️ System Architecture

```mermaid
graph TD
    User([User / Browser]) <--> |HTTP / JSON / Stream| FE[Next.js Frontend]
    FE <--> |API Calls| BE[FastAPI Backend]
    BE <--> |SQLAlchemy| DB[(PostgreSQL)]
    BE --> |OTLP Traces, Metrics, Logs| Collector[SigNoz OTEL Collector]
    Collector --> |Storage & UI| SigNoz[SigNoz Platform]
    
    BE <--> |Tool Call: Wikipedia Search| Wiki[Wikipedia API]
    BE <--> |Tool Call: Weather Info| Weather[Open-Meteo API]
    BE <--> |AI Synthesis| Gemini[Google Gemini API]
```

Every user query triggers a parent execution trace (`POST /api/chat`) containing child spans for Wikipedia lookups, Weather checks, PostgreSQL queries, and Gemini generation attempts. Timings, metadata (such as model, inputs/outputs, token count, cost), and execution warnings are exported automatically.

---

## ✨ Features

- **Premium Dark UX**: Frosted-glass components, hover-glowing widgets, and sleek layouts.
- **Dynamic Telemetry Viewer**: Real-time trace timeline widget beside the chat window illustrating step-by-step API latency and execution status.
- **Fault Injector Dashboard**: Interactive sidebar toggle switches to inject mock timeout errors, database disconnects, or authentication failures to analyze SRE error logs in SigNoz.
- **Live Tool Pipeline**: Custom integrations with Wikipedia Search and Open-Meteo Weather APIs.
- **Dual Deployment Options**: Full local orchestration or direct integration with SigNoz Cloud endpoints.

---

## 🛠️ Technology Stack

- **Frontend**: Next.js 16 (App Router), TypeScript, Tailwind CSS (v4), Framer Motion, Lucide Icons
- **Backend**: FastAPI (Python 3.12), Uvicorn, SQLAlchemy (PostgreSQL driver)
- **Database**: PostgreSQL (Session & Interaction history logs)
- **Observability**: OpenTelemetry SDK (Python API, FastAPI/SQLAlchemy instrumentations), SigNoz
- **AI Engine**: Google Gemini API (`gemini-1.5-flash`)
- **Containerization**: Docker & Docker Compose

## AI Tools Used
- ChatGPT
- Google AntiGravity

---

## 📂 Folder Structure

```
AgentScope/
├── docker-compose.yml          # Service Orchestration (DB + Backend + Frontend + Collector)
├── .env.example                # Configuration parameters template
├── README.md                   # Core documentation
├── backend/
│   ├── Dockerfile              # Docker recipe for Python/FastAPI environment
│   ├── requirements.txt        # Backend dependencies
│   ├── test_main.py            # Pytest test suite
│   └── app/
│       ├── main.py             # FastAPI App, Middlewares, and Endpoints
│       ├── config.py           # Configuration Management
│       ├── otel.py             # OpenTelemetry Initialization (Traces, Metrics, Logs)
│       ├── db.py               # Postgres database connection and auto-tracing
│       ├── models.py           # SQLAlchemy Database Models (Session, Message)
│       ├── schemas.py          # Pydantic Schemas
│       ├── agent.py            # AI Agent Orchestrator & Gemini Integration
│       └── tools.py            # Weather & Wikipedia Search tools
├── frontend/
│   ├── Dockerfile              # Docker recipe for Next.js Node environment
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.ts
│   └── src/
│       ├── app/
│       │   ├── globals.css     # Global glassmorphism parameters & theme styles
│       │   ├── layout.tsx
│       │   ├── page.tsx        # Landing Page (Simulated health metrics deck)
│       │   └── chat/
│       │       └── page.tsx    # Live Chat Console & Trace UI page
│       ├── components/
│       │   ├── sidebar.tsx     # Session list history & Fault Injector drawer
│       │   ├── chat-window.tsx # Chat interface, quick tag inputs, load states
│       │   └── trace-timeline.tsx # Spans timeline dashboard & SigNoz deep-link
│       └── lib/
│           └── api.ts          # Backend API HTTP fetch wrappers
├── docker/
│   └── otel-collector-config.yaml # OTel Collector configuration pipelines
└── documentation/
    ├── deployment.md           # Cloud deployment manual (Vercel, Render/Railway, Supabase)
    ├── demo_guide.md           # 3-minute hackathon pitching demo guide
    └── presentation.md         # 7-slide slide deck presentation outline
```

---

## 🚀 Running Locally

### Prerequisites
- [Docker & Docker Compose](https://www.docker.com/) installed.
- A **Google Gemini API Key** (Obtain from [Google AI Studio](https://aistudio.google.com/)).

### Step 1: Clone & Configure Variables
Copy the template `.env.example` to `.env` in the root directory:
```bash
cp .env.example .env
```
Open `.env` and fill in your details:
```ini
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

### Step 2: Boot Services
To boot the Next.js frontend, FastAPI backend, PostgreSQL, and OpenTelemetry Collector in one command:
```bash
docker compose up --build -d
```

Once loaded, access the following URLs in your browser:
- **AgentScope Landing Page**: [http://localhost:3000](http://localhost:3000)
- **AgentScope Chat Console**: [http://localhost:3000/chat](http://localhost:3000/chat)
- **FastAPI Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)

### Step 3: Connect SigNoz Dashboard
If you want to view telemetry locally, start a standalone local SigNoz instance or link to SigNoz Cloud:
- **SigNoz Cloud**:
  Uncomment the SigNoz Cloud block in your `.env` file and insert your region URL and Access Ingestion Token:
  ```ini
  SIGNOZ_ENDPOINT=ingest.us.signoz.io:443
  SIGNOZ_ACCESS_TOKEN=your_token_here
  ```
  Restart the docker services to pick up the configurations: `docker compose up -d`.
- **SigNoz Standalone Local**:
  If running SigNoz locally separately, they listen to `localhost:3301` and receive trace data automatically over `localhost:4317`.

---

## 🧪 Testing Backend
You can run automated tests for backend routing, mock LLM generation, and error conditions using pytest:
1. Navigate to backend directory:
   ```bash
   cd backend
   ```
2. Install test dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Execute the tests:
   ```bash
   pytest test_main.py
   ```

---

## 📈 Observability Breakdowns

### 1. Extracted Traces
- **HTTP Request Spans**: Wraps FastAPI routes.
- **SQL Spans**: Auto-traces SQL queries (Select, Insert, Truncate) executing on Postgres.
- **Tool Spans**: Custom spans wrapping Open-Meteo & Wikipedia HTTP client queries.
- **Gemini SDK Spans**: Traces prompt context generation and API retry attempts.

### 2. Custom Metrics Captured
- `agentscope_requests_total`: Aggregated requests received.
- `agentscope_errors_total`: Log of tool, LLM, or database failures.
- `agentscope_llm_latency_seconds`: Frequency histogram measuring Gemini response timings.
- `agentscope_tool_latency_seconds`: Performance timeline comparing Wiki and Weather speeds.
- `agentscope_tokens_total`: Total tokens consumed.
- `agentscope_cost_total`: Estimated API budget consumption in USD.

### 3. Log Records
- Info logs for tool invocations and response summaries.
- Warning logs for Gemini generation retry attempts.
- Error logs for exceptions (timeouts, database pool outages, credentials failures).
