"""能2：正文按条切开；中文同义词放宽检索；点名文号时不拿别的文件顶上。"""
import pytest

pytestmark = pytest.mark.usefixtures("library_clock_inside_review_window")

from app.services.rag_service import RAGService, synonym_tokens


def _doc(**extra):
    base = {
        "source_id": "sample-measures",
        "title": "关于《分布式光伏发电开发建设管理办法》的通知",
        "content": "第一条 为规范分布式光伏发电开发建设，制定本办法。第六条 备案材料包括项目业主身份证明和建设方案。",
        "lang": "cn",
        "year": 2025,
        "last_verified_at": "2026-10-20",
        "published_at": "2025-01-15",
        "doc_number": "国能发新能〔2025〕1号",
        "evidence_status": "pending_review",
        "countries": ["CN"],
        "jurisdiction": "全国",
    }
    base.update(extra)
    return base


def test_two_questions_return_the_measures_and_a_clause():
    service = RAGService()
    for query in ("分布式光伏备案需要哪些材料", "分布式光伏并网、备案和绿证相关的政策文献"):
        hits = service.search(query, top_k=3, market="cn").hits
        assert hits, query
        assert hits[0].source_id == "policy-cn-nonum-152179d7"
        clauses = (hits[0].metadata or {}).get("clauses") or []
        assert clauses, query
        assert any(str(item.get("key") or "").startswith("第") for item in clauses)


def test_named_clause_is_attached_without_inventing_later_articles():
    service = RAGService([_doc()])
    hits = service.search("第六条 备案材料有哪些", top_k=1, market="cn").hits
    assert hits
    matched = hits[0].metadata["matched_clause"]
    assert matched["key"].startswith("第六条")
    assert "备案材料" in matched["excerpt"]
    assert "第七条" not in (hits[0].content or "")


def test_synonym_solar_matches_photovoltaic_wording():
    assert "光伏" in "".join(synonym_tokens("太阳能发电备案"))
    service = RAGService([_doc()])
    hits = service.search("太阳能发电项目备案要准备什么材料", top_k=1, market="cn").hits
    assert hits and hits[0].source_id == "sample-measures"


def test_unknown_document_number_stays_empty_after_widening():
    from app.api.v1.ai_assistant import _retrieve

    assert _retrieve("发改能源规〔2099〕999号现在还有效吗", "cn") == []
