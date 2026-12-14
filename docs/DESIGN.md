# System Design — AI Tech Consultant
## Multi-Agent Business Automation Platform

## 1. Design Overview

AI Tech Consultant is designed as a modular multi-agent platform for automating three connected business workflows in a digital agency:

1. Knowledge retrieval and customer-support assistance.
2. Customer email classification and response drafting.
3. Meeting transcript analysis and project-scope preparation.

The central architectural decision is to build one shared Knowledge Brain and allow the other two agents to consume its API. This avoids duplicating document ingestion and retrieval logic and provides a consistent knowledge source across workflows.

The platform separates the user interface, business workflows, knowledge retrieval, and human-review responsibilities into independent services.

## 2. High-Level Architecture

The system consists of four main layers.

### 2.1 Presentation Layer

**Technology:** React, TypeScript and Vite.

The frontend provides a unified interface with the following modules:

- Overview Dashboard
- Knowledge Chat
- Inbox Review
- Scope Builder
- Activity and review information

The frontend communicates with the backend services through REST API requests using the Vite development proxy.

### 2.2 Knowledge Layer — Task 1

**Technology:** Python, FastAPI, Sentence Transformers, ChromaDB and BM25.

The Knowledge Brain is the shared knowledge service. It ingests Brilliant Directories Solution Center documentation, processes the content and makes it searchable.

Its main responsibilities are:

- Extract article titles, headings and text.
- Capture image URLs and alternative text as metadata.
- Divide content into smaller chunks.
- Generate vector embeddings.
- Store embeddings and metadata in ChromaDB.
- Perform hybrid retrieval.
- Rerank retrieved evidence.
- Prepare evidence-grounded answer requests.
- Return citations and insufficient-evidence information.
- Create and manage escalation records.

The current ingestion dataset contains 1,559 articles and 6,433 chunks.

### 2.3 Workflow Layer — Task 2

**Technology:** Node.js, TypeScript and Express.

The Inbox Agent handles incoming email workflows.

Its responsibilities include:

- Classifying email intent.
- Assessing risk and urgency.
- Identifying messages that require human attention.
- Querying the Knowledge Brain for relevant information.
- Preparing response drafts.
- Maintaining review decisions, feedback and version history.
- Recording audit events.
- Tracking category-level approval patterns for autonomy assessment.

The Inbox Agent does not implement a separate document retrieval system. It uses the Knowledge Brain API.

### 2.4 Workflow Layer — Task 3

**Technology:** Python and FastAPI.

The Meeting-to-Scope service analyzes client meeting transcripts and prepares project-scope proposals.

Its responsibilities include:

- Extracting requirements from meeting transcripts.
- Comparing baseline and follow-up requirements.
- Identifying added, removed, modified, unchanged and out-of-scope requirements.
- Checking feature feasibility through the Knowledge Brain API.
- Producing effort-estimation ranges.
- Preparing proposal records.
- Supporting reviewer decisions and audit history.

The service uses the shared Knowledge Brain rather than maintaining a duplicate knowledge base.

## 3. Knowledge Brain Processing Pipeline

The Knowledge Brain follows a retrieval-based processing architecture.

### 3.1 Ingestion

The ingestion process collects documentation from the Brilliant Directories Solution Center sitemap.

Article content is extracted and prepared for indexing. The current extractor captures text, headings, image URLs and alt text.

### 3.2 Chunking

Long articles are divided into smaller text chunks to make retrieval more focused.

Current configuration:

- Chunk size: 220 tokens.
- Overlap: 40 tokens.
- Indexed chunks: 6,433.

Overlap helps preserve context between neighboring chunks.

### 3.3 Embedding and Vector Storage

Sentence Transformer embeddings represent the text chunks as numerical vectors.

The embeddings and associated metadata are stored in ChromaDB.

The current embedding dimension is 384.

### 3.4 Hybrid Retrieval

The retrieval process combines:

