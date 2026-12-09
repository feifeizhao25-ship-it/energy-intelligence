"""Checkout does not start when Stripe settings are empty. No price is invented."""

from app.services.stripe_checkout_gate import (
    NOT_CONFIGURED,
    PRICE_MISSING,
    URLS_MISSING,
    stripe_checkout_block,
)


def test_missing_secret_blocks_checkout():
    message = stripe_checkout_block(None, "price_123", "https://ok", "https://cancel")
    assert message == NOT_CONFIGURED
    assert "0." not in message


def test_missing_price_or_urls_do_not_invent_a_price():
    assert stripe_checkout_block("sk", None, "https://ok", "https://cancel") == PRICE_MISSING
    assert stripe_checkout_block("sk", "price_123", "", "https://cancel") == URLS_MISSING
    assert stripe_checkout_block("sk", "price_123", "https://ok", "https://cancel") is None


def test_service_uses_the_gate_before_calling_stripe():
    from pathlib import Path

    text = Path(__file__).resolve().parents[1].joinpath("app/services/stripe_service.py").read_text(encoding="utf-8")
    assert "stripe_checkout_block" in text
    create = text.split("def create_checkout_session", 1)[1].split("def get_price", 1)[0]
    assert create.index("stripe_checkout_block") < create.index("Session.create")
