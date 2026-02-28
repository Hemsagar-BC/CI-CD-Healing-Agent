# 🤖 Autonomous CI/CD Healing Agent

An AI-powered DevOps agent that **automatically detects, classifies, fixes, commits, and verifies** CI/CD pipeline failures using a multi-agent LangGraph architecture powered by Google Gemini.

![Architecture](https://img.shields.io/badge/architecture-LangGraph-blue)
![Backend](https://img.shields.io/badge/backend-FastAPI-green)
![Frontend](https://img.shields.io/badge/frontend-React%2018-cyan)
![LLM](https://img.shields.io/badge/LLM-Gemini%202.0%20Flash-orange)

---

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [Docker Setup](#docker-setup)
- [API Endpoints](#api-endpoints)
- [Frontend Dashboard](#frontend-dashboard)
- [Project Structure](#project-structure)
- [Development](#development)

---

## ✨ Features

| Feature | Description |
|---|---|
| **Repo Analysis** | Auto-clones repo, detects language, discovers test files |
| **Test Execution** | Runs tests in isolated Docker sandbox with resource limits |
| **Bug Classification** | 3-tier classification (regex → contextual → LLM fallback) |
| **AI Fix Generation** | Gemini-powered patches with syntax validation & rollback |
| **Git Operations** | Creates branches, commits fixes, pushes — with safety guards |
| **CI Monitoring** | Polls GitHub Actions with SHA-filtered runs & retry logic |
| **Scoring** | Weighted formula: 60% fix ratio + 30% CI + 10% efficiency |
| **Auto-Retry Loop** | Loops fix → commit → verify until CI passes or max retries |
| **Real-Time Dashboard** | React dashboard with live progress, logs, scores |
| **Structured Logging** | Per-node timing, metrics, and error capture |

---

## 🏗️ Architecture

```
START → RepoAnalyzer → TestRunner → BugClassifier
      → FixGenerator → GitOps → CIMonitor
      → (conditional) → ScoringAgent → END
            ↑                     │
            └──── RetryLoop ◄─────┘  (if CI fails & retries left)
```

The pipeline is orchestrated by **LangGraph** as a `StateGraph` with conditional retry edges. Each node is an independent agent with timing instrumentation.

---

## 🛠️ Tech Stack

### Backend
- **FastAPI 0.115** — Async REST API with background tasks
- **LangGraph 0.2.60** — Multi-agent state graph orchestration
- **langchain-google-genai 2.0.8** — Gemini 2.0 Flash integration
- **Docker SDK 7.1** — Sandbox test execution with resource limits
- **GitPython 3.1 + PyGithub 2.5** — Git operations & GitHub API
- **Pydantic v2** — Config validation, data models, serialization

### Frontend
- **React 18.3** + **Vite 6.0** — Fast dev builds
- **TailwindCSS 3.4** — Utility-first styling
- **Zustand 5.0** — Lightweight state management
- **Recharts 2.15** — Score visualization charts
- **Framer Motion 11** — Smooth animations

---

## 📦 Prerequisites

- **Python 3.10+**
- **Node.js 18+** (for frontend)
- **Docker** (for sandbox test execution)
- **Git**
- **GitHub Personal Access Token** (scopes: `repo`, `workflow`)
- **Google Gemini API Key** ([get one here](https://aistudio.google.com/app/apikey))

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd "DevOps Automation"

# Backend
pip install -r backend/requirements.txt

# Frontend
cd frontend
npm install
cd ..
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your GITHUB_TOKEN and GOOGLE_API_KEY
```

### 3. Build the Sandbox Docker Image

```bash
docker build -f docker/Dockerfile.sandbox -t cicd-sandbox:latest .
```

### 4. Start the Backend

```bash
python -m backend.main
# Server starts at http://localhost:8000
```

### 5. Start the Frontend

```bash
cd frontend
npm run dev
# Dashboard at http://localhost:5173
```

---

## 🔐 Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GITHUB_TOKEN` | ✅ | — | GitHub PAT with `repo` + `workflow` scopes |
| `GOOGLE_API_KEY` | ✅ | — | Google Gemini API key |
| `LLM_MODEL` | ❌ | `gemini-2.0-flash` | Gemini model name |
| `LLM_TEMPERATURE` | ❌ | `0.2` | Sampling temperature (0.0–2.0) |
| `SANDBOX_DOCKER_IMAGE` | ❌ | `cicd-sandbox:latest` | Docker image for sandbox |
| `DOCKER_TIMEOUT` | ❌ | `120` | Max seconds per sandbox container (10–600) |
| `MAX_RETRIES` | ❌ | `5` | Maximum heal-retry iterations (1–20) |
| `API_HOST` | ❌ | `0.0.0.0` | FastAPI bind host |
| `API_PORT` | ❌ | `8000` | FastAPI bind port |

---

## 🐳 Docker Setup

### Docker Compose (recommended)

```bash
docker-compose up --build
```

This starts:
- **Backend** at `http://localhost:8000`
- **Frontend** at `http://localhost:3000`
- **Sandbox** image is pre-built

### Manual Docker Builds

```bash
# Build backend
docker build -f docker/Dockerfile -t cicd-backend:latest .

# Build sandbox
docker build -f docker/Dockerfile.sandbox -t cicd-sandbox:latest .

# Run backend
docker run -p 8000:8000 --env-file .env cicd-backend:latest
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/run-agent` | Start a healing run (body: `repo_url`, `team_name`, `leader_name`) |
| `GET` | `/api/status/{run_id}` | Poll current phase, iteration, structured node logs |
| `GET` | `/api/results/{run_id}` | Fetch final `results.json` payload |
| `GET` | `/health` | Liveness probe |

### Example

```bash
# Start a run
curl -X POST http://localhost:8000/api/run-agent \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/user/repo", "team_name": "Alpha", "leader_name": "Dev"}'

# Poll status
curl http://localhost:8000/api/status/<run_id>

# Get results
curl http://localhost:8000/api/results/<run_id>
```

---

## 🖥️ Frontend Dashboard

The React dashboard provides:

- **Input Form** — Submit repo URL, team name, leader name
- **Progress Panel** — Real-time phase tracking with animated indicators
- **Summary Card** — Failures found, fixes applied, iterations, final status
- **Score Panel** — Radial gauge with colour-coded scoring (0–100)
- **Fixes Table** — Detailed per-file fix records with status badges
- **Timeline** — Chronological CI run history
- **Logs Panel** — Structured per-node execution logs with timing
- **Reasoning Panel** — LLM reasoning / explanation display

---

## 📁 Project Structure

```
DevOps Automation/
├── backend/
│   ├── agents/               # LangGraph agent nodes
│   │   ├── repo_analyzer.py  # Clone & analyse repo
│   │   ├── test_runner.py    # Run tests in Docker sandbox
│   │   ├── bug_classifier.py # Classify failures (regex + LLM)
│   │   ├── fix_generator.py  # Generate AI fixes with validation
│   │   ├── git_ops.py        # Branch, commit, push
│   │   ├── ci_monitor.py     # Poll GitHub Actions
│   │   └── scoring.py        # Compute final score
│   ├── api/
│   │   └── routes.py         # FastAPI endpoints + node log capture
│   ├── langgraph/
│   │   ├── state.py          # AgentState TypedDict
│   │   └── workflow.py       # StateGraph with retry loop
│   ├── models/
│   │   └── schemas.py        # Pydantic models (all data types)
│   ├── sandbox/
│   │   └── executor.py       # Docker container execution
│   ├── utils/
│   │   ├── git_utils.py      # Git helpers with safety guards
│   │   ├── logger.py         # Logging setup
│   │   └── results_writer.py # results.json I/O
│   ├── config.py             # Pydantic-settings configuration
│   ├── main.py               # FastAPI app entry point
│   └── requirements.txt      # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/       # 10 React components
│   │   ├── hooks/            # usePolling, useAutoScroll
│   │   ├── pages/            # DashboardPage
│   │   ├── services/         # API client (Axios)
│   │   ├── store/            # Zustand store
│   │   ├── types/            # TypeScript interfaces
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker/
│   ├── Dockerfile            # Backend container
│   └── Dockerfile.sandbox    # Sandbox container
├── docker-compose.yml        # Full-stack orchestration
├── .env.example              # Environment template
├── ARCHITECTURE.md           # System design document
├── PRD.md                    # Product requirements
└── README.md                 # This file
```

---

## 🧑‍💻 Development

### Run Backend in Dev Mode

```bash
python -m backend.main
# Auto-reload enabled via uvicorn
```

### Run Frontend in Dev Mode

```bash
cd frontend
npm run dev
# Vite dev server proxies /api → localhost:8000
```

### Run Tests

```bash
# Backend tests
python -m pytest tests/ -v

# Frontend build check
cd frontend && npm run build
```

---

## 📄 License

MIT

---

Built with ❤️ using LangGraph, Gemini, FastAPI & React
