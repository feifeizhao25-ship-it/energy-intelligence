"""EnergyIQ 文献检索不拿国内语料填空。"""
import pytest

from app.config import settings


@pytest.mark.asyncio
async def test_global_papers_do_not_use_the_domestic_corpus(client, auth_headers, monkeypatch, tmp_path):
    from app.api.v1 import research as research_api

    cache = tmp_path / "cache.json"
    cache.write_text(
        '{"records":[{"title":"光伏积灰综述","abstract":"清洗周期","external_id":"solar-1","year":2024,"url":"https://example.test/cn"}]}',
        encoding="utf-8",
    )
    monkeypatch.setenv("NENGJIAN_LITERATURE_CACHE", str(cache))
    monkeypatch.setattr(settings, "APP_EDITION", "global")

    async def no_arxiv(q, max_results=10):
        return []

    monkeypatch.setattr(research_api, "search_arxiv", no_arxiv)
    response = await client.get("/api/v1/research/papers?q=solar", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["items"] == []
    assert body["source"] == "none"
    assert body["notice"] == "No literature record was returned. Nothing was added in its place."
    assert "光伏" not in response.text
