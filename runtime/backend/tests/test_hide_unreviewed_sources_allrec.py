"""诊断报告 P1-03b：开关打开时，未经人工复核的资料条目不作为回答依据给普通用户看。"""
from types import SimpleNamespace

from app.api.v1 import ai_assistant as aa


def _hit(i, status, score=0.9):
    return SimpleNamespace(id=f"d{i}", score=score, metadata={"evidence_status": status})


class _Rag:
    def __init__(self, hits):
        self.hits = hits
        self.top_k = None

    def search(self, query, top_k=5, **kw):
        self.top_k = top_k
        return SimpleNamespace(hits=self.hits[:top_k])


def _run(monkeypatch, hits):
    rag = _Rag(hits)
    monkeypatch.setattr(aa, "_RAG_SERVICE", rag)
    return [h.id for h in aa._retrieve("光伏补贴政策", "global")], rag


HITS = [_hit(1, "auto_extracted"), _hit(2, "legacy_unreviewed"), _hit(3, "pending"),
        _hit(4, "auto_extracted"), _hit(5, "official_text_read")]


def test_switch_on_keeps_only_reviewed_sources(monkeypatch):
    monkeypatch.setenv("RAG_HIDE_UNREVIEWED_SOURCES", "1")
    ids, rag = _run(monkeypatch, HITS)
    assert ids == ["d5"]
    assert rag.top_k >= 5  # a reviewed source ranked below unreviewed ones is still found


def test_switch_on_with_nothing_reviewed_gives_no_sources(monkeypatch):
    monkeypatch.setenv("RAG_HIDE_UNREVIEWED_SOURCES", "true")
    ids, _ = _run(monkeypatch, HITS[:4])
    assert ids == []


def test_default_is_unchanged(monkeypatch):
    monkeypatch.delenv("RAG_HIDE_UNREVIEWED_SOURCES", raising=False)
    ids, rag = _run(monkeypatch, HITS)
    assert ids == ["d1", "d2", "d3"] and rag.top_k == 3
