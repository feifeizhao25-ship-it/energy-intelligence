"""投资报告不写没有公报出处的全国新增装机。"""
from pathlib import Path

NOTE = "未附国家能源局统计公报，不写全国新增装机。"


def test_report_omits_unsourced_national_capacity():
    text = Path(__file__).resolve().parents[1].joinpath("app/routers/reports.py").read_text(encoding="utf-8")
    assert "200GW" not in text
    assert "70GW" not in text
    assert "超过 200" not in text
    assert text.count(NOTE) == 2
    assert not any(ch.isdigit() for ch in NOTE)
