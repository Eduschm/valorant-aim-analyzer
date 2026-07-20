"""Tests for RiotClient — all HTTP calls mocked, no real API calls."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import json

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from services.riot.client import RiotClient, RiotAPIError


def _mock_response(status: int, json_data: dict) -> MagicMock:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status
    resp.json.return_value = json_data
    resp.text = str(json_data)
    return resp


# ------------------------------------------------------------------ #
# get_puuid
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_puuid_success():
    resp = _mock_response(200, {"puuid": "abc-123", "gameName": "TenZ", "tagLine": "NA1"})
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            puuid = await client.get_puuid("TenZ", "NA1")
    assert puuid == "abc-123"


@pytest.mark.asyncio
async def test_get_puuid_404_raises():
    resp = _mock_response(404, {"status": {"message": "Not found"}})
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            with pytest.raises(RiotAPIError) as exc:
                await client.get_puuid("Ghost", "NA1")
    assert exc.value.status == 404


@pytest.mark.asyncio
async def test_get_puuid_429_rate_limit_raises():
    resp = _mock_response(429, {})
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            with pytest.raises(RiotAPIError) as exc:
                await client.get_puuid("Ghost", "NA1")
    assert exc.value.status == 429


# ------------------------------------------------------------------ #
# get_match_ids
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_match_ids_returns_list():
    history = {"history": [{"matchId": f"m{i}"} for i in range(30)]}
    resp = _mock_response(200, history)
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            ids = await client.get_match_ids("abc-puuid", count=20)
    assert len(ids) == 20
    assert ids[0] == "m0"


@pytest.mark.asyncio
async def test_get_match_ids_fewer_than_count():
    history = {"history": [{"matchId": "m0"}, {"matchId": "m1"}]}
    resp = _mock_response(200, history)
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            ids = await client.get_match_ids("abc", count=20)
    assert ids == ["m0", "m1"]


# ------------------------------------------------------------------ #
# get_match
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_match_returns_dict():
    match_data = {"matchInfo": {"matchId": "xyz"}, "players": [], "teams": []}
    resp = _mock_response(200, match_data)
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            result = await client.get_match("xyz")
    assert result["matchInfo"]["matchId"] == "xyz"


# ------------------------------------------------------------------ #
# Region routing
# ------------------------------------------------------------------ #

def test_region_routing_eu():
    c = RiotClient("eu")
    assert c.routing == "europe"
    assert c.match_host == "eu.api.riotgames.com"


def test_region_routing_br():
    c = RiotClient("br")
    assert c.routing == "americas"
    assert c.match_host == "br.api.riotgames.com"


def test_region_routing_default():
    c = RiotClient("na")
    assert c.routing == "americas"


# ------------------------------------------------------------------ #
# Async context manager
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_async_context_manager_closes_client():
    async with RiotClient("na") as client:
        assert client._client is not None
    # after exit, close() was called — httpx.AsyncClient is closed
    assert client._client.is_closed


# ------------------------------------------------------------------ #
# Redis match cache (issue #12)
# ------------------------------------------------------------------ #

@pytest.mark.asyncio
async def test_get_match_no_redis_url_skips_cache(monkeypatch):
    """REDIS_URL unset — get_match() behaves exactly as before, no cache calls."""
    from services.riot import client as client_module
    monkeypatch.setattr(client_module, "REDIS_URL", "")
    monkeypatch.setattr(client_module, "_redis", None)

    match_data = {"matchInfo": {"matchId": "xyz"}, "players": [], "teams": []}
    resp = _mock_response(200, match_data)
    with patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)) as mock_get:
        async with RiotClient("na") as client:
            result = await client.get_match("xyz")

    assert result["matchInfo"]["matchId"] == "xyz"
    mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_get_match_cache_miss_stores_result(monkeypatch):
    """REDIS_URL set, cache miss — fetches from API and writes the result back."""
    from services.riot import client as client_module
    monkeypatch.setattr(client_module, "REDIS_URL", "redis://localhost:6379")
    monkeypatch.setattr(client_module, "_redis", None)

    mock_redis = MagicMock()
    mock_redis.get = AsyncMock(return_value=None)
    mock_redis.set = AsyncMock(return_value=True)

    match_data = {"matchInfo": {"matchId": "abc"}, "players": [], "teams": []}
    resp = _mock_response(200, match_data)
    with patch("redis.asyncio.from_url", return_value=mock_redis) as mock_from_url, \
         patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)) as mock_get:
        async with RiotClient("na") as client:
            result = await client.get_match("abc")

    assert result == match_data
    mock_from_url.assert_called_once_with("redis://localhost:6379", decode_responses=True)
    mock_get.assert_called_once()
    mock_redis.get.assert_awaited_once_with("match:abc")
    mock_redis.set.assert_awaited_once()
    set_args, set_kwargs = mock_redis.set.call_args
    assert set_args[0] == "match:abc"
    assert json.loads(set_args[1]) == match_data
    assert set_kwargs["ex"] == 86400


@pytest.mark.asyncio
async def test_get_match_cache_hit_skips_api_call(monkeypatch):
    """REDIS_URL set, cache hit — the Riot API is never called."""
    from services.riot import client as client_module
    monkeypatch.setattr(client_module, "REDIS_URL", "redis://localhost:6379")
    monkeypatch.setattr(client_module, "_redis", None)

    match_data = {"matchInfo": {"matchId": "cached"}, "players": [], "teams": []}
    mock_redis = MagicMock()
    mock_redis.get = AsyncMock(return_value=json.dumps(match_data))

    with patch("redis.asyncio.from_url", return_value=mock_redis), \
         patch.object(httpx.AsyncClient, "get", new=AsyncMock()) as mock_get:
        async with RiotClient("na") as client:
            result = await client.get_match("cached")

    assert result == match_data
    mock_get.assert_not_called()


@pytest.mark.asyncio
async def test_get_match_redis_failure_falls_back_to_api(monkeypatch):
    """Redis raising on GET/SET must never break the request — API path still works."""
    from services.riot import client as client_module
    monkeypatch.setattr(client_module, "REDIS_URL", "redis://localhost:6379")
    monkeypatch.setattr(client_module, "_redis", None)

    mock_redis = MagicMock()
    mock_redis.get = AsyncMock(side_effect=ConnectionError("redis down"))
    mock_redis.set = AsyncMock(side_effect=ConnectionError("redis down"))

    match_data = {"matchInfo": {"matchId": "resilient"}, "players": [], "teams": []}
    resp = _mock_response(200, match_data)
    with patch("redis.asyncio.from_url", return_value=mock_redis), \
         patch.object(httpx.AsyncClient, "get", new=AsyncMock(return_value=resp)):
        async with RiotClient("na") as client:
            result = await client.get_match("resilient")

    assert result == match_data