- Dense retrieval using vector similarity.
- Lexical retrieval using BM25.

The combination supports both semantic matching and keyword-based matching.

### 3.5 Reranking

Retrieved candidates are passed through a reranking stage to improve the ordering of relevant evidence.

The reranked results are used as the evidence supplied to the answer-generation pipeline.

### 3.6 Grounded Answer and Citation Validation

The answer-generation service constructs a structured prompt containing the question and retrieved evidence.

The response is expected to follow a JSON structure containing an answer, citations and evidence-related fields.

The service checks:

- Whether the response can be parsed as JSON.
- Whether required response fields exist.
- Whether citation references correspond to retrieved sources.
- Whether insufficient evidence requires escalation.

These checks validate response structure and citation references. They do not independently prove that every generated claim is entailed by its cited source.

### 3.7 Insufficient Evidence and Escalation

When evidence is missing, uncertain or unavailable, the system should avoid presenting an unsupported answer as verified.

The current mock adapter explicitly returns a safe mock-mode response. Such responses are marked as requiring human review.

Escalation records can be retrieved and updated through the Knowledge Brain API.

## 4. Inbox Agent Workflow

The Inbox Agent follows a classification-first workflow.

### Step 1 — Receive Email

An email record is received by the Inbox Agent.

The current demonstration dataset contains 50 synthetic sample emails.

### Step 2 — Classification

The classification service assigns:

- Intent category.
- Risk level.
- Urgency level.
- Human-review requirement.

The current classifier uses configurable keyword-based rules.

### Step 3 — Risk Handling

High-risk messages are routed for human attention before the normal knowledge and drafting workflow proceeds.

Examples include legal threats, fraud and security-related concerns.

### Step 4 — Knowledge Retrieval

For messages eligible for the normal workflow, the agent sends a question to the Knowledge Brain API.

The retrieved evidence and escalation information are used by the draft service.

### Step 5 — Draft Generation

The draft service prepares a customer response using the available Knowledge Brain result.

Mock-mode responses, insufficient evidence, escalation requirements and high-risk messages prevent the system from treating a draft as independently verified.

### Step 6 — Human Review

A reviewer can approve, reject, escalate or request draft changes through the review workflow.

### Step 7 — Feedback and Audit

The system maintains:

- Review decisions.
- Draft versions.
- Reviewer feedback.
- Audit events.
- Duplicate-review protection.

The autonomy tracker uses a threshold of 20 consecutive unchanged eligible approvals per category. Mock-mode or unverified responses do not count toward this threshold.

Approval tracking does not itself authorize automatic email sending. Email delivery is not implemented in the current version.

## 5. Meeting-to-Scope Workflow

The Meeting-to-Scope service converts meeting conversations into structured project-scope information.

### Step 1 — Transcript Input

The service reads the baseline and follow-up meeting transcripts for a project.

The current examples cover three synthetic projects:

- Northstar Retail.
- BrightPath Academy.
- CareConnect Clinic.

### Step 2 — Requirement Extraction

The transcript parser extracts requirement statements and retains their meeting identifiers and original evidence text.

### Step 3 — Scope Comparison

The comparison service analyzes baseline and follow-up requirements.

It identifies:

- Added requirements.
- Removed requirements.
- Modified requirements.
- Unchanged requirements.
- Out-of-scope requests.

The current comparison implementation uses rule-based normalization and feature keyword mappings.

### Step 4 — Feasibility Review

The service sends feature-related questions to the Knowledge Brain API.

The feasibility result preserves retrieved source information and indicates whether evidence is available.

When the Knowledge Brain is in mock mode, feasibility is marked unverified rather than treated as a confirmed technical conclusion.

### Step 5 — Estimation

The estimation service produces low-confidence person-day ranges for included features.

Removed and out-of-scope features are excluded from the included estimate.

Estimates are heuristic planning values, not commitments or guaranteed delivery timelines.

