# ClaimSense Project Handover

## 1. Project Overview

ClaimSense is a Python and AI insurance claim investigation and decision-support application developed for the ClaimSense portion of the integrated practical assessment.

It helps an investigation team:

- classify claims;
- detect missing or conflicting information;
- calculate risk;
- retrieve policy context;
- request structured AI analysis;
- route consequential changes through human confirmation;
- run a bounded investigation workflow.

The AI does not approve or reject claims automatically.

## 2. Assignment Scope

This workspace implements only **Part 1 — Python and AI**. SQL and Excel deliverables are separate and were not added.

The original Part 1 requirements cover:

- claim dataset and initial setup;
- deterministic claim classification;
- prompt engineering;
- structured AI JSON;
- Ollama/API integration;
- RAG policy knowledge base;
- chatbot and authorised functions;
- agentic workflow;
- full-stack UI;
- testing and evaluation.

## 3. Technology Stack

- Python 3.12
- Pydantic 2
- Ollama Python SDK
- Ollama model `qwen2.5:3b`
- FastAPI
- Uvicorn
- HTML
- CSS
- JavaScript
- Python standard library HTTP/logging/time modules
- Dependency-light local TF-IDF-style RAG

FastAPI and uvicorn are installed and pinned in `requirements.txt`.

## 4. Folder Structure

```text
ClaimSense/
├── .env.example
├── README.md
├── PROJECT_HANDOVER.md
├── requirements.txt
├── data/
│   └── claims.json
├── docs/
│   ├── prompt_comparison.md
│   ├── submission_checklist.md
│   └── test_results.md
├── knowledge_base/
│   ├── claim_submission_timeline.txt
│   ├── comprehensive_policy.txt
│   ├── depreciation_and_repair.txt
│   ├── supporting_documents.txt
│   ├── third_party_policy.txt
│   └── water_damage_exclusions.txt
├── prompts/
│   ├── claim_classification_v1.txt
│   ├── claim_classification_v2.txt
│   ├── incident_summary.txt
│   ├── investigation_recommendation.txt
│   └── missing_information.txt
├── src/
│   ├── api/
│   │   ├── __init__.py
│   │   └── app.py
│   ├── models/
│   │   ├── ai_analysis.py
│   │   ├── analysis_result.py
│   │   └── claim.py
│   ├── services/
│   │   ├── ai_output_validator.py
│   │   ├── chatbot.py
│   │   ├── claim_classifier.py
│   │   ├── claim_validator.py
│   │   ├── explanation_generator.py
│   │   ├── investigation_agent.py
│   │   ├── investigation_detector.py
│   │   ├── missing_info_detector.py
│   │   ├── ollama_service.py
│   │   ├── policy_rag.py
│   │   ├── result_builder.py
│   │   └── risk_engine.py
│   ├── ui/
│   │   ├── app.js
│   │   ├── index.html
│   │   └── styles.css
│   ├── utils/
│   │   ├── claim_loader.py
│   │   ├── json_loader.py
│   │   └── prompt_loader.py
│   └── main.py
└── tests/
    ├── test_api.py
    ├── test_chatbot.py
    ├── test_claim_engine.py
    ├── test_investigation_agent.py
    ├── test_ollama_service.py
    ├── test_policy_rag.py
    └── test_prompt_versions.py

## 5. Important Files

### Data

- `data/claims.json`: seven claim records.

### Models

- `src/models/claim.py`: Pydantic claim input model.
- `src/models/analysis_result.py`: deterministic internal analysis model.
- `src/models/ai_analysis.py`: strict AI JSON contract.

### Services

- `src/services/claim_classifier.py`: keyword-based category classification.
- `src/services/missing_info_detector.py`: missing fields and basic documents.
- `src/services/claim_validator.py`: policy, date, conflict and repair checks.
- `src/services/investigation_detector.py`: manual-investigation decision.
- `src/services/risk_engine.py`: additive risk score.
- `src/services/explanation_generator.py`: explanation list.
- `src/services/result_builder.py`: result aggregation.
- `src/services/ai_output_validator.py`: JSON parsing and validation.
- `src/services/ollama_service.py`: Ollama transport and structured output.
- `src/services/policy_rag.py`: local policy chunking and retrieval.
- `src/services/chatbot.py`: authorised deterministic tool routing.
- `src/services/investigation_agent.py`: bounded investigation workflow.

### API and UI

- `src/api/app.py`: FastAPI endpoints and static UI mounting.
- `src/ui/index.html`: page structure.
- `src/ui/styles.css`: responsive styling.
- `src/ui/app.js`: API integration and interactions.

### Verification

- `tests/`: 66-test automated suite.
- `docs/test_results.md`: test and live verification record.
- `docs/prompt_comparison.md`: V1/V2 evidence.
- `docs/submission_checklist.md`: remaining submission work.

## 6. Architecture and Workflow

```text
Browser UI
    |
    v
