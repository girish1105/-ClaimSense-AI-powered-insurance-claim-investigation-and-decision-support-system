import json
from pathlib import Path


def load_claims():
    project_root = Path(__file__).resolve().parents[2]
    claims_path = project_root / "data" / "claims.json"

    with claims_path.open("r", encoding="utf-8") as file:
        claims = json.load(file)

    return claims