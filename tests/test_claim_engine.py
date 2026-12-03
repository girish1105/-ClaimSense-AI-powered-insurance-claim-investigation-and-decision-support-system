import unittest

from src.services.claim_classifier import ClaimClassifier
from src.services.claim_validator import ClaimValidator
from src.services.ai_output_validator import (
    AIOutputValidator,
    InvalidAIResponse,
)
from src.services.investigation_detector import InvestigationDetector
from src.services.missing_info_detector import MissingInfoDetector
from src.services.result_builder import ResultBuilder
from src.services.risk_engine import RiskEngine
from src.utils.claim_loader import load_claim_models


class ClaimEngineBaselineTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.claims = {
            claim.claim_id: claim
            for claim in load_claim_models()
        }
        cls.classifier = ClaimClassifier()
        cls.missing_detector = MissingInfoDetector()
        cls.investigator = InvestigationDetector()
        cls.risk_engine = RiskEngine()
        cls.result_builder = ResultBuilder()
        cls.validator = ClaimValidator()
        cls.ai_validator = AIOutputValidator()

    def test_all_expected_claims_are_loaded(self):
        self.assertEqual(
            set(self.claims),
            {f"CLM100{i}" for i in range(1, 8)},
        )

    def test_baseline_claim_classification(self):
        expected = {
            "CLM1001": "OWN_DAMAGE",
            "CLM1002": "THIRD_PARTY_DAMAGE",
            "CLM1003": "THIRD_PARTY_DAMAGE",
            "CLM1004": "OWN_DAMAGE",
            "CLM1005": "ACCIDENTAL_DAMAGE",
            "CLM1006": "WATER_DAMAGE",
            "CLM1007": "THIRD_PARTY_DAMAGE",
        }

        for claim_id, claim_category in expected.items():
            with self.subTest(claim_id=claim_id):
                claim = self.claims[claim_id]
                self.assertEqual(
                    self.classifier.classify(claim.incident_description),
                    claim_category,
                )

    def test_baseline_missing_information(self):
        expected = {
            "CLM1001": [],
            "CLM1002": [],
            "CLM1003": [],
            "CLM1004": ["Repair Estimate"],
            "CLM1005": [],
            "CLM1006": [],
            "CLM1007": [
                "Incident Date",
                "Vehicle Age",
                "Document: Driving License",
            ],
        }

        for claim_id, missing_items in expected.items():
            with self.subTest(claim_id=claim_id):
                claim = self.claims[claim_id]
                self.assertEqual(
                    self.missing_detector.detect(claim),
                    missing_items,
                )

    def test_baseline_risk_levels_and_scores(self):
        expected = {
            "CLM1001": (0, "LOW"),
            "CLM1002": (0, "LOW"),
            "CLM1003": (15, "LOW"),
            "CLM1004": (30, "MEDIUM"),
            "CLM1005": (0, "LOW"),
            "CLM1006": (85, "HIGH"),
            "CLM1007": (55, "MEDIUM"),
        }

        for claim_id, (score, level) in expected.items():
            with self.subTest(claim_id=claim_id):
                claim = self.claims[claim_id]
                actual_score, actual_level, _ = (
                    self.risk_engine.calculate_risk(claim)
                )
                self.assertEqual(actual_score, score)
                self.assertEqual(actual_level, level)

    def test_baseline_investigation_decisions(self):
        expected = {
            "CLM1001": False,
            "CLM1002": False,
            "CLM1003": False,
            "CLM1004": True,
            "CLM1005": False,
            "CLM1006": True,
            "CLM1007": True,
        }

        for claim_id, required in expected.items():
            with self.subTest(claim_id=claim_id):
                claim = self.claims[claim_id]
                investigation_required, _ = (
                    self.investigator.investigate(claim)
                )
                self.assertEqual(investigation_required, required)

    def test_baseline_result_builder(self):
        for claim_id, claim in self.claims.items():
            with self.subTest(claim_id=claim_id):
                result = self.result_builder.build(claim)
                self.assertEqual(result.claim_id, claim_id)
                self.assertIsInstance(result.explanation, list)
                self.assertGreater(len(result.explanation), 0)

    def test_invalid_policy_type_is_detected(self):
        claim = self.claims["CLM1001"].model_copy(
            update={"policy_type": "Travel"}
        )

        issues = self.validator.validate_policy_type(claim)

        self.assertEqual(
            issues,
            ["Invalid Policy Type: Travel"],
        )

    def test_expired_policy_is_detected(self):
        claim = self.claims["CLM1001"].model_copy(
            update={"policy_valid_until": "2026-01-01"}
        )

        issues = self.validator.validate_policy_validity(claim)

        self.assertEqual(
            issues,
            ["Policy Was Not Valid On Incident Date"],
        )

    def test_unclear_incident_description_is_a_conflict(self):
        claim = self.claims["CLM1007"].model_copy(
            update={
                "incident_description": (
                    "Collision reported, but details are unclear "
                    "and contradict the submitted statement."
                )
            }
        )

        conflicts = self.validator.detect_conflicts(claim)

        self.assertIn(
            "Incident Description Is Unclear",
            conflicts,
        )

    def test_repair_estimate_much_lower_than_claim_is_flagged(self):
        claim = self.claims["CLM1001"].model_copy(
            update={
                "claim_amount": 300000,
                "repair_estimate": 120000,
            }
        )

        issues = self.validator.detect_repair_estimate_issue(claim)

        self.assertEqual(
            issues,
            ["Repair Estimate Is Much Lower Than Claim Amount"],
        )

    def test_repair_estimate_above_claim_is_flagged(self):
        claim = self.claims["CLM1001"].model_copy(
            update={
                "claim_amount": 100000,
                "repair_estimate": 120000,
            }
        )

        issues = self.validator.detect_repair_estimate_issue(claim)

        self.assertEqual(
            issues,
            ["Repair Estimate Exceeds Claim Amount"],
        )

    def test_another_car_description_is_third_party_damage(self):
        category = self.classifier.classify(
            "Vehicle had side damage after collision with another car."
        )

        self.assertEqual(category, "THIRD_PARTY_DAMAGE")

    def valid_ai_response(self, **overrides):
        response = {
            "claim_id": "CLM1006",
            "claim_category": "WATER_DAMAGE",
            "risk_level": "HIGH",
            "confidence": 0.86,
            "missing_information": [
                "Policy water damage coverage",
                "Surveyor report",
            ],
            "policy_check_required": True,
            "recommended_action": "REQUEST_DOCUMENTS",
            "explanation": (
                "The incident may involve engine damage after flooding."
            ),
        }
        response.update(overrides)
        return response

    def test_valid_structured_ai_json_is_accepted(self):
        import json

        result = self.ai_validator.parse_and_validate(
            json.dumps(self.valid_ai_response()),
            {"CLM1006"},
        )

        self.assertEqual(result.claim_id, "CLM1006")
        self.assertEqual(result.risk_level, "HIGH")
        self.assertEqual(result.confidence, 0.86)

    def test_markdown_fenced_json_is_accepted(self):
        import json

        response = json.dumps(self.valid_ai_response())

        result = self.ai_validator.parse_and_validate(
            f"```json\n{response}\n```",
            {"CLM1006"},
        )

        self.assertEqual(
            result.recommended_action,
            "REQUEST_DOCUMENTS",
        )

    def test_invalid_json_is_flagged(self):
        with self.assertRaises(InvalidAIResponse):
            self.ai_validator.parse_and_validate(
                "{not valid json}",
                {"CLM1006"},
            )

    def test_missing_mandatory_field_is_flagged(self):
        import json

        response = self.valid_ai_response()
        del response["confidence"]

        with self.assertRaisesRegex(
            InvalidAIResponse,
            "confidence",
        ):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

    def test_unknown_claim_id_is_flagged(self):
        import json

        response = self.valid_ai_response(claim_id="UNKNOWN")

        with self.assertRaisesRegex(
            InvalidAIResponse,
            "Unknown claim ID",
        ):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

    def test_invalid_risk_level_is_flagged(self):
        import json

        response = self.valid_ai_response(risk_level="CRITICAL")

        with self.assertRaises(InvalidAIResponse):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

    def test_invalid_recommended_action_is_flagged(self):
        import json

        response = self.valid_ai_response(
            recommended_action="APPROVE_CLAIM"
        )

        with self.assertRaises(InvalidAIResponse):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

    def test_confidence_below_zero_is_flagged(self):
        import json

        response = self.valid_ai_response(confidence=-0.1)

        with self.assertRaises(InvalidAIResponse):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

    def test_confidence_above_one_is_flagged(self):
        import json

        response = self.valid_ai_response(confidence=1.1)

        with self.assertRaises(InvalidAIResponse):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

    def test_non_numeric_confidence_is_flagged(self):
        import json

        response = self.valid_ai_response(confidence="high")

        with self.assertRaises(InvalidAIResponse):
            self.ai_validator.parse_and_validate(
                json.dumps(response),
                {"CLM1006"},
            )

if __name__ == "__main__":
    unittest.main()
