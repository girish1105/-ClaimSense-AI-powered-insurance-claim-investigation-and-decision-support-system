# Prompt Comparison

## Classification Task

The same claim-classification task is represented by two prompt versions:

- `prompts/claim_classification_v1.txt`
- `prompts/claim_classification_v2.txt`

Both prompts ask for a single claim category and forbid explanations or additional categories.

## Context Difference

V1 is a direct role/task prompt.

V2 adds explicit investigation-context guidance and describes why consistent classification is required.

The expected category set is identical in both versions:

- `OWN_DAMAGE`
- `THIRD_PARTY_DAMAGE`
- `WATER_DAMAGE`
- `ACCIDENTAL_DAMAGE`
- `UNCLEAR_INFORMATION`

## Test Cases

The prompt templates should be compared using:

- CLM1001 rear/roadside or bumper damage;
- CLM1002 collision with another vehicle;
- CLM1003 side damage after collision;
- CLM1004 parking reversal damage;
- CLM1005 front-end collision;
- CLM1006 flooded-road engine damage;
- CLM1007 unclear collision details.

## Verified Live Evidence

Live Ollama comparison using `qwen2.5:3b`, temperature `0.2`, and maximum prediction `512`:

| Claim | V1 live output | V2 live output |
|---|---|---|
| CLM1001 | `{"category":"ACCIDENTAL_DAMAGE"}` | `{"OWN_DAMAGE":true}` |
| CLM1002 | `{"category":"ACCIDENTAL_DAMAGE"}` | `{"category":"ACCIDENTAL_DAMAGE"}` |
| CLM1003 | `{"category":"ACCIDENTAL_DAMAGE"}` | `{"OWN_DAMAGE":true}` |
| CLM1004 | `{"OWN_DAMAGE":"OWN_DAMAGE"}` | Boolean category flags |
| CLM1005 | `{"category":"ACCIDENTAL_DAMAGE"}` | `{"category":"ACCIDENTAL_DAMAGE"}` |
| CLM1006 | `{"WATER_DAMAGE":true}` | `{"category":"WATER_DAMAGE"}` |
| CLM1007 | `{"UNCLEAR_INFORMATION":true}` | Boolean category flags |

Neither prompt reliably returned only the plain category string. V2 was more likely to include the category name directly, while V1 more often used a `category` object. CLM1006 was the only direct example where V2 returned the plain category JSON object while V1 used a boolean-key object.

The previous live `/analysis/ai` response was rejected correctly by the Pydantic validator:

- confidence was `100` rather than a value from `0` to `1`;
- recommended action was `Pending`, not a permitted action;
- explanation was a list rather than a string.

The service now supplies `StructuredAIAnalysis.model_json_schema()` to Ollama for JSON-mode structured calls.

## Required Improvement

Before final prompt evidence is complete, run both prompts against the same test claims with:

- the same model;
- the same temperature;
- the same maximum tokens;
- the same claim description;
- the same JSON/output expectation;
- captured classification;
- captured explanation quality;
- captured JSON validity;
- captured low-confidence or invalid-response cases.
