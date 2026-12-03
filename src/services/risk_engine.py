from src.services.claim_classifier import ClaimClassifier
from src.services.claim_validator import ClaimValidator
from src.services.investigation_detector import InvestigationDetector
from src.services.missing_info_detector import MissingInfoDetector


class RiskEngine:

    def __init__(self):

        self.classifier = ClaimClassifier()
        self.missing_detector = MissingInfoDetector()
        self.investigator = InvestigationDetector()
        self.validator = ClaimValidator()

    def calculate_risk(self, claim):

        score = 0
        reasons = []

        category = self.classifier.classify(
            claim.incident_description
        )

        missing_items = self.missing_detector.detect(
            claim
        )

        investigation_required, _ = (
            self.investigator.investigate(claim)
        )

        policy_issues = self.validator.validate_policy_type(claim)
        policy_issues.extend(
            self.validator.validate_policy_validity(claim)
        )
        conflicts = self.validator.detect_conflicts(claim)
        repair_issues = self.validator.detect_repair_estimate_issue(claim)

        if missing_items:
            score += 20
            reasons.append(
                "Missing information detected"
            )

        if claim.previous_claim_count >= 3:
            score += 25
            reasons.append(
                "Multiple previous claims"
            )

        if category == "WATER_DAMAGE":
            score += 20
            reasons.append(
                "Water damage incident"
            )

        if claim.claim_amount >= 250000:
            score += 15
            reasons.append(
                "High claim amount"
            )

        if investigation_required:
            score += 10
            reasons.append(
                "Manual investigation required"
            )

        if policy_issues:
            score += 20
            reasons.append(
                "Policy validation issue detected"
            )

        if conflicts:
            score += 25
            reasons.append(
                "Conflicting or unclear incident information"
            )

        if repair_issues and claim.repair_estimate is not None:
            score += 15
            reasons.append(
                "Repair estimate requires review"
            )

        if score >= 60:
            level = "HIGH"
        elif score >= 30:
            level = "MEDIUM"
        else:
            level = "LOW"

        return score, level, reasons