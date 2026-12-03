import unittest

from src.services.chatbot import (
    AuthorisedClaimTools,
    ClaimChatbot,
)
from src.services.policy_rag import PolicyKnowledgeBase
from src.utils.claim_loader import load_claim_models


class ClaimChatbotTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.claims = {
            claim.claim_id: claim
            for claim in load_claim_models()
        }
        cls.knowledge_base = (
            PolicyKnowledgeBase()
        )
        cls.chatbot = ClaimChatbot(
            cls.claims,
            cls.knowledge_base,
        )

    def test_manual_investigation_query(self):
        response = self.chatbot.chat(
            "Show me all claims that require manual investigation."
        )

        self.assertEqual(
            response["tool"],
            "get_manual_investigation_claims",
        )
        self.assertIn(
            "CLM1006",
            response["result"],
        )

    def test_high_risk_reason_query(self):
        response = self.chatbot.chat(
            "Why was CLM1006 marked high risk?"
        )

        self.assertEqual(
            response["tool"],
            "get_claim_details",
        )
        self.assertIn(
            "HIGH",
            response["answer"],
        )

    def test_missing_documents_query(self):
        response = self.chatbot.chat(
            "Check whether CLM1002 has submitted all mandatory documents."
        )

        self.assertEqual(
            response["tool"],
            "check_missing_documents",
        )
        self.assertTrue(
            response["result"]["success"]
        )

    def test_policy_relevance_query(self):
        response = self.chatbot.chat(
            "Find the policy information relevant to CLM1007."
        )

        self.assertEqual(
            response["tool"],
            "search_policy_documents",
        )
        self.assertTrue(
            response["result"][
                "policy_references"
            ]
        )

    def test_status_update_requires_confirmation(self):
        response = self.chatbot.chat(
            "Update the investigation status of CLM1004 to Under Review."
        )

        self.assertEqual(
            response["tool"],
            "update_claim_status",
        )
        self.assertTrue(
            response["result"].get(
                "requires_confirmation"
            )
        )

    def test_confirmed_status_update_changes_status(self):
        response = self.chatbot.chat(
            "Update the investigation status of CLM1004 to Under Review.",
            confirmed=True,
        )

        self.assertTrue(
            response["result"]["success"]
        )
        self.assertEqual(
            self.claims["CLM1004"].investigation_status,
            "Under Review",
        )

    def test_investigation_note_is_saved(self):
        response = self.chatbot.chat(
            "Add investigation note: request survey report for CLM1006"
        )

        self.assertTrue(
            response["result"]["success"]
        )

    def test_unknown_claim_is_not_processed(self):
        response = self.chatbot.chat(
            "Get details for CLM9999"
        )

        self.assertIn(
            "Claim not found",
            response["answer"],
        )

    def test_authorised_tools_reject_unauthorised_status(self):
        tools = AuthorisedClaimTools(
            self.claims,
            self.knowledge_base,
        )
        result = tools.update_claim_status(
            "CLM1004",
            "Arbitrary Status",
            confirmed=True,
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Invalid investigation status",
        )


if __name__ == "__main__":
    unittest.main()
