"""Riot Games API async HTTP client."""

from __future__ import annotations

import json
import os
import sys
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from services.logging import get_logger

load_dotenv()

RIOT_API_KEY = os.getenv("RIOT_API_KEY", "")

# Optional Redis match cache. Match data is immutable once a game ends, so
# caching by match ID saves a Riot API call whenever multiple players' reports
# pull the same match. No-op (cache always misses) when REDIS_URL is unset.
REDIS_URL = os.getenv("REDIS_URL", "")
MATCH_CACHE_TTL_S = 86400  # 24h

logger = get_logger("services.riot.client")

_redis = None


def _redis_client():
    """Lazily create a shared async Redis client. Returns None when REDIS_URL
    is unset, which callers treat as "cache disabled"."""
    global _redis
    if not REDIS_URL:
        return None
    if _redis is None:
        import redis.asyncio as aioredis
        _redis = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis

REGIONS = {
    "na":    "americas",
    "br":    "americas",
    "latam": "americas",
    "eu":    "europe",
    "ap":    "asia",
    "kr":    "asia",
}

# Riot uses region-specific hostnames for Valorant match endpoints
MATCH_HOSTS = {
    "na":    "na.api.riotgames.com",
    "br":    "br.api.riotgames.com",
    "latam": "la.api.riotgames.com",
    "eu":    "eu.api.riotgames.com",
    "ap":    "ap.api.riotgames.com",
    "kr":    "kr.api.riotgames.com",
}


class RiotAPIError(Exception):
    def __init__(self, status: int, message: str):
        self.status  = status
        self.message = message
        super().__init__(f"Riot API {status}: {message}")


class RiotClient:
    """
    Async HTTP client for the Riot Games API.
    All public methods raise RiotAPIError on non-2xx.
    Use as an async context manager:
        async with RiotClient("na") as client:
            puuid = await client.get_puuid("Name", "TAG")
    """

    def __init__(self, region: str = "na"):
        self.region      = region.lower()
        self.routing     = REGIONS.get(self.region, "americas")
        self.match_host  = MATCH_HOSTS.get(self.region, "na.api.riotgames.com")
        self._headers    = {"X-Riot-Token": RIOT_API_KEY}
        self._client     = httpx.AsyncClient(timeout=15.0)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        await self.close()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(2),          # 2 attempts total (1 retry)
        wait=wait_exponential(multiplier=1, min=1, max=3),   # max 3s between retries
        retry=retry_if_exception_type(httpx.TransportError),
        reraise=True,
    )
    async def _get(self, url: str, headers: dict | None = None) -> dict:
        h = {**self._headers, **(headers or {})}
        resp = await self._client.get(url, headers=h)
        if resp.status_code == 429:
            raise RiotAPIError(429, "Rate limited — back off and retry")
        if resp.status_code >= 400:
            raise RiotAPIError(resp.status_code, resp.text[:200])
        return resp.json()

    # ------------------------------------------------------------------
    # Account
    # ------------------------------------------------------------------

    async def get_puuid(self, game_name: str, tag_line: str) -> str:
        """Resolve Riot ID → PUUID via Account-v1."""
        url = (
            f"https://{self.routing}.api.riotgames.com"
            f"/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
        )
        data = await self._get(url)
        return data["puuid"]

    # ------------------------------------------------------------------
    # Match history
    # ------------------------------------------------------------------

    async def get_match_ids(self, puuid: str, count: int = 20) -> list[str]:
        """Fetch last `count` Valorant match IDs for a PUUID."""
        url = (
            f"https://{self.match_host}"
            f"/val/match/v1/matchlists/by-puuid/{puuid}"
        )
        data = await self._get(url)
        history = data.get("history", [])
        return [m["matchId"] for m in history[:count]]

    async def get_match(self, match_id: str) -> dict[str, Any]:
        """Fetch full match data for a match ID. Cached in Redis for 24h when
        REDIS_URL is set; falls straight through to the API when it's not, or
        if Redis itself is unreachable (cache errors never fail the request)."""
        cache_key = f"match:{match_id}"
        r = _redis_client()

        if r is not None:
            try:
                cached = await r.get(cache_key)
                if cached is not None:
                    return json.loads(cached)
            except Exception as exc:
                logger.warning("Redis GET failed for %s (%s) — falling back to API", cache_key, exc)

        url = f"https://{self.match_host}/val/match/v1/matches/{match_id}"
        data = await self._get(url)

        if r is not None:
            try:
                await r.set(cache_key, json.dumps(data), ex=MATCH_CACHE_TTL_S)
            except Exception as exc:
                logger.warning("Redis SET failed for %s (%s)", cache_key, exc)

        return data

    async def close(self):
        await self._client.aclose()
