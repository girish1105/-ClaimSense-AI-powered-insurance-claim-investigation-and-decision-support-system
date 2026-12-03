import json

from pydantic import ValidationError

from src.models.ai_analysis import StructuredAIAnalysis


class InvalidAIResponse(ValueError):
    pass


class AIOutputValidator:

    MANDATORY_FIELDS = {
        "claim_id",
        "claim_category",
        "risk_level",
        "confidence",
        "missing_information",
        "policy_check_required",
        "recommended_action",
        "explanation",
    }

    def parse_and_validate(
        self,
        raw_response: str,
        valid_claim_ids: set[str],
    ) -> StructuredAIAnalysis:
        data = self._parse_json(raw_response)
        missing_fields = sorted(
            self.MANDATORY_FIELDS.difference(data)
        )

        if missing_fields:
            raise InvalidAIResponse(
                "Missing mandatory fields: "
                + ", ".join(missing_fields)
            )

        claim_id = data["claim_id"]
        if not isinstance(claim_id, str):
            raise InvalidAIResponse("claim_id must be a string")

        if claim_id not in valid_claim_ids:
            raise InvalidAIResponse(
                f"Unknown claim ID: {claim_id}"
            )

        try:
            return StructuredAIAnalysis.model_validate(data)
        except ValidationError as exc:
            raise InvalidAIResponse(
                f"Invalid structured AI response: {exc}"
            ) from exc

    def _parse_json(self, raw_response: str) -> dict:
        if not isinstance(raw_response, str):
            raise InvalidAIResponse("AI response must be text")

        text = raw_response.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if len(lines) >= 3:
                text = "\n".join(lines[1:-1]).strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InvalidAIResponse(
                f"Invalid JSON response: {exc.msg}"
            ) from exc

        if not isinstance(data, dict):
            raise InvalidAIResponse(
                "AI response JSON must contain an object"
            )

        return data
