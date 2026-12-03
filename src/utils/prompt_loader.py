from pathlib import Path


class PromptLoader:

    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    PROMPTS_FOLDER = PROJECT_ROOT / "prompts"

    @classmethod
    def load_prompt(cls, filename):

        file_path = cls.PROMPTS_FOLDER / filename

        with open(file_path, "r", encoding="utf-8") as file:

            return file.read()
