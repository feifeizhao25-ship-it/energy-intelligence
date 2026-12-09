"""No external policy feed is connected. Do not invent a regulatory item."""

POLICY_FEED_NOTE = "No policy feed is connected. No regulatory item is listed."


def policy_feed() -> dict:
    return {"connected": False, "items": [], "note": POLICY_FEED_NOTE}
