"""EnergyIQ reports do not invent a grid factor or its as-of date."""
from types import SimpleNamespace

from app.services.report_global import build_report


def _text(financial, **extra):
    model = build_report(
        {"name": "North site", "financial": financial, **extra},
        "calculation",
        SimpleNamespace(name_en="Calculation Report"),
        {},
        "Calculation",
        "confidential",
    )
    return " ".join(block[1] for block in model["blocks"] if block[0] == "p")


def test_missing_factor_records_no_as_of_date_and_no_sample_factor():
    text = _text({})
    assert "no as-of date is recorded" in text
    assert "0.5306" not in text
    assert "No grid emission factor was supplied" in text


def test_supplied_factor_without_a_date_says_the_date_is_missing():
    text = _text({"annual_generation_mwh": 1000, "grid_emission_factor_tco2_per_mwh": 0.4, "project_life_years": 2})
    assert "1,000 MWh x 0.4 tCO2/MWh = 400 tCO2 per year" in text
    assert "No as-of date was supplied with the factor." in text


def test_supplied_as_of_date_is_quoted():
    text = _text(
        {"annual_generation_mwh": 10, "grid_emission_factor_tco2_per_mwh": 0.2},
        grid_emission_factor_as_of="2024-01-01",
    )
    assert "As-of date supplied with the factor: 2024-01-01." in text
