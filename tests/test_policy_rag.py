import unittest

from src.services.policy_rag import PolicyKnowledgeBase


class PolicyKnowledgeBaseTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.knowledge_base = PolicyKnowledgeBase()

    def test_policy_documents_are_loaded(self):
        sources = {
            chunk.source
            for chunk in self.knowledge_base.chunks
        }

        self.assertGreaterEqual(len(sources), 5)
        self.assertIn(
            "third_party_policy.txt",
            sources,
        )
        self.assertIn(
            "water_damage_exclusions.txt",
            sources,
        )

    def test_third_party_own_vehicle_query_retrieves_policy(self):
        results = self.knowledge_base.search(
            "third party policy reimbursement own vehicle damage",
            top_k=3,
        )

        self.assertTrue(results)
        self.assertTrue(
            any(
                result.chunk.source
                == "third_party_policy.txt"
                for result in results
            )
        )

    def test_water_damage_query_retrieves_water_policy(self):
        results = self.knowledge_base.search(
            "engine damage flooded road water damage survey report",
            top_k=3,
        )

        self.assertTrue(results)
        self.assertTrue(
            any(
                result.chunk.source
                == "water_damage_exclusions.txt"
                for result in results
            )
        )

    def test_retrieve_context_returns_references(self):
        context, references = (
            self.knowledge_base.retrieve_context(
                "repair estimate depreciation deductibles"
            )
        )

        self.assertIn(
            "depreciation",
            context.lower(),
        )
        self.assertTrue(references)

    def test_no_relevant_information_has_explicit_fallback(self):
        context, references = (
            self.knowledge_base.retrieve_context(
                "quantum interstellar banana warehouse",
                top_k=3,
            )
        )

        self.assertIn(
            "No sufficient policy information",
            context,
        )
        self.assertEqual(references, [])


if __name__ == "__main__":
    unittest.main()
