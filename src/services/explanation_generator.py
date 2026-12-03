from src.services.claim_classifier import ClaimClassifier
from src.services.claim_validator import ClaimValidator
from src.services.missing_info_detector import MissingInfoDetector
from src.services.investigation_detector import InvestigationDetector
from src.services.risk_engine import RiskEngine


class ExplanationGenerator:

    def __init__(self):

        self.classifier = ClaimClassifier()
        self.missing_detector = MissingInfoDetector()
        self.investigator = InvestigationDetector()
        self.risk_engine = RiskEngine()
        self.validator = ClaimValidator()

    def generate(self, claim):

        category = self.classifier.classify(claim.incident_description)

        missing_items = self.missing_detector.detect(claim)

        investigation_required, _ = self.investigator.investigate(claim)
        policy_issues = self.validator.validate_policy_type(claim)
        policy_issues.extend(
            self.validator.validate_policy_validity(claim)
        )
        conflicts = self.validator.detect_conflicts(claim)
        repair_issues = self.validator.detect_repair_estimate_issue(claim)

        score, level, risk_reasons = self.risk_engine.calculate_risk(claim)

        explanation = []

        explanation.append(f"Claim classified as {category}.")

        explanation.append(f"Risk Level: {level} (Score {score}).")

        if missing_items:
            explanation.append(f"Missing items found: {', '.join(missing_items)}.")

        if investigation_required:
            explanation.append("Manual investigation recommended.")

        for issue in policy_issues:
            explanation.append(issue)

        for conflict in conflicts:
            explanation.append(conflict)

        for issue in repair_issues:
            explanation.append(issue)

        for reason in risk_reasons:

            if (
                reason != "Missing information detected"
                and reason != "Manual investigation required"
            ):
                explanation.append(reason)

        return explanation
