"""EnergyIQ reports do not state a national installation total."""
from pathlib import Path

NOTE = "No national installation total is stated. No statistical release is attached."


def test_english_report_states_no_national_total():
    text = Path(__file__).resolve().parents[1].joinpath("app/services/report_global.py").read_text(encoding="utf-8")
    assert "200GW" not in text
    assert "70GW" not in text
    assert text.count(NOTE) == 1
    assert '("p", NATIONAL_CAPACITY_NOTE)' in text
    assert not any(ch.isdigit() for ch in NOTE)
    assert not any("\u4e00" <= ch <= "\u9fff" for ch in NOTE)
