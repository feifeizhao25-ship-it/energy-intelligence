"""Resource responses do not attach an unsourced 0-100 score."""

from pathlib import Path

from app.services.resource_class import _classify_solar, _classify_wind

SERVICE = Path(__file__).resolve().parents[1] / "app/services/resource_service.py"


def test_class_letters_stay_and_score_is_empty():
    assert _classify_solar(1800) == ("II", None)
    assert _classify_wind(250) == ("III", None)
    assert _classify_solar(0)[1] is None
    assert _classify_wind(1e9)[1] is None


def test_wind_response_builder_does_not_scale_density_into_a_score():
    text = SERVICE.read_text(encoding="utf-8")
    assert "wpd / 10.0" not in text
    assert "score=None" in text
