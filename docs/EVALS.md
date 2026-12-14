# Evaluation Report — AI Tech Consultant

## 1. Evaluation Overview

The purpose of this evaluation is to verify the functional behavior, reliability and safety mechanisms of the three services in the AI Tech Consultant platform.

The evaluation covers:

1. Knowledge Brain — ingestion-related components, retrieval pipeline, response validation and escalation handling.
2. Inbox Agent — email classification, draft generation, review workflows, persistence and audit behavior.
3. Meeting-to-Scope — transcript parsing, requirement comparison, feasibility handling, estimation and proposal review.

The current evaluation uses automated software tests and controlled synthetic data. It does not represent a completed live language-model quality benchmark.

## 2. Test Environment

| Component | Technology |
|---|---|
| Knowledge Brain | Python, FastAPI, pytest |
| Inbox Agent | Node.js, TypeScript, Express, Node test runner |
| Meeting-to-Scope | Python, FastAPI, pytest |
| Vector database | ChromaDB |
| Embedding model | Sentence Transformers |
| Retrieval | Vector similarity and BM25 |

## 3. Automated Test Results

The latest recorded automated test run produced the following results.

| Task | Tests passed | Tests failed |
|---|---:|---:|
| Knowledge Brain | 32 | 0 |
| Inbox Agent | 32 | 0 |
| Meeting-to-Scope | 29 | 0 |
| **Total** | **93** | **0** |

### 3.1 Knowledge Brain — 32 Tests

The test suite covers:

- Prompt construction.
- Question validation.
- Response JSON parsing.
- Required response fields.
- Invalid response types.
- Citation reference validation.
- Insufficient-evidence handling.
- Escalation behavior.
- Mock model adapter behavior.
- Answer-generation pipeline behavior.

**Observed result:** 32 tests passed.

### 3.2 Inbox Agent — 32 Tests

The test suites cover:

- Email intent classification.
- Risk and urgency classification.
- High-risk routing.
- Draft generation.
- Mock-mode handling.
- Insufficient-evidence handling.
- Knowledge Brain API failure handling.
- Review decisions.
- Duplicate-review protection.
- Draft version history.
- Feedback persistence.
- Audit records.
- Autonomy eligibility and threshold behavior.

**Observed result:** 32 tests passed.

### 3.3 Meeting-to-Scope — 29 Tests

The test suite covers:

- Transcript requirement extraction.
- Requirement normalization.
- Added and removed requirements.
- Modified and unchanged requirements.
- Out-of-scope detection.
- Feasibility review behavior.
- Mock-mode and insufficient-evidence handling.
- Estimation behavior.
- Proposal creation.
- Review decisions.
- Duplicate-review protection.

**Observed result:** 29 tests passed.

## 4. Knowledge Base Ingestion Statistics

The current indexed dataset contains:

| Metric | Recorded value |
|---|---:|
| Articles ingested | 1,559 |
| Text chunks | 6,433 |
| Chunk size | 220 tokens |
| Chunk overlap | 40 tokens |
| Embedding dimension | 384 |

One permanent 404 response was encountered during ingestion. The remaining articles were processed, and the ingestion run completed with no remaining items.

These are ingestion statistics, not retrieval-accuracy measurements.

## 5. Workflow-Level Verification

### Knowledge Brain

Verified:
- Health endpoint responds successfully.
- Query endpoint retrieves candidate sources.
- Mock-mode responses clearly indicate that answers are not verified.
- Insufficient evidence triggers escalation.
- Escalation records can be retrieved.
- Reviewer decisions can be persisted.

Limitation:
- The current mock adapter does not provide verified live model-generated answers.
- Retrieved source relevance has not yet been measured against a labeled evaluation dataset.

### Inbox Agent

Verified:
- Health endpoint responds successfully.
- Fifty synthetic emails can be seeded and processed.
- Repeated seeding skips previously processed email IDs.
- High-risk emails are routed to review.
- Draft updates, feedback and review history are persisted.
- Mock-mode and insufficient-evidence cases remain subject to human review.

Limitation:
- Emails are synthetic examples.
- Classification uses keyword-based rules.
- Email delivery is not implemented.
- No real customer email dataset has been evaluated.

### Meeting-to-Scope

Verified:
- Health endpoint responds successfully.
- Three sample projects can be analyzed.
- Baseline and follow-up transcripts produce scope comparisons.
- Added, removed, modified and out-of-scope requirements are represented.
- Estimates and proposals are generated.
- Reviewer decisions and duplicate-review protection work.

Limitation:
- Transcript parsing and comparison use rule-based logic.
- Feasibility remains unverified when the Knowledge Brain is in mock mode.
- Estimates are heuristic and have not been validated against historical delivery data.

## 6. Failure and Safety Testing

The implementation includes tests and workflow checks for important failure conditions:

| Scenario | Expected behavior |
|---|---|
| Invalid model response | Reject or safely handle the response |
| Missing citation reference | Do not accept the unsupported citation |
| Insufficient evidence | Mark the answer unverified and escalate |
| Mock model response | Do not treat the answer as verified |
| High-risk email | Route to human review |
| Knowledge Brain unavailable | Handle the API failure |
| Duplicate email processing | Skip previously processed records |
| Duplicate review decision | Reject repeated review |
| Unverified feasibility | Preserve the unverified status |

These checks demonstrate application behavior under controlled test conditions. They do not establish production reliability.

## 7. Language Model Evaluation Status

The assignment calls for comparison of at least two Claude-family models or configurations, including answer quality, cost and latency.

**Status: Not performed.**

The current implementation uses a mock model adapter. No live Claude API calls or paid model evaluations have been performed.

Therefore, this report does not claim:

- A measured answer-accuracy percentage.
- A live model-quality ranking.
- Actual API cost per query.
- Actual model response latency.
- A winning Claude model configuration.

A complete model comparison remains future evaluation work. It should use the same question set, retrieved evidence, evaluation criteria and repeated runs for each model configuration.

Suggested comparison criteria:

1. Factual correctness and evidence support.
2. Citation correctness.
3. Completeness of the response.
4. Appropriate refusal when evidence is insufficient.
5. Response latency.
6. API cost.

## 8. Evaluation Limitations and Future Work

The following evaluations are still required for a more complete assessment:

- A labeled Knowledge Brain question-and-answer benchmark.
- Retrieval precision, recall and ranking measurements.
- A manually labeled email classification dataset.
- Draft correctness and groundedness evaluation.
- A larger set of meeting transcripts with human-reviewed scope changes.
- Estimation accuracy against actual project delivery records.
- Live comparison of at least two Claude-family models or configurations.
- Measured model latency and API cost.
- Visual screenshot understanding evaluation.
- Incremental ingestion and refresh reliability tests.

## 9. Conclusion

The current implementation has 93 passing automated software tests across the three services.

The results demonstrate that the core application workflows, validation paths, review mechanisms and controlled failure handling work under the tested conditions.

However, automated software tests are not a substitute for real-world model evaluation. Live LLM benchmarking, retrieval-quality measurement and broader real-world validation remain outstanding tasks.