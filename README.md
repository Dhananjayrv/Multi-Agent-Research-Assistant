# Multi-Agent Research Assistant (MARA)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Node.js 20+](https://img.shields.io/badge/node-20%2B-green)

A production-grade, multi-agent research assistant that autonomously plans, executes, verifies, and synthesizes comprehensive research reports from complex questions.

## Overview

MARA is a sophisticated research assistant that decomposes complex research questions into manageable sub-tasks, assigns them to specialized agents, executes research in parallel, verifies evidence against sources, detects conflicts, and synthesizes comprehensive, citation-backed reports.

### Key Features

- **Autonomous Research Planning**: Decomposes complex questions into independent sub-questions
- **Parallel Multi-Agent Execution**: 7 specialized agents (Planner, Web Researcher, Document Researcher, Technical Specialist, Academic Specialist, Critic, Reflector, Fact Checker, Writer)
- **Evidence-Based Verification**: Every claim traced to exact source passages with content hashes
- **Conflict Detection**: Identifies and surfaces contradictory evidence
- **Citation Integrity**: Code-assembled references prevent hallucination
- **Persistent History**: Resume interrupted research, browse past sessions
- **Production-Ready**: Auth, rate limits, observability, Docker deployment

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      CLIENTS                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Web UI    │  │   REST API  │  │  MCP Client │              │
│  │  (Next.js)  │  │  (OpenAPI)  │  │  (Optional) │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
└─────────┼────────────────┼────────────────┼──────────────────────┘
          │                │                │
          ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API GATEWAY (FastAPI)                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Auth      │  │  Rate Limit │  │  Request ID │              │
│  │   Middleware│  │  Middleware │  │  Middleware │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└────────────────────────────┬────────────────────────────────────┘
                             │
          ┌──────────────────┼──────────────────┐
          ▼                  ▼                  ▼
┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
│  RESEARCH API    │  DOCUMENT API      │  ADMIN API         │
│  /api/v1/research│  /api/v1/documents │  /api/v1/admin     │
└────────┬─────────┘ └────────┬─────────┘ └────────┬─────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATION LAYER                           │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              LANGGRAPH ORCHESTRATOR                        │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌──────┐ │   │
│  │  │Planner  │ │Researcher│ │Critic   │ │FactChkr │ │Writer│ │   │
│  │  └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘ └────┬──┘ │   │
│  │       │           │           │           │           │      │   │
│  │       └───────────┴───────────┴───────────┴───────────┘      │   │
│  │                      (Parallel Send)                          │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## Agent Pipeline

```
START
  │
  ▼
┌─────────────────┐
│    PLANNER      │ ◄── Receives: query, depth, preferred_domains
│  (Reasoning LLM)│     Outputs: ResearchPlan (sub_questions[])
└────────┬────────┘
         │ Send(sub_question) × N
         ▼
    ┌─────────┐ ┌─────────┐ ┌─────────┐
    │Researcher│ │Researcher│ │Researcher│  ◄── Parallel via Send API
    │  (Web)   │ │ (Doc)   │ │(Special)│     Each: search → fetch → summarize
    └────┬────┘ └────┬────┘ └────┬────┘
         │           │           │
         └───────────┼───────────┘
                     ▼ (merge via operator.add)
         ┌─────────────────────┐
         │      CRITIC         │ ◄── Receives: all sources
         │  (Reasoning LLM)    │     1. Dedupe + deterministic credibility scoring
         └────────┬────────────┘     2. LLM judges: sufficient? conflicts? off-topic?
                  │
                  ▼
         ┌─────────────────────┐
         │    REFLECTOR        │ ◄── Pure Python (no LLM)
         │  (Deterministic)    │     Checks: revision_count < max_revisions?
                  │             step_count < max_steps?
         ┌──────┴──────┐
         ▼             ▼
    INSUFFICIENT    SUFFICIENT
         │             │
         ▼             ▼
    ┌─────────┐   ┌─────────────┐
    │Researcher│   │    WRITER   │ ◄── Receives: all verified sources
    │(gaps)   │   │(Reasoning LLM)│     Outputs: structured report
    └────┬────┘   └──────┬────────┘
         │               │
         └───────────────┘
                  ▼
                END
```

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

## Usage

### Web Interface

1. Open http://localhost:3000
2. Enter your research question
3. Select depth: Quick (2-3 min), Standard (5-10 min), Deep (10-15 min)
4. Optionally attach documents
5. Click "Start Research"
3. Watch live agent progress
4. Review report with citations, conflicts, and evidence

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

## Deployment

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
|-----------|--------|
| Railway | Connect GitHub repo → Auto-deploys |
| Fly.io | `fly launch` → Deploys Dockerfile |
| Render | Connect repo → Auto-builds |
| DigitalOcean App Platform | Connect GitHub |
| AWS ECS | Push to ECR, deploy to ECS |
| Kubernetes | Helm charts (future) |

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

## Evaluation

```bash
# Offline evaluation (fast, no API costs)
cd backend
python -m app.evaluation --run-offline --question-limit 10 --depth standard

# Live evaluation (real API calls)
python -m app.evaluation --run-live --question-limit 5 --depth standard
```

## Project Structure

```
PROJECT_3_MARA/
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI routes
│   │   ├── agents/        # 7 research agents
│   │   ├── orchestration/ # LangGraph workflow
│   │   ├── research/      # Research logic
│   │   ├── tools/         # Tool registry
│   │   ├── retrieval/     # RAG & search
│   │   ├── evidence/      # Evidence verification
│   │   ├── citations/     # Citation validation
│   │   ├── evaluation/    # Evaluation framework
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   ├── repositories/  # Data access
│   │   ├── workers/       # Background workers
│   │   ├── security/      # Auth, rate limiting
│   │   ├── observability/ # Tracing, metrics
│   │   └── core/          # Config, logging
│   ├── requirements.txt
│   ├── requirements-minimal.txt
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js App Router
│   │   ├── components/    # shadcn/ui components
│   │   ├── features/      # Feature modules
│   │   ├── hooks/         # Custom hooks
│   │   ├── services/      # API clients
│   │   ├── types/         # TypeScript types
│   │   └── styles/        # Tailwind styles
│   ├── package.json
│   └── Dockerfile
├── infrastructure/
│   ├── docker/
│   ├── scripts/
│   └── monitoring/
├── docs/
│   ├── architecture/
│   ├── development/
│   ├── operations/
│   └── security/
├── evals/
│   ├── datasets/
│   └── results/
├── docker-compose.yml
├── docker-compose.prod.yml
├── Caddyfile
├── .env.example
└── README.md
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## Acknowledgments

Built on top of excellent open-source projects:
- [GPT Researcher](https://github.com/assafelovic/gpt-researcher)
- [Multi-Agent Research Assistant](https://github.com/pypi-ahmad/multi-agent-research-assistant)
- [AI Agent Template](https://github.com/phantran/ai-agent-template)
- [Evidence Research Assistant](https://github.com/AnnBennyPuthen/evidence-research-assistant)
- [Enterprise RAG Agent](https://github.com/rajeshpattem/enterprise-rag-agent)

## Contact

**Dhananjay Kumar Singh**
- Email: kdhananjay444@gmail.com
- GitHub: https://github.com/Dhananjayrv
- LinkedIn: https://www.linkedin.com/in/dhananjay-kumar-singh-1b2688236/