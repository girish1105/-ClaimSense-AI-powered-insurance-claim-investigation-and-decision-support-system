from typing import List, Optional

from pydantic import BaseModel, Field


class Claim(BaseModel):
    claim_id: str
    customer_name: str
    policy_type: str
    policy_number: str
    policy_valid_until: str

    incident_date: str
    claim_submission_date: str

    vehicle_type: str
    vehicle_age: Optional[int] = Field(default=None, ge=0)

    claim_amount: int = Field(..., gt=0)

    repair_estimate: Optional[int] = Field(default=None, ge=0)

    previous_claim_count: int = Field(..., ge=0)

    documents_submitted: List[str]

    incident_description: str
    investigation_status: str


class ClaimSubmissionRequest(BaseModel):
    customer_name: str
    policy_type: str
    policy_number: str
    policy_valid_until: str

    incident_date: str
    claim_submission_date: str

    vehicle_type: str
    vehicle_age: Optional[int] = Field(default=None, ge=0)

    claim_amount: int = Field(..., gt=0)

    repair_estimate: Optional[int] = Field(default=None, ge=0)

    previous_claim_count: int = Field(..., ge=0)

    documents_submitted: List[str]

    incident_description: str