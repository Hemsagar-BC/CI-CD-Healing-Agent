# ARCHITECTURE — Autonomous CI/CD Healing Agent

---

## 1. SYSTEM OVERVIEW

The system is an autonomous DevOps AI platform that detects, fixes, commits, and verifies CI/CD failures using a multi-agent architecture orchestrated by LangGraph and visualized through a React dashboard.

The architecture consists of four major layers:

1. React Dashboard (User Interface)
2. Backend API Layer
3. Multi-Agent Execution Layer (LangGraph)
4. Sandbox + Infrastructure Layer

---

## 2. HIGH LEVEL ARCHITECTURE

```mermaid
flowchart TD
    User --> ReactDashboard
    ReactDashboard --> BackendAPI
    BackendAPI --> LangGraph
    LangGraph --> Sandbox
    Sandbox --> TestRunner
    LangGraph --> GitHub
    GitHub --> CI
    CI --> LangGraph
    LangGraph --> ResultsJSON
    ResultsJSON --> BackendAPI
    BackendAPI --> ReactDashboard
```

---

## 3. COMPONENT ARCHITECTURE

```mermaid
flowchart LR
    A[React Dashboard] --> B[FastAPI Backend]
    B --> C[LangGraph Orchestrator]

    C --> D[Repo Analyzer Agent]
    C --> E[Test Runner Agent]
    C --> F[Bug Classifier Agent]
    C --> G[Fix Generator Agent]
    C --> H[GitOps Agent]
    C --> I[CI Monitor Agent]
    C --> J[Scoring Agent]

    E --> K[Docker Sandbox]
    H --> L[GitHub Repository]
    I --> M[GitHub Actions]
    J --> N[results.json]
```

---

## 4. LANGGRAPH WORKFLOW

```mermaid
flowchart TD
    START --> RepoAnalyzer
    RepoAnalyzer --> TestRunner
    TestRunner --> BugClassifier
    BugClassifier --> FixGenerator
    FixGenerator --> GitOps
    GitOps --> CIMonitor
    CIMonitor -->|Fail| RetryLoop
    RetryLoop --> TestRunner
    CIMonitor -->|Pass| ScoringAgent
    ScoringAgent --> END
```

---

## 5. DATA FLOW

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant API
    participant Agents
    participant Docker
    participant GitHub
    participant CI

    User->>UI: Enter Repo URL
    UI->>API: POST /run-agent
    API->>Agents: Start LangGraph execution
    Agents->>Docker: Run tests
    Docker-->>Agents: Logs
    Agents->>GitHub: Commit fixes
    GitHub->>CI: Trigger pipeline
    CI-->>Agents: CI status
    Agents->>API: results.json
    API->>UI: Display dashboard
```

---

## 6. AGENT RESPONSIBILITIES

### Repo Analyzer Agent

* Clone repository
* Parse structure
* Identify languages
* Detect test files

### Test Runner Agent

* Execute tests in Docker
* Capture logs
* Extract failures

### Bug Classifier Agent

* Parse logs
* Map errors to supported bug types

### Fix Generator Agent

* Generate patches
* Apply fixes
* Validate syntax

### GitOps Agent

* Create branch
* Commit fixes with `[AI-AGENT]`
* Push to remote

### CI Monitor Agent

* Monitor GitHub Actions
* Track pipeline runs
* Determine pass/fail

### Scoring Agent

* Compute score
* Generate results.json

---

## 7. SANDBOX ARCHITECTURE

```mermaid
flowchart TD
    Agent --> DockerExecutor
    DockerExecutor --> Container
    Container --> TestExecution
    TestExecution --> Logs
    Logs --> Agent
```

---

## 8. FRONTEND ARCHITECTURE

```mermaid
flowchart LR
    InputForm --> ZustandStore
    ZustandStore --> Dashboard
    Dashboard --> SummaryCard
    Dashboard --> ScorePanel
    Dashboard --> FixesTable
    Dashboard --> Timeline
```

---

## 9. BACKEND MODULE STRUCTURE

```mermaid
flowchart TD
    API --> Controllers
    Controllers --> Agents
    Agents --> LangGraph
    LangGraph --> Sandbox
    Sandbox --> Docker
    Agents --> GitHubUtils
    Agents --> ResultsWriter
```

---

## 10. KEY DESIGN PRINCIPLES

* Multi-agent orchestration
* Autonomous iteration
* Sandbox execution
* GitOps-driven healing
* Event-driven CI monitoring
* Strict schema compliance
* Observability and transparency
* Modular extensibility

---

END OF ARCHITECTURE
