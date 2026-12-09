"""No ISO/RTO feed is connected. Do not invent a queue position."""

QUEUE_NOTE = "No interconnection queue is connected. No position is listed."


def interconnection_queue() -> dict:
    return {"connected": False, "items": [], "note": QUEUE_NOTE}
