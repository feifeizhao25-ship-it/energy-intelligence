"""EnergyIQ answers carry no external skill score."""
from app.services.answer_structure import structure_answer
from app.services.external_benchmark_global import NOTE, external_benchmark_status


def test_global_answer_has_no_score():
    status = external_benchmark_status("global")
    assert status["score"] is None
    assert status["note"] == NOTE
    assert not any(ch.isdigit() for ch in NOTE)

    answer = structure_answer("Bottom line: check the sources.", "global", [], "plain")
    assert answer["external_score"] is None
    assert answer["external_score_note"] == NOTE

    domestic = structure_answer("一句话结论：请核对来源。", "cn", [], "plain")
    assert "external_score" not in domestic
    assert external_benchmark_status("cn")["score"] is None
    assert external_benchmark_status("cn")["note"] is None
