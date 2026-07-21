"""Public entry point for the riot service.

Two match-data providers:
  - "henrik" (default when HENRIK_API_KEY is set): HenrikDev API. Works with a
    free Henrik key and no production Riot key — this is the path that actually
    returns match data.
  - "riot": Riot's own API. Account lookup works on a dev key, but val/match/v1
    returns 403 unless the key has the Valorant product approved.

Override with the MATCH_PROVIDER env var ("henrik" | "riot").
"""

from __future__ import annotations

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from contracts.schemas import RiotReport
from services.logging import configure_logging, get_logger
from .client import RiotClient, RiotAPIError
from .henrik_client import HenrikClient, HenrikAPIError, HENRIK_API_KEY
from .parser import parse_match, derive_rank, build_riot_report
from .henrik_parser import parse_henrik_match, rank_from_mmr

configure_logging()
logger = get_logger("services.riot.service")

# Candidate regions tried in order when the caller's region guess is wrong.
# The requested region (or the default "na") is always tried first.
_REGION_FALLBACK_ORDER = ["na", "eu", "ap", "kr"]


def _resolve_provider() -> str:
    """Pick the match-data provider. Explicit MATCH_PROVIDER wins; otherwise use
    Henrik when a key is available, else fall back to the Riot direct API."""
    explicit = os.getenv("MATCH_PROVIDER", "").strip().lower()
    if explicit in {"henrik", "riot"}:
        return explicit
    return "henrik" if HENRIK_API_KEY else "riot"


async def get_riot_report(riot_id: str, region: str = "na", match_count: int = 20) -> RiotReport:
    """
    Full pipeline: "Name#TAG" → RiotReport.
    Raises RiotAPIError / HenrikAPIError if the account doesn't exist or the API
    key is invalid.
    """
    if "#" not in riot_id:
        raise ValueError(f"Invalid Riot ID format: '{riot_id}'. Expected 'Name#TAG'.")

    provider = _resolve_provider()
    logger.info("Fetching Riot report for %s via provider=%s region=%s", riot_id, provider, region)
    game_name, tag_line = riot_id.split("#", 1)

    if provider == "henrik":
        return await _get_report_henrik(game_name, tag_line, region, match_count)
    return await _get_report_riot(game_name, tag_line, region, match_count)


async def _get_report_henrik(
    game_name: str, tag_line: str, region: str, match_count: int
) -> RiotReport:
    """
    Region auto-detection: Henrik's account lookup doesn't take a region in its
    URL, so it succeeds regardless of the client's affinity and its response
    includes the account's true `region`. We use that resolved region — not the
    caller's guess — for the region-scoped matches/MMR calls, so a wrong or
    omitted `region` argument no longer breaks EU/AP/KR players.
    """
    async with HenrikClient(region) as client:
        account = await client.get_account(game_name, tag_line)
    puuid = account.get("puuid", "")
    resolved_region = account.get("region") or region
    logger.debug(
        "Henrik resolved puuid=%s for %s#%s, region=%s (requested=%s)",
        puuid, game_name, tag_line, resolved_region, region,
    )

    async with HenrikClient(resolved_region) as client:
        raw_matches = await client.get_matches(game_name, tag_line, size=match_count)
        matches = []
        for raw in raw_matches:
            stat = parse_henrik_match(raw, puuid)
            if stat:
                matches.append(stat)

        # MMR is non-fatal: rank still derivable from match tiers if it fails.
        try:
            mmr = await client.get_mmr(game_name, tag_line)
        except HenrikAPIError as exc:
            logger.warning("Henrik MMR fetch failed (%s) — deriving rank from matches", exc)
            mmr = {}

    rank_data = rank_from_mmr(mmr, matches)
    report = build_riot_report(puuid, game_name, tag_line, matches, rank_data, region=resolved_region)
    logger.info(
        "Built RiotReport (henrik) for %s#%s with %d matches (region=%s)",
        game_name, tag_line, len(matches), resolved_region,
    )
    return report


async def _get_report_riot(
    game_name: str, tag_line: str, region: str, match_count: int
) -> RiotReport:
    """
    Region auto-detection: the caller's `region` (or the "na" default) is tried
    first. If PUUID/match-list lookup fails with 403/404 — the caller guessed
    wrong, or omitted region entirely for a non-NA player — the remaining
    regions in `_REGION_FALLBACK_ORDER` are tried in turn. The region that
    actually resolves is stored on `RiotReport.region`.
    """
    candidates = [region] + [r for r in _REGION_FALLBACK_ORDER if r != region]

    puuid = None
    matches: list = []
    resolved_region = region
    for i, candidate in enumerate(candidates):
        is_last = i == len(candidates) - 1
        try:
            async with RiotClient(candidate) as client:
                puuid = await client.get_puuid(game_name, tag_line)
                logger.debug("Riot resolved puuid=%s for %s#%s in region=%s", puuid, game_name, tag_line, candidate)

                match_ids = await client.get_match_ids(puuid, count=match_count)
                matches = []
                for mid in match_ids:
                    try:
                        raw = await client.get_match(mid)
                        stat = parse_match(raw, puuid)
                        if stat:
                            matches.append(stat)
                    except RiotAPIError:
                        logger.warning("Skipping match %s due to RiotAPIError", mid)
                        continue
            resolved_region = candidate
            break
        except RiotAPIError as exc:
            if exc.status in (403, 404) and not is_last:
                logger.info(
                    "Region %s failed (%s) for %s#%s — trying next candidate",
                    candidate, exc.status, game_name, tag_line,
                )
                continue
            raise

    rank_data = derive_rank(matches)
    report = build_riot_report(puuid, game_name, tag_line, matches, rank_data, region=resolved_region)
    logger.info(
        "Built RiotReport (riot) for %s#%s with %d matches (region=%s)",
        game_name, tag_line, len(matches), resolved_region,
    )
    return report
