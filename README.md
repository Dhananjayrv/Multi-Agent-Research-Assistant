# Multi-Agent Research Assistant (MARA)

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Node.js 20+](https://img.shields.io/badge/node-20%2B-green)

A production-grade, multi-agent research assistant that autonomously plans, executes, verifies, and synthesizes comprehensive research reports from complex questions.

## Overview

MARA is a sophisticated research assistant that decomposes complex research questions into manageable sub-tasks, assigns them to specialized agents, executes research in parallel, verifies evidence against sources, detects conflicts, and synthesizes comprehensive, citation-backed reports.

### Key Features

- **Autonomous Research Planning** — Decomposes complex questions into independent sub-questions
- **Parallel Multi-Agent Execution** — 9 specialized agents (Planner, Web Researcher, Document Researcher, Technical Specialist, Academic Specialist, Critic, Reflector, Fact Checker, Writer)
- **Evidence-Based Verification** — Every claim traced to exact source passages with content hashes
- **Conflict Detection** — Identifies and surfaces contradictory evidence
- **Citation Integrity** — Code-assembled references prevent hallucination
- **Persistent History** — Resume interrupted research, browse past sessions
- **Production-Ready** — Auth, rate limits, observability, Docker deployment

---

## Architecture

```mermaid
graph TB
    subgraph Clients["🖥️ Clients"]
        WebUI["🌐 Web UI\nNext.js 15"]
        RESTAPI["🔌 REST API\nOpenAPI 3.1"]
        MCPClient["🔌 MCP Client\nOptional"]
    end

    subgraph Gateway["🚪 API Gateway (FastAPI)"]
        AuthMW["🔐 Auth Middleware"]
        RateMW["⏱️ Rate Limit Middleware"]
        RequestID["🆔 Request ID Middleware"]
    end

    subgraph APIs["📡 API Layer"]
        ResearchAPI["🔬 Research API\n/api/v1/research"]
        DocumentAPI["📄 Document API\n/api/v1/documents"]
        AdminAPI["👑 Admin API\n/api/v1/admin"]
    end

    subgraph Orchestration["🎭 Orchestration Layer (LangGraph)"]
        LangGraph["🕸️ LangGraph Orchestrator"]
        Planner["📋 Planner\nReasoning LLM"]
        Researchers["🔬 Researchers\nParallel via Send API"]
        Critic["⚖️ Critic\nReasoning LLM"]
        FactChecker["✅ Fact Checker\nReasoning LLM"]
        Reflector["🔍 Reflector\nDeterministic Python"]
        Writer["✍️ Writer\nReasoning LLM"]
    end

    %% Connections
    WebUI --> Gateway
    RESTAPI --> Gateway
    MCPClient --> Gateway

    Gateway --> AuthMW
    Gateway --> RateMW
    Gateway --> RequestID

    AuthMW --> APIs
    RateMW --> APIs
    RequestID --> APIs

    ResearchAPI --> Orchestration
    DocumentAPI --> Orchestration
    AdminAPI --> Orchestration

    LangGraph --> Planner
    LangGraph --> Researchers
    LangGraph --> Critic
    LangGraph --> FactChecker
    LangGraph --> Reflector
    LangGraph --> Writer

    Planner --> Researchers
    Researchers --> Critic
    Critic --> FactChecker
    FactChecker --> Reflector
    Reflector --> Writer
    Reflector -.-> Researchers

    classDef clients fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef gateway fill:#0f172a,stroke:#ef4444,stroke-width:2px,color:#f8fafc;
    classDef apis fill:#0f172a,stroke:#f97316,stroke-width:2px,color:#f8fafc;
    classDef orchestration fill:#0f172a,stroke:#22c55e,stroke-width:2px,color:#f8fafc;

    class WebUI,RESTAPI,MCPClient clients;
    class AuthMW,RateMW,RequestID gateway;
    class ResearchAPI,DocumentAPI,AdminAPI apis;
    class LangGraph,Planner,Researchers,Critic,FactChecker,Reflector,Writer orchestration;
```

---

## Agent Pipeline

```mermaid
flowchart TD
    Start([🚀 START])
    Start --> Planner

    subgraph PlannerNode["📋 PLANNER"]
        PInput["📥 Receives: query, depth, preferred_domains"]
        POutput["📤 Outputs: ResearchPlan (sub_questions[])"]
        PReasoning["🤖 Reasoning LLM"]
    end

    Planner -- "Send(sub_question) x N" --> Researchers

    subgraph Researchers["🔬 PARALLEL RESEARCHERS"]
        WebResearcher["🌐 Web Researcher\nsearch → fetch → summarize"]
        DocResearcher["📄 Document Researcher\nsearch → fetch → summarize"]
        SpecResearcher["🎯 Specialized Researcher\nsearch → fetch → summarize"]
    end

    Researchers -- "merge via operator.add" --> Critic

    subgraph CriticNode["⚖️ CRITIC"]
        CInput["📥 Receives: all sources"]
        CStep1["1️⃣ Dedupe + Deterministic Credibility Scoring"]
        CStep2["2️⃣ LLM Judges: Sufficient? Conflicts? Off-topic?"]
        COutput["📤 Verdict: sufficient / insufficient / conflicts"]
    end

    Critic --> Reflector

    subgraph ReflectorNode["🔍 REFLECTOR (Deterministic)"]
        RCheck1["revision_count < max_revisions?"]
        RCheck2["step_count < max_steps?"]
    end

    Reflector -- "INSUFFICIENT" --> GapResearcher
    Reflector -- "SUFFICIENT" --> Writer

    subgraph GapResearcher["🔬 GAP RESEARCHER"]
        GR["Additional research\nfor identified gaps"]
    end

    GapResearcher --> Critic

    subgraph WriterNode["✍️ WRITER"]
        WInput["📥 Receives: all verified sources"]
        WOutput["📤 Outputs: Structured Report\nExecutive Summary · Findings · Citations\nConflicts · Evidence · Gaps"]
    end

    Writer --> End([🏁 END])

    classDef start fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef planner fill:#0f172a,stroke:#a855f7,stroke-width:2px,color:#f8fafc;
    classDef researchers fill:#0f172a,stroke:#22c55e,stroke-width:2px,color:#f8fafc;
    classDef critic fill:#0f172a,stroke:#ef4444,stroke-width:2px,color:#f8fafc;
    classDef reflector fill:#0f172a,stroke:#eab308,stroke-width:2px,color:#f8fafc;
    classDef gap fill:#0f172a,stroke:#f97316,stroke-width:2px,color:#f8fafc;
    classDef writer fill:#0f172a,stroke:#ec4899,stroke-width:2px,color:#f8fafc;
    classDef endNode fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;

    class Start,End start,endNode;
    class PlannerNode planner;
    class WebResearcher,DocResearcher,SpecResearcher researchers;
    class CriticNode critic;
    class ReflectorNode reflector;
    class GapResearcher gap;
    class WriterNode writer;
```

### Agent Responsibilities

| Agent | Role | Input | Output |
|-------|------|-------|--------|
| **Planner** | Decomposes query into sub-questions | Query, depth, domains | ResearchPlan (sub_questions[]) |
| **Web Researcher** | Searches web, fetches, summarizes | Sub-question | Sources + summaries |
| **Document Researcher** | Searches uploaded docs, summarizes | Sub-question | Sources + summaries |
| **Specialized Researcher** | Domain-specific (arXiv, GitHub, etc.) | Sub-question | Sources + summaries |
| **Critic** | Evaluates evidence quality | All sources | Sufficient / Insufficient / Conflicts |
| **Fact Checker** | Verifies claims against sources | Claims + sources | Verified / Contradicted / Unsupported |
| **Reflector** | Controls loop logic (no LLM) | State | Continue / Complete |
| **Gap Researcher** | Fills identified gaps | Missing areas | Additional sources |
| **Writer** | Synthesizes final report | Verified sources | Structured report with citations |

---

## Quick Start

### Prerequisites

- Docker Desktop 4.0+
- Python 3.11+ (for local development)
- Node.js 20+ (for frontend development)
- Ollama (for local models): `ollama pull llama3.1:8b`

### Local Development

```bash
# Clone the repository
git clone https://github.com/Dhananjayrv/Multi-Agent-Research-Assistant.git
cd Multi-Agent-Research-Assistant

# Copy environment template
cp .env.example .env.development

# Edit .env.development with your API keys
# At minimum, set one of: OPENAI_API_KEY, GROQ_API_KEY, or configure Ollama

# Start all services
docker compose up -d

# Services will be available at:
# - Frontend: http://localhost:3000
# - API: http://localhost:8000
# - API Docs: http://localhost:8000/docs
# - Qdrant: http://localhost:6333
```

### Manual Development (without Docker)

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Frontend (in separate terminal)
cd frontend
npm install
npm run dev

# API will be at http://127.0.0.1:8000
# Frontend at http://127.0.0.1:3000
```

---

## Usage

### Web Interface

1. Open http://localhost:3000
2. Enter your research question
3. Select depth: Quick (2-3 min), Standard (5-10 min), Deep (10-15 min)
4. Optionally attach documents
5. Click "Start Research"
6. Watch live agent progress
7. Review report with citations, conflicts, and evidence

### API Usage

```bash
# Submit research question
curl -X POST http://localhost:8000/api/v1/research \
  -H "Content-Type: application/json" \
  -d '{
    "question": "How does retrieval augmented generation reduce hallucinations in language models?",
    "depth": "standard",
    "preferred_domains": ["arxiv.org", "openai.com"]
  }'

