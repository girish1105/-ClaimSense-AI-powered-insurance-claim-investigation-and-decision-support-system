from typing import Literal

from pydantic import BaseModel, Field, field_validator


class StructuredAIAnalysis(BaseModel):

    claim_id: str
    claim_category: Literal[
        "OWN_DAMAGE",
        "THIRD_PARTY_DAMAGE",
        "WATER_DAMAGE",
        "ACCIDENTAL_DAMAGE",
        "UNCLEAR_INFORMATION",
    ]
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    confidence: float = Field(ge=0.0, le=1.0)
    missing_information: list[str]
    policy_check_required: bool
    recommended_action: Literal[
        "REQUEST_DOCUMENTS",
        "MANUAL_INVESTIGATION",
        "CONTINUE_INVESTIGATION",
        "HOLD_PENDING_EVIDENCE",
    ]
    explanation: str
    policy_references: list[str] = Field(default_factory=list)

    @field_validator("confidence", mode="before")
    @classmethod
    def reject_non_numeric_confidence(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Confidence must be numeric")
        return value

