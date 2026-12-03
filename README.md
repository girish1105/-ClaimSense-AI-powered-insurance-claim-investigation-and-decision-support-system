# ClaimSense

ClaimSense is an AI-assisted insurance claim investigation and decision-support application for the Python and AI portion of the integrated practical assessment.

The system provides:

- deterministic claim classification and risk analysis;
- missing-information and policy-validity checks;
- structured AI JSON validation;
- a local Ollama integration;
- policy document retrieval;
- authorised investigator chatbot tools;
- a bounded investigation agent;
- a FastAPI REST API;
- a responsive browser interface;
- human-confirmation gates for consequential actions.

The AI does not approve or reject claims automatically.
Claim IDs are assigned sequentially by the API when claims are submitted.

## Requirements

- Windows or another system supported by Python 3.12;
- Python 3.12;
- Ollama running locally for live AI calls;
- `qwen2.5:3b` or another Ollama chat model.

## Installation

```powershell
cd "C:\Users\girishm\OneDrive - MOURI Tech Foundation\Desktop\ClaimSense"
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Optional Ollama setup:

```powershell
ollama pull qwen2.5:3b
ollama serve
```

Copy `.env.example` to `.env` if local environment overrides are needed.

## Run the API and UI

```powershell
python -m uvicorn src.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

Open:

- UI: `http://127.0.0.1:8000/ui/`
- API documentation: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/api/health`

## Run the CLI

```powershell
python src/main.py
python -m src.main
```

The CLI demonstration targets CLM1006.

## Run Tests

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
python -m compileall -q src tests
```

## Main API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API health |
| GET | `/api/dashboard` | Dashboard metrics |
| GET | `/api/claims` | List claims |
| POST | `/api/claims` | Submit a claim |
| GET | `/api/claims/{claim_id}` | Retrieve a claim |
| GET | `/api/claims/{claim_id}/analysis` | Deterministic and RAG analysis |
| POST | `/api/claims/{claim_id}/analysis/ai` | Structured Ollama analysis |
| POST | `/api/policy/search` | Search policy documents |
| POST | `/api/chat` | Investigator chatbot |
| POST | `/api/claims/{claim_id}/status` | Confirmed status update |
| POST | `/api/claims/{claim_id}/investigate` | Bounded investigation agent |
| POST | `/api/claims/{claim_id}/investigate/approve` | Confirm or reject an agent recommendation |

## Human Confirmation

Status updates and agent approvals require explicit confirmation:

- `confirmed: false` or a missing confirmation returns HTTP 409;
- the investigation approval endpoint supports `approve`, `reject`, and
  `request_investigation` decisions;
- these decisions set the claim status to `Approved`, `Rejected`, or
  `Further Investigation` respectively, and only a confirmed request applies
  the status change;
- the investigation agent does not change status while gathering evidence.
  Status changes happen only after a confirmed human decision.

## Configuration

Supported environment variables:

| Variable | Default |
|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` |
| `OLLAMA_MODEL` | `qwen2.5:3b` |
| `OLLAMA_TEMPERATURE` | `0.2` |
| `OLLAMA_MAX_TOKENS` | `512` |
| `OLLAMA_TIMEOUT` | `30.0` |
| `OLLAMA_MAX_RETRIES` | `2` |

## Project Structure

```text
data/                 Claim data
docs/                 Project evidence and prompt comparisons
knowledge_base/       Policy text documents
prompts/              Prompt versions
src/api/              FastAPI application
src/models/           Pydantic data models
src/services/         Analysis, Ollama, RAG, chatbot and agent logic
src/ui/               HTML, CSS and JavaScript interface
src/utils/            JSON and prompt loaders
tests/                Automated test suite
```

## Safety and Limitations

- Policy documents are sample text and must not be treated as real insurance policy guidance.
- RAG uses a dependency-light TF-IDF-style implementation rather than a persistent FAISS/Chroma database.
- Claim records and statuses are held in memory; restarting the API reloads the original JSON dataset and loses newly submitted claims and generated IDs.
- Live AI responses must pass the structured JSON validator before being processed as application data.