# Response
{
  "research_id": "uuid",
  "status": "queued",
  "message": "Research request accepted"
}

# Check status
curl http://localhost:8000/api/v1/research/{research_id}

# Stream live events
curl -N http://localhost:8000/api/v1/research/{research_id}/events

# Get report
curl http://localhost:8000/api/v1/research/{research_id}/report
```

---

## Technology Stack

### Backend

| Layer | Technology |
|-------|------------|
| API Framework | FastAPI 0.115+ |
| Orchestration | LangGraph 0.2+ |
| LLM Integration | LangChain Core, OpenAI, Groq, Ollama |
| Database | PostgreSQL 16 + pgvector |
| Vector Store | Qdrant |
| Cache/Queue | Redis 7 |
| ORM | SQLAlchemy 2.0 async |
| Auth | JWT + API Keys |
| Observability | OpenTelemetry, Langfuse |

### Frontend

| Layer | Technology |
|-------|------------|
| Framework | Next.js 15 (App Router) |
| UI Library | React 18 + Radix UI + Tailwind CSS |
| State Management | TanStack Query + Zustand |
| Streaming | Native EventSource (SSE) |
| Markdown | react-markdown + remark-gfm |

### Infrastructure

| Component | Technology |
|-----------|------------|
| Containerization | Docker, Docker Compose |
| Reverse Proxy | Caddy (auto HTTPS) |
| Database | PostgreSQL 16 + pgvector |
| Vector Search | Qdrant |
| Cache/Broker | Redis 7 |
| Monitoring | OpenTelemetry + Langfuse |

---

## Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | One of | OpenAI API key for reasoning models |
| `GROQ_API_KEY` | One of | Groq API key for fast inference |
| `ANTHROPIC_API_KEY` | One of | Anthropic API key |
| `OLLAMA_BASE_URL` | No | Local Ollama endpoint |
| `TAVILY_API_KEY` | No | Tavily search API key |
| `SECRET_KEY` | Yes | JWT signing secret (32+ chars) |
| `JWT_SECRET_KEY` | Yes | JWT signing secret (32+ chars) |
| `POSTGRES_PASSWORD` | Yes | Database password |
| `SECRET_KEY` | Yes | App secret key |
| `OTEL_ENABLED` | No | Enable OpenTelemetry tracing |
| `LANGFUSE_PUBLIC_KEY` | No | Langfuse public key |
| `LANGFUSE_SECRET_KEY` | No | Langfuse secret key |

### Research Depth Presets

| Depth | Sub-questions | Sources/Sub-q | Max Revisions | Max Steps |
|-------|---------------|---------------|---------------|-----------|
| Quick | 2-3 | 3 | 1 | 5 |
| Standard | 3-5 | 5 | 2 | 10 |
| Deep | 5-8 | 8 | 3 | 20 |

---

## API Reference

### Research Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/research` | Submit research question |
| GET | `/api/v1/research` | List research sessions |
| GET | `/api/v1/research/{id}` | Get research session |
| POST | `/api/v1/research/{id}/cancel` | Cancel running research |
| POST | `/api/v1/research/{id}/resume` | Resume interrupted research |
| GET | `/api/v1/research/{id}/events` | SSE stream for live progress |
| GET | `/api/v1/research/{id}/sources` | List collected sources |
| GET | `/api/v1/research/{id}/evidence` | List extracted evidence |
| GET | `/api/v1/research/{id}/report` | Get generated report |
| GET | `/api/v1/research/{id}/traces` | Get execution traces |
| GET | `/api/v1/research/{id}/export` | Export report (markdown/html/json/pdf) |

