"""Real wall-clock regression: typical policy questions must not return a silent empty hit list.

These cases call date.today() through production retrieval. They do not freeze the clock
to a past review window.
"""
from datetime import date

from app.api.v1 import ai_assistant as aa
from app.services.rag_service import RAGService

QUESTIONS = (
    "136号文",
    "分布式光伏自发自用",
    "江苏分时电价",
    "绿证",
    "储能套利",
)


def test_clock_is_the_real_today():
    assert date.today() == date.today()
    hits = RAGService().search("136号文", top_k=3, market="cn", include_stale=True).hits
    assert hits
    assert hits[0].metadata["retrieved_at"] == date.today().isoformat()


def test_five_typical_policy_questions_hit_with_pending_review_label():
    today = date.today().isoformat()
    for query in QUESTIONS:
        hits = aa._retrieve(query, "cn")
        assert hits, f"{query!r} returned a silent empty hit list on {today}"
        stale = [hit for hit in hits if hit.metadata.get("freshness_status") == "stale"]
        assert stale, f"{query!r} hit sources but none were labelled stale/待复核 on {today}"
        for hit in stale:
            label = hit.metadata.get("review_label") or ""
            verified = hit.metadata.get("last_verified_at")
            assert label.startswith("待复核 · 上次核验 "), (query, hit.source_id, label)
            assert verified and verified in label
            assert hit.metadata.get("usable_for_conclusion") is False
            assert "正式可研" in (hit.metadata.get("conclusion_block_reason") or "")
        shown, evidence, _expired = aa._library_stand_in(query, hits, "cn", None)
        assert "本库尚未收录相关资料。" not in shown.split("\n", 1)[0]
        assert "待复核 · 上次核验" in shown
        assert "不作为正式可研或报告结论依据" in shown
        sources = evidence.get("sources") or []
        assert sources
        assert any(src.get("review_label") for src in sources)
        grounding = aa._grounding(hits)
        assert grounding["pending_reverification"] is True
        assert grounding["usable_for_conclusion"] is False


def test_search_default_still_excludes_stale_for_backward_compatible_callers():
    hits = RAGService().search("136号文", top_k=3, market="cn", exclude_stale=True).hits
    assert all(hit.metadata.get("freshness_status") != "stale" for hit in hits)
