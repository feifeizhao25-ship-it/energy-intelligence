"""External resource providers must fail closed instead of inventing measurements."""

import pytest

from app.schemas.resource import SolarResourceRequest, WindResourceRequest
from app.services import resource_service
from app.services.nasa_power_service import NASAPowerService


class FailingClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        raise TimeoutError("provider timeout")

    async def __aexit__(self, exc_type, exc, tb):
        return False


@pytest.mark.asyncio
async def test_open_meteo_solar_failure_has_no_synthetic_result(monkeypatch, global_edition):
    monkeypatch.setattr(resource_service.httpx, "AsyncClient", FailingClient)
    with pytest.raises(RuntimeError, match="solar resource data is currently unavailable"):
        await resource_service.fetch_solar_resource(SolarResourceRequest(lat=31.2, lng=121.5))


@pytest.mark.asyncio
async def test_open_meteo_wind_failure_has_no_synthetic_result(monkeypatch, global_edition):
    monkeypatch.setattr(resource_service.httpx, "AsyncClient", FailingClient)
    with pytest.raises(RuntimeError, match="wind resource data is currently unavailable"):
        await resource_service.fetch_wind_resource(WindResourceRequest(lat=31.2, lng=121.5))


@pytest.mark.asyncio
async def test_open_meteo_wind_retries_once_then_fails(monkeypatch, global_edition):
    calls = {"n": 0}

    class CountingClient(FailingClient):
        async def __aenter__(self):
            calls["n"] += 1
            raise TimeoutError("provider timeout")

    monkeypatch.setattr(resource_service.httpx, "AsyncClient", CountingClient)
    with pytest.raises(RuntimeError, match="wind resource data is currently unavailable"):
        await resource_service.fetch_wind_resource(WindResourceRequest(lat=31.2, lng=121.5))
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_wind_provider_failure_is_a_friendly_503(client, auth_headers, monkeypatch):
    async def boom(body):
        raise RuntimeError("Open-Meteo wind resource data is currently unavailable")

    monkeypatch.setattr("app.api.v1.resource.fetch_wind_resource", boom)
    response = await client.post("/api/v1/resource/wind", headers=auth_headers, json={"lat": 31.2, "lng": 121.5})
    assert response.status_code == 503
    assert response.json()["detail"] == "Open-Meteo wind resource data is currently unavailable"


@pytest.mark.asyncio
async def test_nasa_failure_has_no_latitude_estimate(monkeypatch, global_edition):
    from app.services import nasa_power_service

    monkeypatch.setattr(nasa_power_service.httpx, "AsyncClient", FailingClient)
    with pytest.raises(RuntimeError, match="NASA POWER solar resource data is currently unavailable"):
        await NASAPowerService().get_solar_resource(31.2, 121.5)
