import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.services.ollama_service import OllamaService
from src.utils.claim_loader import load_claim_models
from src.utils.prompt_loader import PromptLoader


def main():

    claims = load_claim_models()

    claim = claims[5]  # CLM1006

    prompt_template = PromptLoader.load_prompt("claim_classification_v1.txt")

    prompt = f"""
{prompt_template}

Incident Description:
{claim.incident_description}
"""

    ollama_service = OllamaService()

    response = ollama_service.generate(prompt)

    print("CLAIM:")
    print(claim.claim_id)

    print("\nAI RESPONSE:")
    print(response)


if __name__ == "__main__":
    main()
