"""EnergyIQ interconnection queue."""
from fastapi import APIRouter

from app.services.interconnection_queue import interconnection_queue

router = APIRouter(prefix="/interconnection", tags=["interconnection"])


@router.get("/queue")
def queue() -> dict:
    return interconnection_queue()
