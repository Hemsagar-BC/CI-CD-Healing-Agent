# PROJECT PRD — Autonomous CI/CD Healing Agent with React Dashboard

## 1. PROJECT OVERVIEW

Build an autonomous DevOps AI system that accepts a GitHub repository URL and automatically detects, fixes, commits, and verifies CI/CD failures using a multi-agent architecture powered by LangGraph.

The system must:

* Clone repository
* Discover and execute test files
* Detect failures
* Classify bug types
* Generate code fixes
* Commit fixes with `[AI-AGENT]` prefix
* Create new branch using strict naming rules
* Monitor CI/CD pipeline
* Iterate until all tests pass or retry limit reached
* Produce `results.json`
* Display results in a production-ready React dashboard

---

## 2. TECH STACK

### Frontend

* React (functional components + hooks)
* TailwindCSS
* Zustand for state management
* Recharts for charts
* Framer Motion for animations

### Backend

* FastAPI
* LangGraph (multi-agent orchestration)
* Docker sandbox execution
* GitPython
* PyGithub

---

## 3. CORE FEATURES

### Agent Capabilities

* Repository cloning and structure analysis
* Test discovery and execution
* Failure log extraction
* Bug classification into:

  * LINTING
  * SYNTAX
  * LOGIC
  * TYPE_ERROR
  * IMPORT
  * INDENTATION
* Patch generation and validation
* Git branch creation and commit automation
* CI/CD monitoring
* Iterative healing with retry limit
* Score calculation
* JSON result generation

### Dashboard Features

* Input form for GitHub repo URL, team name, leader name
* Run summary card
* Score breakdown panel
* Fixes applied table
* CI/CD timeline visualization
* Loading indicators
* Responsive design

---

## 4. BRANCH NAMING RULES

Branch format:
TEAM_NAME_LEADER_NAME_AI_Fix

Rules:

* Uppercase only
* Replace spaces with underscores
* No special characters except underscores
* Must end with `_AI_Fix`

---

## 5. BACKEND ARCHITECTURE

Create multi-agent LangGraph system with following agents:

### RepoAnalyzerAgent

* Clone repo
* Parse structure
* Identify language
* Detect test files

### TestRunnerAgent

* Execute tests inside Docker
* Capture logs
* Extract failures

### BugClassifierAgent

* Parse logs
* Map errors to supported bug types

### FixGeneratorAgent

* Generate patch
* Apply fix
* Validate syntax

### GitOpsAgent

* Create branch
* Commit with `[AI-AGENT]`
* Push to remote

### CIMonitorAgent

* Monitor GitHub Actions
* Track CI runs
* Return pass/fail

### ScoringAgent

* Compute score
* Build results.json

---

## 6. LANGGRAPH WORKFLOW

START → RepoAnalyzer → TestRunner → BugClassifier → FixGenerator → GitOps → CIMonitor → conditional loop → ScoringAgent → END

Retry limit default: 5

---

## 7. API DESIGN

### POST /run-agent

Input:

```
{
  repo_url: string,
  team_name: string,
  leader_name: string
}
```

Output:

```
{
  run_id: string
}
```

### GET /status/{run_id}

Returns progress state

### GET /results/{run_id}

Returns results.json

---

## 8. FRONTEND COMPONENTS

Create following components:

* InputForm
* SummaryCard
* ScorePanel
* FixesTable
* Timeline
* LoadingSpinner
* DashboardPage

Use Zustand for global state.

---

## 9. PROJECT STRUCTURE

```
project-root/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── context/
│   │   └── services/
│
├── backend/
│   ├── agents/
│   ├── langgraph/
│   ├── sandbox/
│   ├── utils/
│   ├── api/
│   └── main.py
│
├── results/
│   └── results.json
│
├── docker/
│   └── Dockerfile
│
└── README.md
```

---

## 10. RESULTS.JSON SCHEMA

```
{
  repo_url: string,
  branch_name: string,
  total_failures: number,
  fixes_applied: number,
  final_status: PASSED | FAILED,
  iterations: number,
  score: number,
  fixes: [
    {
      file: string,
      bug_type: string,
      line: number,
      commit_message: string,
      status: FIXED | FAILED
    }
  ],
  ci_runs: [
    {
      iteration: number,
      status: PASSED | FAILED,
      timestamp: string
    }
  ]
}
```

---

## 11. SANDBOX EXECUTION

* All test execution must run in Docker
* Prevent unsafe code execution
* Capture stdout and stderr logs

---

## 12. IMPORTANT RULES

* No human intervention during execution
* Do not push directly to main branch
* All commits must include `[AI-AGENT]`
* Do not hardcode test file paths
* Must produce results.json
* Retry limit configurable

---

## 13. NON-FUNCTIONAL REQUIREMENTS

* Responsive UI
* Public deployment
* Scalable backend
* Fault-tolerant agent execution
* Async processing
* Detailed logging

---

## 14. CODE GENERATION INSTRUCTIONS FOR AI

When generating code:

* Follow modular architecture
* Write clean reusable components
* Use async APIs
* Implement error handling
* Add comments explaining agent logic
* Ensure strict schema formatting
* Implement Docker sandbox wrapper
* Provide minimal but functional UI
* Maintain separation between frontend and backend

END OF PRD
