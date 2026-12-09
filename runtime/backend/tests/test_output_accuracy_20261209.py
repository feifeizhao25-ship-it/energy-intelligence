"""REQ-D3-01：锁住已写明的分级门槛和回收期定义，并确认准确性清单还列着没有出处的项。"""
from pathlib import Path

import pytest

from app.utils.financial_utils import first_payback_year
from app.utils.wind_calculations import iec_wind_class

INVENTORY = Path(__file__).resolve().parents[3] / "docs" / "output-accuracy.md"


@pytest.mark.parametrize(
    ("speed", "expected"),
    [
        (10, "I"),
        (9.99, "II"),
        (8.5, "II"),
        (8.49, "III"),
        (7.5, "III"),
        (7.49, "S"),
        (0, "S"),
    ],
)
def test_iec_class_uses_the_coded_annual_mean_thresholds(speed, expected):
    assert iec_wind_class(speed) == expected


def test_payback_is_the_first_positive_cumulative_year_not_an_interpolation():
    assert first_payback_year([-100, 60, 60]) == 2
    assert first_payback_year([-100, 101]) == 1
    assert first_payback_year([-100, 100]) is None
    assert first_payback_year([-100, 30, 30]) is None


def test_inventory_keeps_unsourced_items_instead_of_closing_them():
    text = INVENTORY.read_text(encoding="utf-8")
    for phrase in (
        "没有出处，待主人拍板",
        "不填",
        "0.4 元/kWh",
        "25.8%",
        "等效满发小时",
        "Orgill-Hollands",
        "0.45 不是厂商曲线",
        "FINANCE_CN_TAX_RATE",
    ):
        assert phrase in text
