"""合规报告不写没有出处的办理周期。"""
from pathlib import Path


def test_permit_tables_do_not_invent_months():
    text = Path(__file__).resolve().parents[1].joinpath("app/routers/reports.py").read_text(encoding="utf-8")
    assert "T+" not in text
    assert text.count('"未记录"') >= 8
    assert "办理周期" in text
