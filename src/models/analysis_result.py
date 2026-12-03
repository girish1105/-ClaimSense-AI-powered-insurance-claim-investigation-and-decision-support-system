from typing import Literal

from pydantic import BaseModel


class AnalysisResult(BaseModel):

    claim_id: str

    claim_category: Literal[
        "OWN_DAMAGE",
        "THIRD_PARTY_DAMAGE",
        "WATER_DAMAGE",
        "ACCIDENTAL_DAMAGE",
        "UNCLEAR_INFORMATION",
    ]

    risk_score: int

    risk_level: Literal["LOW", "MEDIUM", "HIGH"]

    investigation_required: bool

    explanation: list[str]
