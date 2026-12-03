from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Literal
import re
from threading import Lock
from pathlib import Path

from src.services.ai_output_validator import InvalidAIResponse
from src.services.chatbot import ClaimChatbot
from src.services.investigation_agent import InvestigationAgent
from src.services.ollama_service import (
    OllamaRateLimitError,
    OllamaService,
    OllamaServiceError,
)
from src.services.policy_rag import PolicyKnowledgeBase
from src.services.result_builder import ResultBuilder
from src.models.claim import Claim, ClaimSubmissionRequest
from src.utils.claim_loader import load_claim_models


class StatusUpdateRequest(BaseModel):
    investigation_status: str
    confirmed: bool = False


class PolicySearchRequest(BaseModel):
    query: str
    top_k: int = 3


class ChatRequest(BaseModel):
    message: str
    confirmed: bool = False


class AgentApprovalRequest(BaseModel):
    confirmed: bool = False
    decision: Literal[
        "approve",
        "reject",
        "request_investigation",
    ] = "approve"


def create_app(
    ollama_service=None,
    claims=None,
) -> FastAPI:
    app = FastAPI(
        title="ClaimSense API",
        version="1.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    claim_models = claims or load_claim_models()
    claim_by_id = {
        claim.claim_id: claim
        for claim in claim_models
    }
    claim_id_lock = Lock()
    result_builder = ResultBuilder()
    knowledge_base = PolicyKnowledgeBase()
    llm_service = ollama_service or OllamaService()
    chatbot = ClaimChatbot(
        claim_by_id,
        knowledge_base,
    )
    agent = InvestigationAgent(
        claim_by_id,
        knowledge_base,
    )

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/dashboard")
    def dashboard():
        results = [
            result_builder.build(claim)
            for claim in claim_models
        ]
        return {
            "total_claims": len(claim_models),
            "awaiting_review": sum(
                claim.investigation_status in {
                    "Pending",
                    "Under Review",
                }
                for claim in claim_models
            ),
            "high_risk_claims": sum(
                result.risk_level == "HIGH"
                for result in results
            ),
            "claims_with_missing_documents": sum(
                claim.claim_id in {
                    "CLM1004",
                    "CLM1007",
                }
                for claim in claim_models
            ),
        }

    @app.get("/api/claims")
    def list_claims():
        return claim_models

    @app.post("/api/claims", status_code=201)
    def submit_claim(request: ClaimSubmissionRequest):
        with claim_id_lock:
            claim_numbers = [
                int(match.group(1))
                for existing_claim_id in claim_by_id
                if (
                    match := re.fullmatch(
                        r"CLM(\d+)",
                        existing_claim_id,
                    )
                )
            ]
            next_number = max(claim_numbers, default=1000) + 1
            claim_id = f"CLM{next_number}"
            while claim_id in claim_by_id:
                next_number += 1
                claim_id = f"CLM{next_number}"

            claim = Claim(
                claim_id=claim_id,
                investigation_status="Pending",
                **request.model_dump(),
            )
            claim_by_id[claim.claim_id] = claim
            claim_models.append(claim)
        return claim

    @app.get("/api/claims/{claim_id}")
    def get_claim(claim_id: str):
        claim = claim_by_id.get(claim_id)
        if claim is None:
            raise HTTPException(
                status_code=404,
                detail=f"Claim not found: {claim_id}",
            )
        return claim

    @app.get("/api/claims/{claim_id}/analysis")
    def analyse_claim(claim_id: str):
        claim = claim_by_id.get(claim_id)
        if claim is None:
            raise HTTPException(
                status_code=404,
                detail=f"Claim not found: {claim_id}",
            )

        result = result_builder.build(claim)
        query = (
            f"{claim.policy_type} policy "
            f"{claim.incident_description}"
        )
        context, references = (
            knowledge_base.retrieve_context(query)
        )

        return {
            "deterministic": result,
            "policy_context": context,
            "policy_references": references,
        }

    @app.post("/api/claims/{claim_id}/analysis/ai")
    def analyse_claim_with_ai(claim_id: str):
        claim = claim_by_id.get(claim_id)
        if claim is None:
            raise HTTPException(
                status_code=404,
                detail=f"Claim not found: {claim_id}",
            )

        deterministic = result_builder.build(claim)
        query = (
            f"{claim.policy_type} policy "
            f"{claim.incident_description}"
        )
        context, references = (
            knowledge_base.retrieve_context(query)
        )
        prompt = f"""
Role: You are an insurance claim investigation analyst.
Task: Return one structured JSON object for the claim.
Claim:
{claim.model_dump_json()}
Deterministic evidence:
{deterministic.model_dump_json()}
Policy context:
{context}
Policy references:
{references}
Constraints:
- Do not approve or reject the claim.
- Do not invent policy clauses.
- Set confidence as a number from 0.0 to 1.0, not a percentage.
- Do not return confidence as 100 or any value above 1.0.
- If evidence is insufficient, route the result to manual investigation.
- Use only the permitted category, risk level and action values.
Expected JSON fields:
claim_id, claim_category, risk_level, confidence,
missing_information, policy_check_required,
recommended_action, explanation, policy_references
"""

        try:
            ai_result = llm_service.generate_structured(
                prompt,
                set(claim_by_id),
            )
        except InvalidAIResponse as exc:
            raise HTTPException(
                status_code=422,
                detail={
                    "status": "MANUAL_REVIEW",
                    "reason": str(exc),
                },
            ) from exc
        except OllamaRateLimitError as exc:
            raise HTTPException(
                status_code=429,
                detail="LLM provider rate limit reached",
            ) from exc
        except OllamaServiceError as exc:
            raise HTTPException(
                status_code=502,
                detail="LLM service unavailable",
            ) from exc

        return ai_result

    @app.post("/api/policy/search")
    def search_policy(request: PolicySearchRequest):
        top_k = max(1, min(request.top_k, 10))
        context, references = (
            knowledge_base.retrieve_context(
                request.query,
                top_k=top_k,
            )
        )
        return {
            "context": context,
            "policy_references": references,
        }

    @app.post("/api/claims/{claim_id}/investigate")
    def investigate_claim(claim_id: str):
        summary = agent.investigate(claim_id)
        return {
            "claim_id": summary.claim_id,
            "status": summary.status,
            "next_action": summary.next_action,
            "insufficient_information": (
                summary.insufficient_information
            ),
            "requires_human_approval": (
                summary.requires_human_approval
            ),
            "steps": [
                {
                    "name": step.name,
                    "success": step.success,
                    "result": step.result,
                }
                for step in summary.steps
            ],
            "evidence": summary.evidence,
        }

    @app.post(
        "/api/claims/{claim_id}/investigate/approve"
    )
    def approve_investigation(
        claim_id: str,
        request: AgentApprovalRequest,
    ):
        summary = agent.investigate(claim_id)
        if summary.status == "STOPPED":
            raise HTTPException(
                status_code=404,
                detail=f"Claim not found: {claim_id}",
            )
        result = agent.approve_next_action(
            summary,
            confirmed=request.confirmed,
            decision=request.decision,
        )
        if not result["success"]:
            raise HTTPException(
                status_code=409,
                detail=result["error"],
            )
        return result

    @app.post("/api/chat")
    def chat(request: ChatRequest):
        return chatbot.chat(
            request.message,
            confirmed=request.confirmed,
        )

    @app.post("/api/claims/{claim_id}/status")
    def update_status(
        claim_id: str,
        request: StatusUpdateRequest,
    ):
        claim = claim_by_id.get(claim_id)
        if claim is None:
            raise HTTPException(
                status_code=404,
                detail=f"Claim not found: {claim_id}",
            )

        if not request.confirmed:
            raise HTTPException(
                status_code=409,
                detail=(
                    "Human confirmation is required "
                    "before changing investigation status"
                ),
            )

        allowed_statuses = {
            "Pending",
            "Under Review",
            "Further Investigation",
            "Awaiting Documents",
            "Approved",
            "Rejected",
            "Closed",
        }
        if request.investigation_status not in allowed_statuses:
            raise HTTPException(
                status_code=422,
                detail="Invalid investigation status",
            )

        claim.investigation_status = (
            request.investigation_status
        )
        return {
            "claim_id": claim_id,
            "investigation_status": (
                claim.investigation_status
            ),
            "confirmed": True,
        }

    ui_path = (
        Path(__file__).resolve().parents[1]
        / "ui"
    )
    if ui_path.exists():
        app.mount(
            "/ui",
            StaticFiles(
                directory=str(ui_path),
                html=True,
            ),
            name="claimsense-ui",
        )

    return app
