"""Public market-pack fields. Prices and legal clauses are not added here."""

from fastapi import APIRouter

from app.services.market_pack_public import load_market_pack, public_market_pack

router = APIRouter(prefix="/market-pack", tags=["market-pack"])


@router.get("")
def read_market_pack():
    return public_market_pack(load_market_pack())
