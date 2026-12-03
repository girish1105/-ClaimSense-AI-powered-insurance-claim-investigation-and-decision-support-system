from src.services.claim_classifier import ClaimClassifier
from src.services.claim_validator import ClaimValidator
from src.services.missing_info_detector import MissingInfoDetector


class InvestigationDetector:

    def __init__(self):

        self.classifier = ClaimClassifier()
        self.missing_detector = MissingInfoDetector()
        self.validator = ClaimValidator()

    def investigate(self, claim):
        reasons = []

        category = self.classifier.classify(claim.incident_description)

        missing_items = self.missing_detector.detect(claim)
        policy_issues = self.validator.validate_policy_type(claim)
        policy_issues.extend(
            self.validator.validate_policy_validity(claim)
        )
        conflicts = self.validator.detect_conflicts(claim)
        repair_issues = self.validator.detect_repair_estimate_issue(claim)

        if missing_items:
            reasons.append("Missing Information Present")

        if policy_issues:
            reasons.append("Policy Information Requires Review")

        if conflicts:
            reasons.append("Conflicting Or Unclear Incident Information")

        if repair_issues:
            reasons.append("Repair Estimate Requires Review")

        if claim.previous_claim_count >= 3:
            reasons.append("Multiple Previous Claims")

        if category == "WATER_DAMAGE":
            reasons.append("Water Damage Claim")

        if claim.claim_amount >= 250000 and (
            missing_items
            or claim.previous_claim_count >= 3
            or category == "WATER_DAMAGE"
        ):
            reasons.append("High Claim Amount With Additional Risk Factors")

        investigation_required = len(reasons) > 0

        return investigation_required, reasons
