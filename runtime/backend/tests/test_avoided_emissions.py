"""Missing or non-positive factors do not become a provincial or national stand-in."""

from pathlib import Path

from app.services.avoided_emissions import MISSING, avoided_emissions_paragraph

MODULE = Path(__file__).resolve().parents[1] / "app/services/avoided_emissions.py"


def test_missing_factor_states_nothing():
    assert avoided_emissions_paragraph(1000, None) == MISSING
    assert avoided_emissions_paragraph(None, 0.4) == MISSING
    assert avoided_emissions_paragraph(1000, 0) == MISSING
    assert "0.5306" not in MISSING
    assert "provincial factor is assumed" not in MISSING


def test_supplied_factor_is_multiplied_and_not_replaced():
    text = avoided_emissions_paragraph(1000, 0.5, 2)
    assert "1,000 MWh x 0.5" in text
    assert "500 tCO2 per year" in text
    assert "No provincial factor is assumed." in text
    assert "0.5306" not in text


def test_module_has_no_provincial_table():
    source = MODULE.read_text(encoding="utf-8")
    assert "0.5306" not in source
    assert "山西" not in source
    assert "No provincial factor is assumed." in source
