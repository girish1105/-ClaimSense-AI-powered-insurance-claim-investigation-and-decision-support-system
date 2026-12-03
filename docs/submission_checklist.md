# ClaimSense Part 1 Submission Checklist

## Source and Configuration

- [x] Python source is present.
- [x] Claim JSON data is present.
- [x] Pydantic models are present.
- [x] `requirements.txt` contains application dependencies.
- [x] `.env.example` is present.
- [x] `README.md` contains installation and run instructions.
- [ ] Real `.env` secret values are configured locally if needed.

## Claim Analysis

- [x] Claim classification module.
- [x] Missing-information detection.
- [x] Manual-investigation detection.
- [x] Risk scoring and explanation.
- [x] Policy validity and policy type validation.
- [x] Conflict detection.
- [x] Repair-estimate validation.
- [x] Structured AI Pydantic contract.
- [x] Invalid JSON/manual-review handling.

## Ollama Integration

- [x] Ollama client integration.
- [x] Environment-configurable model and host.
- [x] Temperature and token configuration.
- [x] Timeout and retry handling.
- [x] 429/rate-limit handling.
- [x] API error handling.
- [x] Usage metadata extraction.
- [x] JSON-schema structured output.
- [ ] Live provider test is run at submission time and recorded.

## Prompt Engineering

- [x] Classification V1 and V2.
- [x] Missing-information prompt.
- [x] Incident-summary prompt.
- [x] Investigation-recommendation prompt.
- [x] Live V1/V2 comparison evidence.
- [ ] Final prompt templates rewritten to return the complete application JSON contract.

## RAG

- [x] Six policy text documents.
- [x] Meaningful paragraph chunks.
- [x] Local TF-IDF-style vector representation.
- [x] Retrieval and cosine ranking.
- [x] Policy references.
- [x] No-sufficient-policy fallback.
- [ ] Persistent vector store such as FAISS or Chroma.

The dependency-light RAG implementation satisfies a basic local retrieval requirement, but the assignment explicitly allows vector-store technologies such as FAISS or Chroma. A persistent vector store is still the strongest submission improvement.

## Chatbot and Tools

- [x] Manual-investigation claim query.
- [x] High-risk explanation query.
- [x] Missing-document query.
- [x] Policy-reference query.
- [x] Status-update query.
- [x] Investigation-note tool.
- [x] Authorised tool routing.
- [x] Human-confirmation gate.
- [ ] LLM-selected tool calling rather than deterministic text routing.

The current chatbot is a deterministic authorised-tool router. The assignment asks for function calling by the AI, so live LLM tool-call selection should be added before calling the chatbot complete.

## Agent Workflow

- [x] Claim retrieval.
- [x] Policy validity.
- [x] Missing information.
- [x] Policy search.
- [x] Incident analysis.
- [x] Repair and claim history.
- [x] Summary and next action.
- [x] Eight-step limit.
- [x] Tool-failure handling.
- [x] Insufficient-information detection.
- [x] Human approval stop.

## REST API

- [x] FastAPI application.
- [x] Dashboard endpoint.
- [x] Claim list/detail/submission endpoints.
- [x] Deterministic analysis endpoint.
- [x] Structured AI endpoint.
- [x] RAG search endpoint.
- [x] Chat endpoint.
- [x] Status endpoint with confirmation.
- [x] Agent investigation and approval endpoints.
- [x] CORS middleware.

## UI

- [x] Dashboard section.
- [x] Claim submission section.
- [x] Claim investigation section.
- [x] Chatbot section.
- [x] Approval section.
- [x] Loading/error states.
- [x] Responsive layout.
- [ ] Browser screenshots.
- [ ] One screenshot of full submission-to-approval flow.

## Testing

- [x] 66-test automated suite.
- [x] Claim-engine tests.
- [x] AI JSON validation tests.
- [x] Ollama mock tests.
- [x] RAG tests.
- [x] REST API tests.
- [x] Chatbot tests.
- [x] Agent tests.
- [x] Prompt-template tests.
- [ ] Minimum ten explicitly assigned end-to-end scenarios documented individually.

## Demonstration

- [ ] Start the API and UI.
- [ ] Submit or select a claim.
- [ ] Run AI analysis.
- [ ] Show retrieved policy references.
- [ ] Run the agent.
- [ ] Demonstrate unconfirmed rejection.
- [ ] Demonstrate confirmed approval.
- [ ] Capture screenshots.
