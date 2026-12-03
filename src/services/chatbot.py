import re

from src.services.investigation_detector import InvestigationDetector
from src.services.missing_info_detector import MissingInfoDetector
from src.services.result_builder import ResultBuilder


class AuthorisedClaimTools:

    ALLOWED_STATUSES = {
        "Pending",
        "Under Review",
        "Further Investigation",
        "Awaiting Documents",
        "Approved",
        "Rejected",
        "Closed",
    }

    def __init__(
        self,
        claim_by_id,
        knowledge_base,
        notes=None,
    ):
        self.claim_by_id = claim_by_id
        self.knowledge_base = knowledge_base
        self.notes = notes if notes is not None else {}
        self.missing_detector = MissingInfoDetector()
        self.investigator = InvestigationDetector()
        self.result_builder = ResultBuilder()

    def get_claim_details(self, claim_id: str) -> dict:
        claim = self.claim_by_id.get(claim_id)
        if claim is None:
            return {
                "success": False,
                "error": f"Claim not found: {claim_id}",
            }
        return {
            "success": True,
            "claim": claim.model_dump(),
        }

    def get_policy_details(self, policy_type: str) -> dict:
        context, references = (
            self.knowledge_base.retrieve_context(
                f"{policy_type} policy coverage",
                top_k=3,
            )
        )
        return {
            "success": True,
            "policy_type": policy_type,
            "context": context,
            "policy_references": references,
        }

    def check_missing_documents(self, claim_id: str) -> dict:
        claim = self.claim_by_id.get(claim_id)
        if claim is None:
            return {
                "success": False,
                "error": f"Claim not found: {claim_id}",
            }

        missing = self.missing_detector.detect(claim)
        return {
            "success": True,
            "claim_id": claim_id,
            "missing_information": missing,
            "documents_submitted": (
                claim.documents_submitted
            ),
            "all_mandatory_documents_present": (
                "Document: RC" not in missing
                and "Document: Driving License" not in missing
            ),
        }

    def search_policy_documents(self, query: str) -> dict:
        context, references = (
            self.knowledge_base.retrieve_context(
                query,
                top_k=3,
            )
        )
        return {
            "success": True,
            "context": context,
            "policy_references": references,
        }

    def update_claim_status(
        self,
        claim_id: str,
        investigation_status: str,
        confirmed: bool = False,
    ) -> dict:
        claim = self.claim_by_id.get(claim_id)
        if claim is None:
            return {
                "success": False,
                "error": f"Claim not found: {claim_id}",
            }

        if investigation_status not in self.ALLOWED_STATUSES:
            return {
                "success": False,
                "error": "Invalid investigation status",
            }

        if not confirmed:
            return {
                "success": False,
                "requires_confirmation": True,
                "error": (
                    "Human confirmation is required "
                    "before changing investigation status"
                ),
            }

        claim.investigation_status = (
            investigation_status
        )
        return {
            "success": True,
            "claim_id": claim_id,
            "investigation_status": (
                claim.investigation_status
            ),
        }

    def create_investigation_note(
        self,
        claim_id: str,
        note: str,
    ) -> dict:
        claim = self.claim_by_id.get(claim_id)
        if claim is None:
            return {
                "success": False,
                "error": f"Claim not found: {claim_id}",
            }
        if not note.strip():
            return {
                "success": False,
                "error": "Investigation note cannot be empty",
            }

        self.notes.setdefault(claim_id, []).append(
            note.strip()
        )
        return {
            "success": True,
            "claim_id": claim_id,
            "note_count": len(
                self.notes[claim_id]
            ),
        }


