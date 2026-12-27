"""2026-12-26 国内版真机缺陷：文献分页、语音转写、审图号配置、光伏测算单位。"""
from __future__ import annotations

import json

import pytest

from app.api.v1.research import resolve_page_size, resolve_research_query
from app.schemas.finance import SolarFinanceRequest
from app.services.finance_calc import power_metrics
from app.services.map_tiles import approval_from_config_file, public_map_status, resolve_map_approval_no
from app.services.speech_audio import speech_wav
from app.services.voice_asr import transcribe_audio


class MapCfg:
    APP_EDITION = "cn"
    MAP_TILE_PROVIDER = ""
    MAP_TILE_URL = ""
    TIANDITU_KEY = ""
    GAODE_MAP_KEY = ""
    TENCENT_MAP_KEY = "tencent-secret-value"
    TENCENT_MAP_SK = ""
    MAP_APPROVAL_NO = ""
    MAP_CONFIG_FILE = ""


def test_research_query_accepts_q_and_query_aliases():
    assert resolve_research_query("光伏", None) == "光伏"
    assert resolve_research_query(None, "储能") == "储能"
    assert resolve_research_query("  ", "组件") == "组件"
    assert resolve_research_query(None, None) == ""


def test_research_page_size_accepts_snake_and_camel_and_defaults_to_20():
    assert resolve_page_size(None, None) == 20
    assert resolve_page_size(10, None) == 10
    assert resolve_page_size(None, 15) == 15
    assert resolve_page_size(8, 15) == 8


@pytest.mark.asyncio
async def test_research_papers_mobile_page_size_alias_returns_200(client, auth_headers, monkeypatch):
    from app.api.v1 import research as research_api

    async def fake(q, max_results=10):
        return [{
            "id": "fixture-1", "title": "光伏组件综述", "authors": "A",
            "year": 2024, "citations": 1, "abstract": "x", "doi": None,
            "url": "https://example.cn/paper", "journal": "国内学术语料",
            "keywords": [q],
        }]

    monkeypatch.setattr(research_api, "search_arxiv", fake)
    missing_q = await client.get("/api/v1/research/papers?page=1&pageSize=20", headers=auth_headers)
    assert missing_q.status_code == 200, missing_q.text
    camel = await client.get("/api/v1/research/papers?query=光伏&page=1&pageSize=20", headers=auth_headers)
    assert camel.status_code == 200, camel.text
    body = camel.json()
    assert body["page_size"] == 20
    assert body["pageSize"] == 20
    assert body["items"][0]["title"] == "光伏组件综述"
    snake = await client.get("/api/v1/research/papers?q=光伏&page=1&page_size=20", headers=auth_headers)
    assert snake.status_code == 200, snake.text
    too_big = await client.get("/api/v1/research/papers?q=光伏&pageSize=51", headers=auth_headers)
    assert too_big.status_code == 422


@pytest.mark.asyncio
async def test_voice_asr_reads_embedded_text_and_requires_auth(client, auth_headers):
    wav = speech_wav("光伏电站")
    denied = await client.post("/api/v1/voice/asr", files={"file": ("speech.wav", wav, "audio/wav")})
    assert denied.status_code == 401
    ok = await client.post(
        "/api/v1/voice/asr",
        headers=auth_headers,
        files={"file": ("speech.wav", wav, "audio/wav")},
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["success"] is True
    assert "光伏" in body["text"]


@pytest.mark.asyncio
async def test_voice_asr_without_engine_returns_chinese_retry(monkeypatch):
    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "")
    result = await transcribe_audio(b"RIFF fake audio", filename="speech.wav")
    assert result["success"] is False
    assert result["retry"] is True
    assert "键盘" in result["message"]
    assert "语音" in result["message"]


@pytest.mark.asyncio
async def test_voice_asr_uses_configured_engine(monkeypatch):
    async def fake_dashscope(blob, **kwargs):
        assert blob == b"pcm-bytes"
        return "江苏光伏电价"

    monkeypatch.setattr("app.services.voice_asr.minimax_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.glm_key", lambda settings=None: "")
    monkeypatch.setattr("app.services.voice_asr.dashscope_key", lambda settings=None: "configured")
    monkeypatch.setattr("app.services.voice_asr.transcribe_with_dashscope", fake_dashscope)
    result = await transcribe_audio(b"pcm-bytes")
    assert result == {"success": True, "text": "江苏光伏电价", "engine": "dashscope"}


def test_map_approval_reads_config_file_and_does_not_invent_a_number(tmp_path, monkeypatch):
    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"approval_no": ""}), encoding="utf-8")
    filled = tmp_path / "filled.json"
    filled.write_text(json.dumps({"approval_no": "GS(2099)0001号"}), encoding="utf-8")
    assert approval_from_config_file(empty) == ""
    assert approval_from_config_file(filled) == "GS(2099)0001号"
    monkeypatch.delenv("MAP_APPROVAL_NO", raising=False)
    MapCfg.MAP_APPROVAL_NO = ""
    MapCfg.MAP_CONFIG_FILE = str(filled)
    assert resolve_map_approval_no(MapCfg()) == "GS(2099)0001号"
    body = public_map_status(MapCfg())
    assert body["approval_no"] == "GS(2099)0001号"
    assert body["approval_label"] == "审图号 GS(2099)0001号"
    MapCfg.MAP_CONFIG_FILE = str(empty)
    blank = public_map_status(MapCfg())
    assert blank["approval_no"] == ""
    assert blank["approval_label"] == "审图号未配置"
    MapCfg.MAP_CONFIG_FILE = ""
    MapCfg.TENCENT_MAP_KEY = ""


def test_mobile_wan_yuan_payload_matches_backend_sane_metrics():
    """界面默认 100 MWp、48500 万元、287.5 万元，必须先换成元再进引擎。"""
    wrong = power_metrics(
        SolarFinanceRequest(
            capacity_mw=100,
            capex_per_w=48500 / (100 * 1e6),
            opex_per_kw_yr=287.5 / (100 * 1000),
            electricity_price=0.35,
            capacity_factor=0.35,
            currency="USD",
        ),
        wind=False,
        en=True,
    )
    assert wrong["irr"] == pytest.approx(174826.19, abs=0.1)
    assert wrong["lcoe"] == pytest.approx(0.0, abs=1e-4)
    assert wrong["npv"] == pytest.approx(868842530.26, abs=1.0)

    capex_yuan = 48500 * 10000
    opex_yuan = 287.5 * 10000
    right = power_metrics(
        SolarFinanceRequest(
            capacity_mw=100,
            capex_per_w=capex_yuan / (100 * 1e6),
            opex_per_kw_yr=opex_yuan / (100 * 1000),
            electricity_price=0.35,
            electricity_price_unit="per_kwh",
            capacity_factor=0.35,
            currency="CNY",
            itc_rate=0,
        ),
        wind=False,
        en=False,
    )
    assert 5 < right["irr"] < 40
    assert 0.05 < right["lcoe"] < 0.5
    assert right["npv"] > 0
    assert right["irr"] != pytest.approx(174826.19, abs=1)
