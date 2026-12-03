import unittest

from fastapi.testclient import TestClient

from src.api.app import create_app
from src.utils.claim_loader import load_claim_models


class MockOllamaService:

    def generate_structured(
        self,
        prompt,
        valid_claim_ids,
    ):
        return {
            "claim_id": "CLM1006",
            "claim_category": "WATER_DAMAGE",
            "risk_level": "HIGH",
            "confidence": 0.86,
            "missing_information": [
                "Surveyor report",
            ],
            "policy_check_required": True,
            "recommended_action": "REQUEST_DOCUMENTS",
            "explanation": (
                "Flood-related engine damage requires "
                "policy and survey review."
            ),
            "policy_references": [
                "water_damage_exclusions.txt",
            ],
        }


class ClaimSenseAPITests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = create_app(
            ollama_service=MockOllamaService()
        )
        cls.client = TestClient(cls.app)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok"},
        )

    def test_dashboard_returns_expected_shape(self):
        response = self.client.get("/api/dashboard")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(data["total_claims"], 7)
        self.assertIn("high_risk_claims", data)

    def test_list_claims(self):
        response = self.client.get("/api/claims")
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(len(response.json()), 7)

    def test_unknown_claim_returns_404(self):
        response = self.client.get(
            "/api/claims/UNKNOWN"
        )
        self.assertEqual(response.status_code, 404)

    def test_deterministic_analysis_includes_policy_context(self):
        response = self.client.get(
            "/api/claims/CLM1006/analysis"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(
            data["deterministic"]["claim_id"],
            "CLM1006",
        )
        self.assertTrue(
            data["policy_references"],
        )

    def test_ai_analysis_endpoint_returns_structured_result(self):
        response = self.client.post(
            "/api/claims/CLM1006/analysis/ai"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(
            data["claim_id"],
            "CLM1006",
        )
        self.assertEqual(
            data["recommended_action"],
            "REQUEST_DOCUMENTS",
        )

    def test_policy_search(self):
        response = self.client.post(
            "/api/policy/search",
            json={
                "query": "third party own vehicle reimbursement",
                "top_k": 3,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(
            data["policy_references"],
        )

    def test_status_update_requires_confirmation(self):
        response = self.client.post(
            "/api/claims/CLM1004/status",
            json={
                "investigation_status": "Under Review",
                "confirmed": False,
            },
        )
        self.assertEqual(response.status_code, 409)

    def test_confirmed_status_update_succeeds(self):
        response = self.client.post(
            "/api/claims/CLM1004/status",
            json={
                "investigation_status": "Under Review",
                "confirmed": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(
            data["investigation_status"],
            "Under Review",
        )

    def test_chatbot_status_update_requires_confirmation(self):
        response = self.client.post(
            "/api/chat",
            json={
                "message": (
                    "Update CLM1004 status "
                    "to Under Review"
                ),
                "confirmed": False,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(
            data["result"].get(
                "requires_confirmation"
            )
        )

    def test_agent_investigation_stops_for_approval(self):
        response = self.client.post(
            "/api/claims/CLM1006/investigate"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(
            data["status"],
            "AWAITING_HUMAN_APPROVAL",
        )
        self.assertTrue(
            data["requires_human_approval"]
        )

    def test_agent_approval_requires_confirmation(self):
        response = self.client.post(
            "/api/claims/CLM1006/"
            "investigate/approve",
            json={
                "confirmed": False,
                "decision": "reject",
            },
        )
        self.assertEqual(response.status_code, 409)

    def test_agent_rejection_updates_claim_after_confirmation(self):
        response = self.client.post(
            "/api/claims/CLM1006/"
            "investigate/approve",
            json={
                "confirmed": True,
                "decision": "reject",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["investigation_status"],
            "Rejected",
        )
        claim = self.client.get(
            "/api/claims/CLM1006"
        ).json()
        self.assertEqual(
            claim["investigation_status"],
            "Rejected",
        )

    def test_agent_can_request_further_investigation(self):
        response = self.client.post(
            "/api/claims/CLM1006/"
            "investigate/approve",
            json={
                "confirmed": True,
                "decision": "request_investigation",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["investigation_status"],
            "Further Investigation",
        )

    def test_agent_approval_rejects_unknown_decision(self):
        response = self.client.post(
            "/api/claims/CLM1006/"
            "investigate/approve",
            json={
                "confirmed": True,
                "decision": "skip",
            },
        )

        self.assertEqual(response.status_code, 422)

    def test_claim_submission_endpoint(self):
        payload = {
            "customer_name": "Test Customer",
            "policy_type": "Comprehensive",
            "policy_number": "POL9998",
            "policy_valid_until": "2027-12-31",
            "incident_date": "2026-12-01",
            "claim_submission_date": "2026-12-01",
            "vehicle_type": "Car",
            "vehicle_age": 2,
            "claim_amount": 100000,
            "repair_estimate": 90000,
            "previous_claim_count": 0,
            "documents_submitted": [
                "RC",
                "Driving License",
                "Repair Estimate",
            ],
            "incident_description": (
                "Minor bumper damage after a collision."
            ),
        }
        first_response = self.client.post(
            "/api/claims",
            json=payload,
        )
        second_response = self.client.post(
            "/api/claims",
            json=payload,
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(
            first_response.json()["claim_id"],
            "CLM1008",
        )
        self.assertEqual(
            second_response.json()["claim_id"],
            "CLM1009",
        )
        self.assertEqual(
            first_response.json()["investigation_status"],
            "Pending",
        )

    def test_claim_submission_skips_existing_next_id(self):
        claims = load_claim_models()
        claims.append(
            claims[0].model_copy(
                update={"claim_id": "CLM1008"}
            )
        )
        client = TestClient(
            create_app(
                ollama_service=MockOllamaService(),
                claims=claims,
            )
        )
        payload = {
            "customer_name": "Test Customer",
            "policy_type": "Comprehensive",
            "policy_number": "POL9998",
            "policy_valid_until": "2027-12-31",
            "incident_date": "2026-12-01",
            "claim_submission_date": "2026-12-01",
            "vehicle_type": "Car",
            "vehicle_age": 2,
            "claim_amount": 100000,
            "repair_estimate": 90000,
            "previous_claim_count": 0,
            "documents_submitted": [
                "RC",
                "Driving License",
                "Repair Estimate",
            ],
            "incident_description": (
                "Minor bumper damage after a collision."
            ),
        }

        response = client.post(
            "/api/claims",
            json=payload,
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json()["claim_id"],
            "CLM1009",
        )

    def test_ui_is_served(self):
        response = self.client.get("/ui/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "ClaimSense",
            response.text,
        )
        self.assertNotIn(
            'name="claim_id"',
            response.text,
        )


if __name__ == "__main__":
    unittest.main()