### Step 6 — Proposal Creation

The proposal builder combines:

- Scope changes.
- Feasibility results.
- Effort estimates.
- Assumptions.
- Risks.
- Review information.

The generated proposal remains in a pending-review state.

### Step 7 — Human Approval

A reviewer can approve or reject the proposal and record a review note.

The review decision and related audit information are persisted.

## 6. API and Service Communication

The platform uses REST APIs to keep the services independent.

| Service | Port | Main responsibilities |
|---|---:|---|
| Knowledge Brain | 8000 | Query, health and escalations |
| Inbox Agent | 3000 | Email processing and review |
| Meeting-to-Scope | 8001 | Project analysis and proposal review |
| Frontend | 5173 | User interface |

Important API operations include:

**Knowledge Brain**
- `GET /health`
- `POST /query`
- `GET /escalations`
- `PATCH /escalations/{id}`

**Inbox Agent**
- `GET /health`
- `POST /emails/seed`
- `POST /emails/process`
- `GET /emails`
- `PATCH /emails/{id}/review`
- `POST /emails/{id}/feedback`

**Meeting-to-Scope**
- `GET /health`
- `POST /analyze`
- `GET /proposals`
- `GET /proposals/{proposal_id}`
- `PATCH /proposals/{proposal_id}/review`

## 7. Reliability, Safety and Human Oversight

The architecture includes several safeguards.

### Evidence Awareness

The Knowledge Brain distinguishes mock-mode and insufficient-evidence results from verified answers.

### Risk-Based Routing

High-risk emails are routed to human review before normal drafting.

### Review Before Action

Email drafts and project proposals have reviewer decision workflows. The current application does not send emails or automatically execute approved project work.

### Auditability

The review workflows maintain decision history, feedback and audit information.

### Duplicate Protection

Duplicate email IDs and repeated review decisions are handled to prevent accidental duplicate processing or review actions.

### Persistent State

Review queues, autonomy statistics, escalation records and proposals are persisted using the current service storage mechanisms.

## 8. Design Decisions and Trade-offs

| Design decision | Reason |
|---|---|
| Shared Knowledge Brain API | Avoids duplicating retrieval logic across agents |
| Hybrid retrieval | Combines semantic and keyword matching |
| Chunk overlap | Preserves context across chunk boundaries |
| Separate backend services | Keeps workflows modular and independently testable |
| Structured answer output | Makes response parsing and validation more predictable |
| Human-review workflows | Reduces the risk of unsupported or high-risk autonomous actions |
| Rule-based classification and scope comparison | Provides a testable initial implementation without requiring paid model calls |

## 9. Current Limitations and Future Improvements

The current implementation is a functional MVP with important limitations.

1. **Mock answer generation:** Live Claude model integration and comparison have not been performed.
2. **Visual screenshot understanding:** Image URLs and alt text are captured, but screenshots are not downloaded and visually interpreted.
3. **Retrieval quality:** Relevance needs further evaluation against a manually reviewed question-and-answer dataset.
4. **Email classification:** Current classification is keyword-rule based and should be evaluated against a labeled real-world dataset.
5. **Scope analysis:** Requirement comparison is rule based and requires broader semantic testing.
6. **Estimation:** Estimates are heuristic and need validation against historical project delivery data.
7. **Incremental ingestion:** Automated daily refresh and its operational reliability require further verification.
8. **Production readiness:** Authentication, authorization, deployment security, monitoring and production-grade database management require further work.

## 10. Conclusion

AI Tech Consultant demonstrates how three specialized business workflows can operate through a shared knowledge service.

The Knowledge Brain provides a common retrieval foundation. The Inbox Agent applies that knowledge to customer-support workflows, while Meeting-to-Scope applies it to project discovery and proposal preparation.

The architecture emphasizes modularity, evidence awareness, traceable review decisions and human oversight. These principles provide a foundation for future integration with live language models and production systems.