### Document Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/documents/upload` | Upload document |
| GET | `/api/v1/documents` | List documents |
| DELETE | `/api/v1/documents/{id}` | Delete document |

### Health Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Basic health check |
| GET | `/ready` | Readiness check |

---

## Deployment

```mermaid
flowchart LR
    subgraph Local["🏠 Local Development"]
        DockerCompose["docker compose up -d"]
    end

    subgraph Production["🏭 Production"]
        EnvProd["cp .env.example .env.production\nEdit with production secrets"]
        Deploy["docker compose -f docker-compose.yml\n-f docker-compose.prod.yml up -d"]
    end

    subgraph Cloud["☁️ Cloud Deployment Options"]
        Railway["Railway\nConnect GitHub → Auto-deploys"]
        Fly["Fly.io\nfly launch → Deploys Dockerfile"]
        Render["Render\nConnect repo → Auto-builds"]
        DigitalOcean["DigitalOcean App Platform\nConnect GitHub"]
        AWS["AWS ECS\nPush to ECR, deploy to ECS"]
        K8s["Kubernetes\nHelm charts (future)"]
    end

    Local --> Production
    Production --> Cloud

    classDef local fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef prod fill:#0f172a,stroke:#ef4444,stroke-width:2px,color:#f8fafc;
    classDef cloud fill:#0f172a,stroke:#22c55e,stroke-width:2px,color:#f8fafc;

    class DockerCompose local;
    class EnvProd,Deploy prod;
    class Railway,Fly,Render,DigitalOcean,AWS,K8s cloud;
```