class ClaimChatbot:

    CLAIM_PATTERN = re.compile(
        r"\b(CLM\d{4})\b",
        re.IGNORECASE,
    )

    def __init__(
        self,
        claim_by_id,
        knowledge_base,
    ):
        self.tools = AuthorisedClaimTools(
            claim_by_id,
            knowledge_base,
        )
        self.claim_by_id = claim_by_id
        self.result_builder = ResultBuilder()

    def chat(
        self,
        message: str,
        confirmed: bool = False,
    ) -> dict:
        text = message.strip()
        lower = text.lower()
        claim_match = (
            self.CLAIM_PATTERN.search(text)
        )
        claim_id = (
            claim_match.group(1).upper()
            if claim_match
            else None
        )

        if "manual investigation" in lower:
            manual_claims = []
            for claim_id_value, claim in (
                self.claim_by_id.items()
            ):
                result = (
                    self.result_builder.build(claim)
                )
                if result.investigation_required:
                    manual_claims.append(
                        claim_id_value
                    )
            return {
                "tool": "get_manual_investigation_claims",
                "answer": (
                    "Claims requiring manual investigation: "
                    + (
                        ", ".join(manual_claims)
                        if manual_claims
                        else "none"
                    )
                ),
                "result": manual_claims,
            }

        if claim_id and (
            "missing" in lower
            or "mandatory" in lower
            or "document" in lower
        ):
            result = (
                self.tools.check_missing_documents(
                    claim_id
                )
            )
            if not result["success"]:
                return {
                    "tool": "check_missing_documents",
                    "answer": result["error"],
                    "result": result,
                }
            missing = result[
                "missing_information"
            ]
            return {
                "tool": "check_missing_documents",
                "answer": (
                    "Mandatory documents are complete."
                    if not missing
                    else "Missing information: "
                    + ", ".join(missing)
                ),
                "result": result,
            }

        if claim_id and (
            "why" in lower
            or "high risk" in lower
        ):
            result = (
                self.tools.get_claim_details(
                    claim_id
                )
            )
            if not result["success"]:
                return {
                    "tool": "get_claim_details",
                    "answer": result["error"],
                    "result": result,
                }
            claim = (
                self.claim_by_id[claim_id]
            )
            analysis = (
                self.result_builder.build(claim)
            )
            return {
                "tool": "get_claim_details",
                "answer": (
                    f"{claim_id} is classified as "
                    f"{analysis.claim_category} with "
                    f"{analysis.risk_level} risk "
                    f"(score {analysis.risk_score}). "
                    + " ".join(
                        analysis.explanation
                    )
                ),
                "result": analysis.model_dump(),
            }

        if claim_id and (
            "policy" in lower
            or "coverage" in lower
            or "relevant" in lower
        ):
            claim = self.claim_by_id.get(claim_id)
            if claim is None:
                return {
                    "tool": "get_claim_details",
                    "answer": (
                        f"Claim not found: {claim_id}"
                    ),
                    "result": {
                        "success": False
                    },
                }
            result = (
                self.tools.search_policy_documents(
                    f"{claim.policy_type} "
                    f"{claim.incident_description}"
                )
            )
            return {
                "tool": "search_policy_documents",
                "answer": (
                    "Relevant policy references: "
                    + (
                        ", ".join(
                            result[
                                "policy_references"
                            ]
                        )
                        if result[
                            "policy_references"
                        ]
                        else "no sufficient "
                        "policy information found"
                    )
                ),
                "result": result,
            }

        if claim_id and (
            "update" in lower
            or "status" in lower
        ):
            status_match = re.search(
                r"(under review|further investigation|"
                r"awaiting documents|approved|rejected|"
                r"closed|pending)",
                lower,
            )
            if status_match is None:
                return {
                    "tool": "update_claim_status",
                    "answer": (
                        "Please specify a permitted "
                        "investigation status."
                    ),
                    "result": {
                        "success": False
                    },
                }
            status_lookup = {
                "under review": "Under Review",
                "further investigation": (
                    "Further Investigation"
                ),
                "awaiting documents": (
                    "Awaiting Documents"
                ),
                "approved": "Approved",
                "rejected": "Rejected",
                "closed": "Closed",
                "pending": "Pending",
            }
            status = status_lookup[
                status_match.group(1)
            ]
            result = (
                self.tools.update_claim_status(
                    claim_id,
                    status,
                    confirmed=confirmed,
                )
            )
            if (
                not result["success"]
                and result.get(
                    "requires_confirmation"
                )
            ):
                return {
                    "tool": "update_claim_status",
                    "answer": (
                        f"Confirm the requested change "
                        f"to {status} for {claim_id}."
                    ),
                    "result": result,
                }
            return {
                "tool": "update_claim_status",
                "answer": (
                    f"{claim_id} status updated "
                    f"to {status}."
                    if result["success"]
                    else result["error"]
                ),
                "result": result,
            }

        if claim_id and (
            "note" in lower
        ):
            note = re.sub(
                r"(?i)(add|create|investigation)\s+",
                "",
                text,
            ).strip()
            note_match = re.search(
                r"(?:note[:\\s]+)(.+)",
                text,
                re.IGNORECASE,
            )
            note_text = (
                note_match.group(1)
                if note_match
                else note
            )
            result = (
                self.tools.create_investigation_note(
                    claim_id,
                    note_text,
                )
            )
            return {
                "tool": "create_investigation_note",
                "answer": (
                    f"Investigation note added "
                    f"to {claim_id}."
                    if result["success"]
                    else result["error"]
                ),
                "result": result,
            }

        if claim_id:
            claim_details = (
                self.tools.get_claim_details(
                    claim_id
                )
            )
            if not claim_details["success"]:
                return {
                    "tool": "get_claim_details",
                    "answer": claim_details["error"],
                    "result": claim_details,
                }
            return {
                "tool": "get_claim_details",
                "answer": (
                    "I can show details, missing "
                    "documents, policy references, "
                    "risk reasons or request a "
                    "status update."
                ),
                "result": claim_details,
            }

        return {
            "tool": "none",
            "answer": (
                "Please ask about claims requiring "
                "manual investigation, include a claim "
                "ID, or describe the policy question."
            ),
            "result": {},
        }
