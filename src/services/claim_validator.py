from datetime import datetime


class ClaimValidator:

    ALLOWED_POLICY_TYPES = {
        "Comprehensive",
        "Third Party",
        "Zero Depreciation",
    }

    def validate_policy_type(self, claim) -> list[str]:
        if claim.policy_type not in self.ALLOWED_POLICY_TYPES:
            return [f"Invalid Policy Type: {claim.policy_type}"]
        return []

    def validate_policy_validity(self, claim) -> list[str]:
        if not claim.policy_valid_until:
            return ["Policy Validity Missing"]
        if not claim.incident_date:
            return []

        try:
            incident_date = datetime.strptime(
                claim.incident_date,
                "%Y-%m-%d",
            ).date()
            valid_until = datetime.strptime(
                claim.policy_valid_until,
                "%Y-%m-%d",
            ).date()
        except ValueError:
            return ["Invalid Date Format"]

        if incident_date > valid_until:
            return ["Policy Was Not Valid On Incident Date"]
        return []

    def detect_conflicts(self, claim) -> list[str]:
        description = claim.incident_description.lower()
        conflicts = []

        unclear_markers = (
            "unclear",
            "unknown",
            "conflicting",
            "contradict",
            "not sure",
        )
        if any(marker in description for marker in unclear_markers):
            conflicts.append("Incident Description Is Unclear")

        if not claim.incident_date:
            conflicts.append("Incident Date Missing")

        return conflicts

    def detect_repair_estimate_issue(self, claim) -> list[str]:
        if claim.repair_estimate is None:
            return ["Repair Estimate Missing"]

        if claim.repair_estimate > claim.claim_amount:
            return ["Repair Estimate Exceeds Claim Amount"]

        if claim.claim_amount > 0:
            estimate_ratio = claim.repair_estimate / claim.claim_amount
            if estimate_ratio < 0.50:
                return ["Repair Estimate Is Much Lower Than Claim Amount"]

        return []

