"""Domestic skill catalog and results do not attach an external score."""

from app.skills.base import NO_EXTERNAL_SCORE_ZH, SkillExecutionResult, SkillMeta, SkillStatus


def test_catalog_entry_has_no_external_score():
    meta = SkillMeta(skill_id="ZZ-TEST-UNSCORED", name="测试技能", description="说明", category="test")
    body = meta.to_dict()
    assert body["external_score"] is None
    assert body["external_score_note"] == NO_EXTERNAL_SCORE_ZH
    assert "已审核" not in body["external_score_note"]
    assert body["review_status"] == "unreviewed"
    assert body["reviewed_by"] is None


def test_execution_envelope_has_no_external_score():
    result = SkillExecutionResult(
        skill_id="ZZ-TEST-UNSCORED",
        status=SkillStatus.COMPLETED,
        data={"external_score": 0.91},
    )
    body = result.to_dict()
    assert body["external_score"] is None
    assert body["external_score_note"] == NO_EXTERNAL_SCORE_ZH
    assert "0.91" not in body["external_score_note"]
