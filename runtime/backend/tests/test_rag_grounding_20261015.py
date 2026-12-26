"""RAG：中文分词、先检索后生成、136号文 / OBBBA 语料已按原文校正。"""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from app.api.v1 import ai_assistant as aa
from app.services import rag_service
from app.services.rag_service import RAGService, tokenize

DATA = json.loads((Path(__file__).resolve().parents[1] / "data" / "rag_sources.json").read_text("utf-8"))
BY_ID = {s["source_id"]: s for s in DATA["sources"]}


def test_chinese_tokenize_produces_bigrams():
    toks = tokenize("新能源上网电价 ITC 2025")
    assert {"新能", "电价", "itc", "2025"} <= toks


@pytest.mark.usefixtures("library_clock_inside_review_window")
def test_chinese_query_retrieves_136():
    hits = RAGService().search("新能源上网电价市场化改革 机制电价", top_k=3, market="cn").hits
    assert hits[0].source_id == "policy-cn-136"
    assert hits[0].score > 0


@pytest.mark.usefixtures("library_clock_inside_review_window")
def test_english_query_retrieves_obbba():
    hits = RAGService().search("solar tax credit 48E beginning of construction", top_k=3, market="global").hits
    assert hits[0].source_id == "policy-us-itc"


def test_past_review_window_excludes_136_and_does_not_relabel_another_source(monkeypatch):
    """After 136's own review window, that row is out. Another row keeps its own name."""
    verified = date.fromisoformat(BY_ID["policy-cn-136"]["last_verified_at"])
    interval = int(BY_ID["policy-cn-136"]["verify_interval_days"])
    past = verified + timedelta(days=interval + 1)

    class Frozen(date):
        @classmethod
        def today(cls):
            return past

    monkeypatch.setattr(rag_service, "date", Frozen)
    query = "136号文 机制电价 存量 增量"
    hits = RAGService().search(query, top_k=3, market="cn", exclude_stale=True).hits
    assert all(hit.source_id != "policy-cn-136" for hit in hits)
    for hit in hits:
        assert hit.metadata.get("doc_number") != "发改价格〔2025〕136号"
        assert "发改价格〔2025〕136号" not in hit.title
    retrieved = aa._retrieve(query, "cn")
    shown, evidence, _expired = aa._library_stand_in(query, retrieved, "cn", None)
    assert any(hit.source_id == "policy-cn-136" for hit in retrieved)
    assert "待复核 · 上次核验" in shown
    assert "不作为正式可研或报告结论依据" in shown
    assert any(source.get("source_id") == "policy-cn-136" for source in evidence.get("sources") or [])
    assert all(
        source.get("usable_for_conclusion") is False
        for source in evidence.get("sources") or []
        if source.get("source_id") == "policy-cn-136"
    )


def test_136_entry_matches_primary_source():
    d = BY_ID["policy-cn-136"]
    assert "发改价格〔2025〕136号" in d["title"]
    assert d["source_url"] == "https://www.ndrc.gov.cn/xxgk/zcfb/tz/202502/t20250209_1396066.html"
    assert "2025年6月1日" in d["content"] and d["published_at"] == "2025-02-09"
    assert "分布式光伏并网管理细则" not in d["title"]


def test_us_itc_entry_reflects_obbba():
    d = BY_ID["policy-us-itc"]
    c = d["content"]
    assert "July 4, 2026" in c and "December 31, 2027" in c
    assert "December 31, 2025" not in c
    assert d["published_at"] == "2025-08-15"
    assert d["source_url"] == "https://www.irs.gov/pub/irs-drop/n-25-42.pdf"
    assert "FS-2025-05" not in d["locator"]
    assert d["evidence_status"] == "legacy_unreviewed"
    faq = BY_ID["policy-us-fs-2025-05"]
    assert faq["published_at"] == "2025-08-21"
    assert "December 31, 2025" in faq["content"]
    assert faq["source_url"] != d["source_url"]
    assert faq["locator"] == "FS-2025-05 FAQ 1 and FAQ 7"
    assert faq["evidence_status"] == "legacy_unreviewed"


@pytest.mark.usefixtures("library_clock_inside_review_window")
def test_prompt_is_grounded_before_generation():
    hits = aa._retrieve("136号文 机制电价 存量 增量", "cn")
    assert hits and all(h.score > 0 for h in hits)
    prompt = aa._grounded_prompt(aa.CN_SYSTEM_PROMPT, hits, "cn")
    assert "[S1]" in prompt and "ndrc.gov.cn" in prompt


def test_no_hits_prompt_forbids_citations():
    prompt = aa._grounded_prompt(aa.SYSTEM_PROMPT, [], "global")
    assert "no matching document" in prompt
    env = aa._evidence_for("x", [])
    assert env["sources"] == []