### Local Development

```bash
docker compose up -d
```

### Production

```bash
# Set production environment variables
cp .env.example .env.production
# Edit .env.production with production secrets

# Deploy
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Cloud Deployment Options

| Platform | Method |
|----------|--------|
| Railway | Connect GitHub repo → Auto-deploys |
| Fly.io | `fly launch` → Deploys Dockerfile |
| Render | Connect repo → Auto-builds |
| DigitalOcean App Platform | Connect GitHub |
| AWS ECS | Push to ECR, deploy to ECS |
| Kubernetes | Helm charts (future) |

---

## Testing

```bash
# Backend tests
cd backend
pytest -v
pytest --cov=app --cov-report=html

# Frontend tests
cd frontend
npm run test
npm run typecheck
npm run lint

# E2E tests
cd frontend
npm run test:e2e
```

---

## Evaluation

```bash
# Offline evaluation (fast, no API costs)
cd backend
python -m app.evaluation --run-offline --question-limit 10 --depth standard

# Live evaluation (real API calls)
python -m app.evaluation --run-live --question-limit 5 --depth standard
```

---

## Project Structure

```mermaid
graph LR
    subgraph Root["PROJECT_3_MARA/"]
        Backend["backend/"]
        Frontend["frontend/"]
        Infra["infrastructure/"]
        Docs["docs/"]
        Evals["evals/"]
        DockerCompose["docker-compose.yml"]
        DockerComposeProd["docker-compose.prod.yml"]
        Caddyfile["Caddyfile"]
        EnvExample[".env.example"]
        Readme["README.md"]
    end

    subgraph Backend["backend/"]
        App["app/"]
        Requirements["requirements.txt"]
        RequirementsMin["requirements-minimal.txt"]
        Dockerfile["Dockerfile"]
        PyProject["pyproject.toml"]
    end

    subgraph App["app/"]
        API["api/\nFastAPI routes"]
        Agents["agents/\n9 research agents"]
        Orchestration["orchestration/\nLangGraph workflow"]
        Research["research/\nResearch logic"]
        Tools["tools/\nTool registry"]
        Retrieval["retrieval/\nRAG & search"]
        Evidence["evidence/\nEvidence verification"]
        Citations["citations/\nCitation validation"]
        Evaluation["evaluation/\nEvaluation framework"]
        Models["models/\nSQLAlchemy models"]
        Schemas["schemas/\nPydantic schemas"]
        Services["services/\nBusiness logic"]
        Repositories["repositories/\nData access"]
        Workers["workers/\nBackground workers"]
        Security["security/\nAuth, rate limiting"]
        Observability["observability/\nTracing, metrics"]
        Core["core/\nConfig, logging"]
    end

    subgraph Frontend["frontend/"]
        Src["src/"]
        Package["package.json"]
        Dockerfile["Dockerfile"]
    end

    subgraph Src["src/"]
        AppDir["app/\nNext.js App Router"]
        Components["components/\nshadcn/ui components"]
        Features["features/\nFeature modules"]
        Hooks["hooks/\nCustom hooks"]
        Services["services/\nAPI clients"]
        Types["types/\nTypeScript types"]
        Styles["styles/\nTailwind styles"]
    end

    subgraph Infra["infrastructure/"]
        Docker["docker/"]
        Scripts["scripts/"]
        Monitoring["monitoring/"]
    end

    subgraph Docs["docs/"]
        Arch["architecture/"]
        Dev["development/"]
        Ops["operations/"]
        Sec["security/"]
    end

    subgraph Evals["evals/"]
        Datasets["datasets/"]
        Results["results/"]
    end

    classDef root fill:#0f172a,stroke:#38bdf8,stroke-width:2px,color:#f8fafc;
    classDef backend fill:#0f172a,stroke:#f97316,stroke-width:2px,color:#f8fafc;
    classDef frontend fill:#0f172a,stroke:#22c55e,stroke-width:2px,color:#f8fafc;
    classDef infra fill:#0f172a,stroke:#a855f7,stroke-width:2px,color:#f8fafc;
    classDef docs fill:#0f172a,stroke:#ec4899,stroke-width:2px,color:#f8fafc;

    class Root root;
    class Backend,App,API,Agents,Orchestration,Research,Tools,Retrieval,Evidence,Citations,Evaluation,Models,Schemas,Services,Repositories,Workers,Security,Observability,Core,Requirements,RequirementsMin,Dockerfile,PyProject backend;
    class Frontend,Src,AppDir,Components,Features,Hooks,Services,Types,Styles,Package,Dockerfile frontend;
    class Infra,Docker,Scripts,Monitoring infra;
    class Docs,Arch,Dev,Ops,Sec docs;
    class Evals,Datasets,Results evals;
```

---

## License

MIT License - see [LICENSE](LICENSE) for details.

---

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

---

## Contact

**Dhananjay Kumar Singh**
- Email: kdhananjay444@gmail.com
- GitHub: https://github.com/Dhananjayrv
- LinkedIn: https://www.linkedin.com/in/dhananjay-kumar-singh-1b2688236/