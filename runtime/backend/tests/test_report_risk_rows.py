"""报告不自拟风险等级。"""
from app.routers.reports import report_risk_rows


def test_missing_assessment_is_not_graded():
    rows = report_risk_rows({})
    assert rows == [{"name": "未提供风险评估", "level": "未评估", "description": "本报告不指定高、中、低等级。"}]
    text = rows[0]["description"]
    assert "补贴" not in text
    assert rows[0]["level"] != "中"


def test_supplied_level_is_kept_and_unknown_level_is_unrated():
    rows = report_risk_rows({
        "risks": [
            {"name": "并网", "level": "高", "description": "接入方案未定"},
            {"name": "电价", "level": "中等", "description": ""},
        ]
    })
    assert rows[0]["level"] == "高"
    assert rows[1]["level"] == "未评估"
    assert rows[1]["description"] == "未提供说明"
