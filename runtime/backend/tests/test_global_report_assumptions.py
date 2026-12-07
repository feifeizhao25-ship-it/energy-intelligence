"""EnergyIQ report assumptions stay blank when the caller did not send a rate."""
from types import SimpleNamespace

from app.services.report_global import NOT_PROVIDED, build_report


def _assumptions(financial):
    model = build_report(
        {"name": "North site", "financial": financial},
        "calculation",
        SimpleNamespace(name_en="Calculation Report"),
        {},
        "Calculation",
        "confidential",
    )
    for block in model["blocks"]:
        if block[0] == "table" and block[-1] == "Assumptions register":
            return dict(block[2])
    raise AssertionError("assumptions table missing")


def test_missing_escalation_is_not_a_sample_rate():
    rows = _assumptions({})
    assert rows["Price escalation"] == NOT_PROVIDED
    assert rows["Operating cost escalation"] == NOT_PROVIDED
    assert "2.0%" not in rows["Price escalation"]
    assert "2.5%" not in rows["Operating cost escalation"]


def test_supplied_escalation_is_shown():
    rows = _assumptions({"price_escalation_rate": 0.01, "opex_escalation_rate": 0.0})
    assert rows["Price escalation"] == "1.0%"
    assert rows["Operating cost escalation"] == "0.0%"