FastAPI REST API
    |
    +--> Claim loaders and Pydantic models
    +--> Deterministic classifier/validator/risk engine
    +--> PolicyKnowledgeBase RAG
    +--> OllamaService
    +--> AIOutputValidator
    +--> Authorised chatbot tools
    +--> Bounded InvestigationAgent
```

The CLI flow loads `data/claims.json`, converts records into Pydantic models and demonstrates CLM1006 through Ollama.

The API flow loads claims in memory, aggregates deterministic analysis, retrieves policy context and optionally asks Ollama for structured JSON.

## 7. Implemented Features

### Completed

- Seven-claim JSON dataset.
- Pydantic models.
- Keyword claim classification.
- Missing-information detection.
- Policy type and validity checks.
- Conflict detection.
- Repair estimate checks.
- Manual-investigation detection.
- Risk scoring and explanation.
- Five prompt templates and two classification versions.
- Structured AI JSON schema.
- Mandatory field and enum validation.
- Confidence range validation.
- Known claim-ID validation.
- Invalid JSON manual-review behavior.
- Ollama timeout, retry and configuration support.
- Six policy documents.
- Local RAG retrieval and policy references.
- FastAPI REST endpoints.
- Dashboard, submission and investigation UI.
- Chatbot/tool routing.
- Human confirmation for consequential operations.
- Bounded agent workflow.
- 66-test suite.
- README and evidence documents.

### Partially Completed

- RAG is dependency-light and in-memory, not persistent FAISS/Chroma.
- Chatbot uses deterministic text routing rather than true LLM function-call selection.
- Prompt V1/V2 comparison exists, but templates have not been fully converted to the complete JSON contract.
- Status updates persist only while the API process is running.
- Claim submission data is not written back to `claims.json`.
- Screenshots and the final submitted demonstration are not created.

### Not Implemented

- Persistent database-backed claim storage.
- FAISS or Chroma vector store.
- True LLM tool/function calling.
- Live browser screenshot evidence.
- SQL and Excel portions, outside this workspace scope.

## 8. Known Issues and Remaining Risks

- `Claim.policy_valid_until` and incident dates are plain strings, although validation parses `YYYY-MM-DD`.
- Missing-document checks only cover RC and Driving License and basic category fields.
- Classification is keyword-based and can misclassify context-sensitive claims.
- RAG uses TF-IDF-style cosine ranking and may produce weak matches.
- Investigation notes are held in memory.
- Claim submissions and status updates are held in memory.
- No authentication or role-based investigator authorization exists.
- The chatbot does not use the LLM to select authorised tools.
- Live browser screenshots are not present.
- The live AI endpoint was verified successfully for CLM1006 after schema and confidence-prompt fixes.

## 9. Testing Status

Current automated suite:

- 66 tests pass.
- Source compilation passes.
- JavaScript syntax passes.
- UI, API and live Ollama integration have received verification.

Tests cover:

- claim loading;
- classification;
- missing information;
- risk;
- investigation;
- invalid policy;
- invalid AI JSON;
- enums and confidence;
- Ollama retries and errors;
- RAG retrieval;
- REST endpoints;
- chatbot routing;
- confirmation;
- agent limits;
- prompt templates.

## 10. Exact Run Instructions

Install:

```powershell
python -m pip install -r requirements.txt
```

Run API and UI:

```powershell
python -m uvicorn src.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

Open:

- `http://127.0.0.1:8000/ui/`
- `http://127.0.0.1:8000/docs`

Run tests:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python -m compileall -q src tests
node --check src\ui\app.js
```

## 11. Priority Remaining Tasks

1. Convert V1 and V2 into exact complete-JSON prompts.
2. Run and record live V1/V2 results for all seven claims after the templates are changed.
3. Add true LLM function-call selection with an authorised tool registry.
4. Add a persistent vector store if required by the evaluator.
5. Persist claim submission and status changes.
6. Add at least one screenshot for every final section.
7. Record a complete submission-to-human-approval demonstration.
8. Add live Ollama provider tests to the automated evidence while keeping mocks available.
9. Improve the classifier beyond substring matching.

## 12. Instructions for Another LLM

- Continue from this implementation; do not recreate it.
- Preserve the Pydantic and FastAPI contracts.
- Do not allow the AI to approve/reject claims or mutate status directly.
- Keep all consequential status changes behind `confirmed=true`.
- Keep invalid AI responses in manual-review state.
- Preserve policy references in AI and RAG responses.
- Prefer adding tests before behavior changes.
- Run the complete suite after every major change.
- Do not claim a live provider or screenshot result unless it was actually observed.
- Review `docs/submission_checklist.md` before submission.
