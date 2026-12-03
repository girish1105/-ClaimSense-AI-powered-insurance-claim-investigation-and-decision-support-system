# ClaimSense Test and Verification Results

**Verification date:** 1 December 2026

## Automated Test Suite

The complete suite was run with:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Final result after the structured-Ollama JSON-schema update:

```text
Ran 66 tests
OK
```

Python compilation was verified with:

```powershell
python -m compileall -q src tests
```

JavaScript syntax was verified with:

```powershell
node --check src\ui\app.js
```

## Live Verification

The API and UI were started with:

```powershell
python -m uvicorn src.api.app:create_app --factory --host 127.0.0.1 --port 8000
```

Verified live behavior:

| Check | Result |
|---|---|
| `/api/health` | HTTP success; `{"status":"ok"}` |
| `/ui/` | HTTP 200 |
| `/api/dashboard` | Returned live claim metrics |
| CLM1006 deterministic analysis | Water damage, high risk, score 85 |
| CLM1006 agent investigation | Stopped at human approval with `REQUEST_DOCUMENTS` |
| CLM1007 agent investigation | Third-party policy context and missing-information evidence |
| Unconfirmed agent approval | Rejected with HTTP 409 and human-confirmation requirement |
| CLM1006 `/analysis/ai` | HTTP 200 with validated structured JSON |

The final live CLM1006 AI result returned:

- `claim_category`: `WATER_DAMAGE`
- `risk_level`: `HIGH`
- `confidence`: `0.85`
- `policy_check_required`: `true`
- `recommended_action`: `MANUAL_INVESTIGATION`
- policy references from the comprehensive and water-damage policy documents

## Live Ollama Comparison

Both prompts were executed against CLM1001–CLM1007 using `qwen2.5:3b`.

- V1 generally used a `category` object or boolean category key.
- V2 generally showed stronger category context but still returned inconsistent structures.
- CLM1006 returned water damage in both versions.
- CLM1007 returned unclear information in V1 and V2 category flags.

This evidence shows prompt context alone is insufficient. The final API now:

1. supplies a Pydantic JSON schema to Ollama;
2. validates the returned JSON object;
3. validates enums and confidence;
4. rejects invalid responses for manual review.

## Remaining Evidence Gaps

- Browser screenshots have not been created.
- Live prompt-version output should be repeated after updating the prompt templates themselves to return the exact application JSON contract.
- Tests currently cover mock Ollama calls and live Ollama manually, but do not require a live Ollama service.
