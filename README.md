# AI Tech Consultant
Multi-Agent Business Automation Platform
# AI Tech Consultant
## Multi-Agent Business Automation Platform

### 1. Project Overview

AI Tech Consultant is a multi-agent platform designed to automate three connected business workflows for a digital agency.

**Task 1 — Knowledge Brain**

- Ingests Brilliant Directories Solution Center documentation.
- Splits documentation into searchable chunks.
- Uses embeddings, ChromaDB and BM25 for hybrid retrieval.
- Retrieves relevant evidence and supports citations.
- Routes insufficient-evidence cases for human review.

**Task 2 — Inbox Agent**

- Classifies incoming customer emails by intent, risk and urgency.
- Uses the Knowledge Brain to retrieve relevant information.
- Prepares customer response drafts.
- Supports reviewer approval, rejection and escalation.
- Maintains feedback, version history and audit records.

**Task 3 — Meeting-to-Scope**

- Analyzes client meeting transcripts.
- Identifies added, removed and modified requirements.
- Checks feature feasibility using the Knowledge Brain.
- Generates effort estimates and proposal drafts.
- Supports human review and approval.

### 2. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Knowledge Brain | Python, FastAPI, Sentence Transformers, ChromaDB, BM25 |
| Inbox Agent | Node.js, TypeScript, Express |
| Meeting-to-Scope | Python, FastAPI |
| Communication | REST APIs |

### 3. Project Structure

- `frontend/` — Unified application interface
- `task-1-knowledge-brain/` — Knowledge ingestion and retrieval
- `task-2-inbox-agent/` — Email classification and review workflow
- `task-3-meeting-to-scope/` — Transcript analysis and proposal generation
- `shared/` — Shared resources
- `tests/` — Automated tests
- `docs/` — Technical documentation
- `demo/` — Demonstration guide

### 4. Running the Application

Open four separate PowerShell terminals from the project root.

**Terminal 1 — Knowledge Brain**

```powershell
.\task-1-knowledge-brain\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --app-dir task-1-knowledge-brain/app --reload --port 8000
```

**Terminal 2 — Inbox Agent**

```powershell
cd task-2-inbox-agent
npm run dev
```

**Terminal 3 — Meeting-to-Scope**

```powershell
python -m uvicorn main:app --app-dir task-3-meeting-to-scope/app --reload --port 8001
```

**Terminal 4 — Frontend**

```powershell
cd frontend
npm run dev
```

Open the frontend URL printed by Vite, normally `http://localhost:5173`.

### 5. Service Health Checks

- Knowledge Brain: `http://127.0.0.1:8000/health`
- Inbox Agent: `http://127.0.0.1:3000/health`
- Meeting-to-Scope: `http://127.0.0.1:8001/health`

Interactive API documentation:

- Knowledge Brain: `http://127.0.0.1:8000/docs`
- Meeting-to-Scope: `http://127.0.0.1:8001/docs`

### 6. Current Implementation and Limitations

- Knowledge Brain contains 1,559 ingested articles and 6,433 text chunks.
- Inbox Agent uses 50 synthetic sample emails.
- Meeting-to-Scope includes three synthetic project examples, each with baseline and follow-up transcripts.
- Answer generation currently uses a mock model adapter. It does not present unverified answers as factual and routes uncertain cases for human review.
- Article ingestion captures image URLs and alt text; visual screenshot understanding is not implemented.
- Live Claude model comparisons and model cost/latency measurements have not been performed.

### 7. Automated Test Results

| Task | Passing tests |
|---|---:|
| Knowledge Brain | 32 |
| Inbox Agent | 32 |
| Meeting-to-Scope | 29 |
| **Total** | **93** |

All 93 automated tests passed in the latest recorded test run. These are software tests, not 93 live-LLM evaluation scenarios.

### 8. Human Oversight

High-risk emails, insufficient-evidence responses and uncertain feasibility results are routed for human review. Drafts and proposals have reviewer decision and audit workflows.

### 9. Additional Documentation

- `docs/DESIGN.md` — System architecture and technical decisions
- `docs/EVALS.md` — Testing and evaluation results
- `docs/AI_LOG.md` — AI tools and usage record
- `demo/DEMO_SCRIPT.md` — Demonstration walkthrough
