"""EnergyIQ policy feed."""
from fastapi import APIRouter

from app.services.policy_feed import policy_feed

router = APIRouter(prefix="/policies", tags=["policies"])


@router.get("")
def list_policies() -> dict:
    return policy_feed()
