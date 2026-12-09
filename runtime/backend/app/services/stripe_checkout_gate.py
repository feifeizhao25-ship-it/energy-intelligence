"""Stripe checkout stays closed until the operator supplies the secret, price id, and return URLs."""

NOT_CONFIGURED = "Stripe is not configured. No checkout was created."
PRICE_MISSING = "Stripe price is not configured for this plan. No checkout was created."
URLS_MISSING = "Stripe checkout return URLs are not configured. No checkout was created."


def stripe_checkout_block(
    secret: str | None,
    price_id: str | None,
    success_url: str | None,
    cancel_url: str | None,
) -> str | None:
    if not (secret or "").strip():
        return NOT_CONFIGURED
    if not (price_id or "").strip():
        return PRICE_MISSING
    if not (success_url or "").strip() or not (cancel_url or "").strip():
        return URLS_MISSING
    return None
