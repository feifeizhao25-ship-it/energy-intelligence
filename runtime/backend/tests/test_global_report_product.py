"""EnergyIQ 报告封面使用自己的产品名。"""
from types import SimpleNamespace

from app.services.report_global import build_report


def test_cover_names_energyiq_and_not_the_domestic_product():
    model = build_report(
        {"name": "North site", "financial": {}},
        "calculation",
        SimpleNamespace(name_en="Calculation Report"),
        {},
        "Calculation",
        "confidential",
    )
    cover = dict(model["cover"])
    assert cover["Product"] == "EnergyIQ"
    blob = " ".join(f"{key} {value}" for key, value in model["cover"])
    assert "新能源智库" not in blob
    assert "艾瑞能见" not in blob
