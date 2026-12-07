"""Speech stays on the device until a voice provider is chosen."""

import pytest


@pytest.mark.asyncio
async def test_tts_names_on_device_and_leaves_the_provider_pending(client):
    response = await client.post("/api/v1/fal/tts", json={"text": "Read the assumption aloud."})
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "on-device"
    assert body["provider_status"] == "pending"
    assert body["model_name"] == "on-device-pcm"
    assert body["audio_url"]


@pytest.mark.asyncio
async def test_asr_without_audio_does_not_invent_a_vendor(client):
    response = await client.post("/api/v1/voice/asr", data={"transcript": "capacity factor"})
    assert response.status_code == 200
    body = response.json()
    assert body["text"] == "capacity factor"
    assert body["provider"] == "on-device"
    assert body["provider_status"] == "pending"
