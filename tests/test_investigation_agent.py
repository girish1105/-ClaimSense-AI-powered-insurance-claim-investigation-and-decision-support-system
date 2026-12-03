import unittest

from src.services.investigation_agent import (
    InvestigationAgent,
)
from src.services.policy_rag import PolicyKnowledgeBase
from src.utils.claim_loader import load_claim_models


class InvestigationAgentTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.claims = {
            claim.claim_id: claim
            for claim in load_claim_models()
        }
        cls.knowledge_base = (
            PolicyKnowledgeBase()
        )
        cls.agent = InvestigationAgent(
            cls.claims,
            cls.knowledge_base,
        )

    def test_unknown_claim_stops(self):
        summary = self.agent.investigate(
            "CLM9999"
        )

        self.assertEqual(
            summary.status,
            "STOPPED",
        )
        self.assertTrue(
            summary.insufficient_information
        )
        self.assertFalse(
            summary.steps[0].success
        )

    def test_water_damage_claim_requires_human_approval(self):
        summary = self.agent.investigate(
            "CLM1006"
        )

        self.assertEqual(
            summary.status,
            "AWAITING_HUMAN_APPROVAL",
        )
        self.assertTrue(
            summary.requires_human_approval
        )
        self.assertLessEqual(
            len(summary.steps),
            InvestigationAgent.MAX_STEPS,
        )
        self.assertEqual(
            summary.next_action,
            "REQUEST_DOCUMENTS",
        )

    def test_complete_low_risk_claim_can_continue(self):
        summary = self.agent.investigate(
            "CLM1001"
        )

        self.assertFalse(
            summary.insufficient_information
        )
        self.assertEqual(
            summary.next_action,
            "CONTINUE_INVESTIGATION",
        )

    def test_unconfirmed_approval_is_rejected(self):
        summary = self.agent.investigate(
            "CLM1006"
        )
        result = self.agent.approve_next_action(
            summary,
            confirmed=False,
        )

        self.assertFalse(result["success"])
        self.assertTrue(
            result["requires_confirmation"]
        )

    def test_confirmed_approval_preserves_recommended_action(self):
        summary = self.agent.investigate(
            "CLM1006"
        )
        result = self.agent.approve_next_action(
            summary,
            confirmed=True,
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["approved_action"],
            summary.next_action,
        )

    def test_confirmed_decisions_update_claim_status(self):
        summary = self.agent.investigate("CLM1006")
        expected_statuses = {
            "approve": "Approved",
            "reject": "Rejected",
            "request_investigation": (
                "Further Investigation"
            ),
        }

        for decision, expected_status in (
            expected_statuses.items()
        ):
            self.claims[
                "CLM1006"
            ].investigation_status = "Pending"
            result = self.agent.approve_next_action(
                summary,
                confirmed=True,
                decision=decision,
            )

            self.assertTrue(result["success"])
            self.assertEqual(
                result["investigation_status"],
                expected_status,
            )
            self.assertEqual(
                self.claims[
                    "CLM1006"
                ].investigation_status,
                expected_status,
            )

    def test_unconfirmed_decision_does_not_change_claim_status(self):
        self.claims[
            "CLM1006"
        ].investigation_status = "Pending"
        summary = self.agent.investigate("CLM1006")
        result = self.agent.approve_next_action(
            summary,
            confirmed=False,
            decision="reject",
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            self.claims[
                "CLM1006"
            ].investigation_status,
            "Pending",
        )

    def test_agent_stops_at_maximum_steps(self):
        agent = InvestigationAgent(
            self.claims,
            self.knowledge_base,
        )
        agent.MAX_STEPS = 1

        summary = agent.investigate(
            "CLM1006"
        )

        self.assertEqual(
            summary.status,
            "STOPPED_MAXIMUM_STEPS",
        )
        self.assertLessEqual(
            len(summary.steps),
            1,
        )


if __name__ == "__main__":
    unittest.main()
