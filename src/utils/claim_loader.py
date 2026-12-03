from src.models.claim import Claim
from src.utils.json_loader import load_claims


def load_claim_models():
    claims_data = load_claims()

    claims = []

    for claim_data in claims_data:
        claim = Claim(**claim_data)
        claims.append(claim)

    return claims