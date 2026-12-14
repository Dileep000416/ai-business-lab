# AI Usage Log — AI Tech Consultant

## 1. Purpose

This document records the use of AI-assisted tools during the development of the AI Tech Consultant platform.

AI assistance was used to support implementation planning, code development, debugging, test design and technical documentation.

The project was developed with human review and verification rather than relying on unverified AI-generated output.

## 2. AI-Assisted Development Activities

| Development area | AI assistance |
|---|---|
| Architecture | Discussing service boundaries and shared Knowledge Brain design |
| Knowledge Brain | Supporting retrieval pipeline, prompt structure and response validation |
| Inbox Agent | Supporting classification, draft workflow and review logic |
| Meeting-to-Scope | Supporting transcript processing, scope comparison and proposal structure |
| Frontend | Supporting component design and user-interface improvements |
| Testing | Helping design test scenarios and investigate failures |
| Documentation | Supporting README, architecture, evaluation and demonstration documentation |

## 3. Model and API Usage

The current Knowledge Brain implementation uses a mock model adapter for answer-generation workflow testing.

No live Claude API calls or paid LLM inference calls were performed during the recorded evaluation.

The mock adapter is intentionally used to test the response pipeline and safe handling of unverified answers without incurring model API costs.

No live comparison between Claude-family models has been completed.

## 4. Human Verification

AI-assisted development outputs were reviewed through:

- Manual inspection of implementation files.
- Running Python and TypeScript checks.
- Executing automated test suites.
- Testing service health endpoints.
- Testing API workflows.
- Checking persistence and reviewer actions.
- Inspecting frontend behavior.

The latest recorded automated test results were:

- Knowledge Brain: 32 passing tests.
- Inbox Agent: 32 passing tests.
- Meeting-to-Scope: 29 passing tests.
- Total: 93 passing automated tests.

## 5. Synthetic and Test Data

The application uses controlled synthetic data for workflow demonstrations:

- Fifty synthetic sample emails for Inbox Agent.
- Three synthetic project examples with baseline and follow-up meeting transcripts for Meeting-to-Scope.
- Ingested Brilliant Directories Solution Center documentation for the Knowledge Brain.

Synthetic data is used for development and functional verification. It should not be interpreted as real customer data or a production evaluation dataset.

## 6. Responsible AI Considerations

The implementation emphasizes:

- Not treating mock-mode answers as verified facts.
- Preserving retrieved source references.
- Routing insufficient-evidence cases for human review.
- Routing high-risk email cases to human attention.
- Requiring reviewer decisions for drafts and proposals.
- Maintaining review history and audit information.
- Clearly documenting limitations instead of presenting unverified results as successful evaluations.

## 7. Known Limitations

- Live Claude model integration and comparison remain incomplete.
- Visual interpretation of article screenshots is not implemented.
- The current email classifier uses keyword-based rules.
- Transcript requirement comparison uses rule-based logic.
- Real-world customer datasets have not been evaluated.

## 8. Conclusion

AI-assisted development helped accelerate implementation, testing and documentation.

Human verification remained an essential part of the development process. The project records its current capabilities and limitations transparently and avoids presenting mock results as real model performance.
