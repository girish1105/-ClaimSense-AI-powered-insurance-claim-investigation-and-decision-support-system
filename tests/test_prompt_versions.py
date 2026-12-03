import unittest

from src.utils.prompt_loader import PromptLoader


class PromptVersionTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.v1 = PromptLoader.load_prompt(
            "claim_classification_v1.txt"
        )
        cls.v2 = PromptLoader.load_prompt(
            "claim_classification_v2.txt"
        )

    def test_both_versions_define_the_same_categories(self):
        categories = (
            "OWN_DAMAGE",
            "THIRD_PARTY_DAMAGE",
            "WATER_DAMAGE",
            "ACCIDENTAL_DAMAGE",
            "UNCLEAR_INFORMATION",
        )

        for category in categories:
            with self.subTest(category=category):
                self.assertIn(category, self.v1)
                self.assertIn(category, self.v2)

    def test_both_versions_require_a_single_category(self):
        v1_lower = self.v1.lower()
        v2_lower = self.v2.lower()

        self.assertIn("single", v1_lower)
        self.assertIn("only one", v2_lower)
        self.assertIn("category", v1_lower)
        self.assertIn("category", v2_lower)

    def test_v2_has_additional_context_and_constraints(self):
        v1_lower = self.v1.lower()
        v2_lower = self.v2.lower()

        self.assertIn("context", v2_lower)
        self.assertIn("constraints", v2_lower)
        self.assertNotIn(
            "constraints",
            v1_lower,
        )

    def test_versions_return_no_added_category(self):
        self.assertIn(
            "Do not create new categories",
            self.v2,
        )
        self.assertIn(
            "Choose the single best category",
            self.v1,
        )


if __name__ == "__main__":
    unittest.main()
