"""International skill results keep their references and do not add a score."""

from app.skills.global_view import NO_EXTERNAL_SCORE, localize_meta, localize_result


def test_result_drops_a_supplied_score():
    result = localize_result("RA-002", {"external_score": 0.91, "confidence": 0.8, "grade": "III"})
    assert result["external_score"] is None
    assert result["external_score_note"] == NO_EXTERNAL_SCORE
    assert result["grade"] == "III"
    assert "verified" not in result["external_score_note"].lower()


def test_catalog_entry_is_not_scored():
    meta = localize_meta({
        "skill_id": "FM-001",
        "name": "度电成本",
        "description": "中文说明",
        "references": ["不应覆盖"],
        "tags": ["光伏"],
        "external_score": 88,
    })
    assert meta["external_score"] is None
    assert meta["external_score_note"] == NO_EXTERNAL_SCORE
    assert meta["name"] == "Levelized Cost of Energy (LCOE)"
    assert meta["references"]
    assert meta["tags"] == []
