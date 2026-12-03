from src.models.analysis_result import AnalysisResult
from src.services.claim_classifier import ClaimClassifier
from src.services.explanation_generator import ExplanationGenerator
from src.services.investigation_detector import InvestigationDetector
from src.services.risk_engine import RiskEngine


class ResultBuilder:

    def __init__(self):

        self.classifier = ClaimClassifier()
        self.risk_engine = RiskEngine()
        self.investigator = InvestigationDetector()
        self.explainer = ExplanationGenerator()

    def build(self, claim):

        category = self.classifier.classify(claim.incident_description)

        risk_score, risk_level, _ = self.risk_engine.calculate_risk(claim)

        investigation_required, _ = self.investigator.investigate(claim)

        explanation = self.explainer.generate(claim)

        return AnalysisResult(
            claim_id=claim.claim_id,
            claim_category=category,
            risk_score=risk_score,
            risk_level=risk_level,
            investigation_required=investigation_required,
            explanation=explanation,
        )
