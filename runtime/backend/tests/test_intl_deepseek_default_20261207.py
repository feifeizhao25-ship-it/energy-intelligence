"""EnergyIQ 默认走 DeepSeek 的 OpenAI 兼容接口，回答提示词要求英文。"""
from app.api.v1.ai_assistant import SYSTEM_PROMPT
from app.config import Settings, settings
from app.services.ai_service import AIAssistant


def test_energyiq_prompt_requires_english():
    assert "Answer in English." in SYSTEM_PROMPT
    assert "EnergyIQ replies are in English" in SYSTEM_PROMPT


def test_global_market_defaults_to_deepseek_chat(monkeypatch):
    monkeypatch.setattr(settings, "APP_EDITION", "global")
    monkeypatch.setattr(settings, "INTL_AI_PROVIDER", "deepseek")
    monkeypatch.setattr(settings, "INTL_DEEPSEEK_MODEL", "deepseek-chat")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "test-deepseek-key")
    monkeypatch.setattr(settings, "DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "should-not-be-default")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "should-not-be-default")
    assistant = AIAssistant()

    client, provider, model, extra = assistant._provider("global")

    assert provider == "deepseek"
    assert model == "deepseek-chat"
    assert extra is None
    assert str(client.base_url).rstrip("/") == "https://api.deepseek.com"
    assert "should-not-be-default" not in model
    assert Settings.model_fields["DEEPSEEK_MODEL"].default == "deepseek-flash"


def test_global_provider_can_switch_to_openrouter(monkeypatch):
    monkeypatch.setattr(settings, "APP_EDITION", "global")
    monkeypatch.setattr(settings, "INTL_AI_PROVIDER", "openrouter")
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "test-openrouter")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", "test-deepseek-key")
    assistant = AIAssistant()

    _client, provider, model, extra = assistant._provider("global")

    assert provider == "openrouter"
    assert model == settings.OPENROUTER_MODEL_QUALITY
    assert extra["provider"]["data_collection"] == "deny"


def test_global_deepseek_without_key_is_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "APP_EDITION", "global")
    monkeypatch.setattr(settings, "INTL_AI_PROVIDER", "deepseek")
    monkeypatch.setattr(settings, "DEEPSEEK_API_KEY", None)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", None)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", None)
    assistant = AIAssistant()

    try:
        assistant._provider("global")
    except RuntimeError as error:
        assert "not configured" in str(error)
    else:
        raise AssertionError("missing DeepSeek key should not pretend a model is available")
