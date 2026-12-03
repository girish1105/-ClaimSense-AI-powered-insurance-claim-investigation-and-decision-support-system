from dataclasses import dataclass, field

from src.services.claim_validator import ClaimValidator
from src.services.missing_info_detector import MissingInfoDetector
from src.services.result_builder import ResultBuilder


@dataclass
class InvestigationStep:
    name: str
    result: dict
    success: bool = True


@dataclass
class InvestigationSummary:
    claim_id: str
    status: str
    next_action: str
    insufficient_information: bool
    steps: list[InvestigationStep] = field(
        default_factory=list
    )
    evidence: dict = field(
        default_factory=dict
    )
    requires_human_approval: bool = True


class InvestigationAgent:

    MAX_STEPS = 8

    def __init__(
        self,
        claim_by_id,
        knowledge_base,
    ):
        self.claim_by_id = claim_by_id
        self.knowledge_base = knowledge_base
        self.validator = ClaimValidator()
        self.missing_detector = MissingInfoDetector()
        self.result_builder = ResultBuilder()

    def investigate(
        self,
        claim_id: str,
    ) -> InvestigationSummary:
        claim = self.claim_by_id.get(claim_id)
        if claim is None:
            return InvestigationSummary(
                claim_id=claim_id,
                status="STOPPED",
                next_action="CLAIM_NOT_FOUND",
                insufficient_information=True,
                steps=[
                    InvestigationStep(
                        name="retrieve_claim",
                        result={
                            "error": (
                                f"Claim not found: "
                                f"{claim_id}"
                            )
                        },
                        success=False,
                    )
                ],
            )

        steps = []
        evidence = {}

        try:
            evidence["claim"] = claim.model_dump()
            steps.append(
                InvestigationStep(
                    name="retrieve_claim",
                    result={
                        "claim_id": claim_id
                    },
                )
            )
        except Exception as exc:
            return self._tool_failure(
                claim_id,
                "retrieve_claim",
                exc,
                steps,
            )

        if len(steps) >= self.MAX_STEPS:
            return self._maximum_steps_summary(
                claim_id,
                steps,
                evidence,
            )

        policy_issues = (
            self.validator.validate_policy_type(
                claim
            )
        )
        policy_issues.extend(
            self.validator.validate_policy_validity(
                claim
            )
        )
        evidence["policy_issues"] = policy_issues
        steps.append(
            InvestigationStep(
                name="check_policy_validity",
                result={
                    "issues": policy_issues
                },
            )
        )

        missing_items = (
            self.missing_detector.detect(claim)
        )
        evidence["missing_information"] = missing_items
        steps.append(
            InvestigationStep(
                name="identify_missing_information",
                result={
                    "missing_information":
                        missing_items
                },
            )
        )

        query = (
            f"{claim.policy_type} policy "
            f"{claim.incident_description}"
        )
        context, references = (
            self.knowledge_base.retrieve_context(
                query,
                top_k=3,
            )
        )
        evidence["policy_context"] = context
        evidence["policy_references"] = references
        steps.append(
            InvestigationStep(
                name="search_policy_knowledge_base",
                result={
                    "policy_references":
                        references
                },
            )
        )

        analysis = (
            self.result_builder.build(claim)
        )
        evidence["classification"] = (
            analysis.claim_category
        )
        evidence["risk_score"] = (
            analysis.risk_score
        )
        evidence["risk_level"] = (
            analysis.risk_level
        )
        evidence["explanation"] = (
            analysis.explanation
        )
        steps.append(
            InvestigationStep(
                name="analyse_incident",
                result={
                    "claim_category":
                        analysis.claim_category,
                    "risk_level":
                        analysis.risk_level,
                    "risk_score":
                        analysis.risk_score,
                },
            )
        )

        repair_issues = (
            self.validator.detect_repair_estimate_issue(
                claim
            )
        )
        evidence["repair_issues"] = repair_issues
        evidence["previous_claim_count"] = (
            claim.previous_claim_count
        )
        steps.append(
            InvestigationStep(
                name="check_repair_and_history",
                result={
                    "repair_issues":
                        repair_issues,
                    "previous_claim_count":
                        claim.previous_claim_count,
                },
            )
        )

        conflicts = (
            self.validator.detect_conflicts(claim)
        )
        evidence["conflicts"] = conflicts
        insufficient = bool(
            missing_items
            or policy_issues
            or repair_issues
            or conflicts
            or not references
        )
        steps.append(
            InvestigationStep(
                name="prepare_investigation_summary",
                result={
                    "insufficient_information":
                        insufficient,
                    "conflicts": conflicts,
                },
            )
        )

        if insufficient:
            next_action = "REQUEST_DOCUMENTS"
        elif analysis.risk_level == "HIGH":
            next_action = "MANUAL_INVESTIGATION"
        else:
            next_action = "CONTINUE_INVESTIGATION"

        if len(steps) < self.MAX_STEPS:
            steps.append(
                InvestigationStep(
                    name="stop_for_human_approval",
                    result={
                        "status":
                            "AWAITING_HUMAN_APPROVAL",
                        "next_action":
                            next_action,
                    },
                )
            )

        return InvestigationSummary(
            claim_id=claim_id,
            status="AWAITING_HUMAN_APPROVAL",
            next_action=next_action,
            insufficient_information=(
                insufficient
            ),
            steps=steps,
            evidence=evidence,
        )

    def approve_next_action(
        self,
        summary: InvestigationSummary,
        confirmed: bool,
        decision: str = "approve",
    ) -> dict:
        if not confirmed:
            return {
                "success": False,
                "requires_confirmation": True,
                "error": (
                    "Human confirmation is required "
                    "before applying the next action"
                ),
            }

        decision_statuses = {
            "approve": "Approved",
            "reject": "Rejected",
            "request_investigation": (
                "Further Investigation"
            ),
        }
        if decision not in decision_statuses:
            return {
                "success": False,
                "error": "Invalid approval decision",
            }

        if summary.status != (
            "AWAITING_HUMAN_APPROVAL"
        ):
            return {
                "success": False,
                "error": (
                    "Investigation summary is not "
                    "awaiting approval"
                ),
            }

        claim = self.claim_by_id.get(summary.claim_id)
        if claim is None:
            return {
                "success": False,
                "error": (
                    f"Claim not found: "
                    f"{summary.claim_id}"
                ),
            }

        investigation_status = (
            decision_statuses[decision]
        )
        claim.investigation_status = (
            investigation_status
        )
        result = {
            "success": True,
            "claim_id": summary.claim_id,
            "decision": decision,
            "investigation_status":
                investigation_status,
            "status": investigation_status,
        }
        if decision == "approve":
            result["approved_action"] = (
                summary.next_action
            )
        return result

    def _tool_failure(
        self,
        claim_id,
        tool_name,
        exc,
        steps,
    ) -> InvestigationSummary:
        steps.append(
            InvestigationStep(
                name=tool_name,
                result={
                    "error": (
                        f"Tool failed: "
                        f"{type(exc).__name__}"
                    )
                },
                success=False,
            )
        )
        return InvestigationSummary(
            claim_id=claim_id,
            status="STOPPED_TOOL_FAILURE",
            next_action="MANUAL_INVESTIGATION",
            insufficient_information=True,
            steps=steps,
        )

    def _maximum_steps_summary(
        self,
        claim_id,
        steps,
        evidence,
    ) -> InvestigationSummary:
        return InvestigationSummary(
            claim_id=claim_id,
            status="STOPPED_MAXIMUM_STEPS",
            next_action="MANUAL_INVESTIGATION",
            insufficient_information=True,
            steps=steps,
            evidence=evidence,
        )
