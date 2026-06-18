"""Parse raw Riot API match JSON into typed MatchStat / RiotReport objects."""

from __future__ import annotations

import json
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from collections import Counter
from contracts.schemas import MatchStat, RiotReport

_WEAPONS_PATH = os.path.join(os.path.dirname(__file__), "data", "weapons.json")
_WEAPONS: dict[str, str] | None = None

_AGENTS_PATH = os.path.join(os.path.dirname(__file__), "data", "agents.json")
_AGENTS: dict[str, str] | None = None


def _load_weapons() -> dict[str, str]:
    global _WEAPONS
    if _WEAPONS is None:
        try:
            with open(_WEAPONS_PATH) as f:
                _WEAPONS = json.load(f)
        except (OSError, json.JSONDecodeError):
            _WEAPONS = {}
    return _WEAPONS


def weapon_uuid_to_name(uuid: str, weapons: dict[str, str] | None = None) -> str:
    """Resolve a Riot weapon UUID to a display name; return the UUID on miss."""
    if weapons is None:
        weapons = _load_weapons()
    return weapons.get(uuid.lower(), uuid)


def _load_agents() -> dict[str, str]:
    global _AGENTS
    if _AGENTS is None:
        try:
            with open(_AGENTS_PATH) as f:
                _AGENTS = json.load(f)
        except (OSError, json.JSONDecodeError):
            _AGENTS = {}
    return _AGENTS


def agent_uuid_to_name(uuid: str, agents: dict[str, str] | None = None) -> str:
    """Resolve a Riot agent characterId UUID to a display name; return the UUID on miss."""
    if agents is None:
        agents = _load_agents()
    return agents.get(uuid.lower(), uuid)


# Riot competitiveTier int -> human-readable rank name.
# Tiers 1-2 are unused (legacy); anything unmapped falls back to "Unranked".
TIER_NAMES: dict[int, str] = {
    0:  "Unranked",
    3:  "Iron 1",      4:  "Iron 2",      5:  "Iron 3",
    6:  "Bronze 1",    7:  "Bronze 2",    8:  "Bronze 3",
    9:  "Silver 1",    10: "Silver 2",    11: "Silver 3",
    12: "Gold 1",      13: "Gold 2",      14: "Gold 3",
    15: "Platinum 1",  16: "Platinum 2",  17: "Platinum 3",
    18: "Diamond 1",   19: "Diamond 2",   20: "Diamond 3",
    21: "Ascendant 1", 22: "Ascendant 2", 23: "Ascendant 3",
    24: "Immortal 1",  25: "Immortal 2",  26: "Immortal 3",
    27: "Radiant",
}


def tier_name(tier: int) -> str:
    """Map a Riot competitiveTier integer to a rank label."""
    return TIER_NAMES.get(tier, "Unranked")


def parse_match(raw_match: dict, puuid: str) -> MatchStat | None:
    """
    Extract one player's MatchStat from a raw Riot match payload.
    Returns None if the player is not in this match.
    """
    info    = raw_match.get("matchInfo", {})
    players = raw_match.get("players", [])
    teams   = raw_match.get("teams", [])

    player = next((p for p in players if p.get("puuid") == puuid), None)
    if player is None:
        return None

    stats     = player.get("stats", {})
    kills     = stats.get("kills", 0)
    deaths    = stats.get("deaths", 0)
    assists   = stats.get("assists", 0)
    headshots = stats.get("headshots", 0)
    bodyshots = stats.get("bodyshots", 0)
    legshots  = stats.get("legshots", 0)
    score     = stats.get("score", 0)

    total_shots = headshots + bodyshots + legshots
    hs_pct = (headshots / total_shots * 100) if total_shots > 0 else 0.0

    num_rounds = info.get("numberOfRounds", max(info.get("roundsPlayed", 1), 1))
    # Use real per-round damage when available; fall back to score/rounds proxy.
    adr = _calculate_adr(raw_match, puuid, num_rounds, fallback_score=score)

    # Determine if this player's team won
    team_id = player.get("teamId", "")
    team    = next((t for t in teams if t.get("teamId") == team_id), {})
    won     = team.get("won", False)

    # characterId is a UUID; resolve to a display name (e.g. "Jett")
    agent = agent_uuid_to_name(player.get("characterId", "Unknown"))

    # Riot exposes the player's rank for the match via competitiveTier
    competitive_tier = int(player.get("competitiveTier", 0) or 0)

    # Weapon: not directly in player object; would need round-level data
    # Use the most-used weapon from round stats if available
    weapon = _extract_top_weapon(raw_match, puuid)

    match_id = raw_match.get("matchInfo", {}).get("matchId", "")

    return MatchStat(
        match_id=match_id,
        agent=agent,
        weapon=weapon,
        kills=kills,
        deaths=deaths,
        assists=assists,
        headshot_pct=round(hs_pct, 1),
        adr=round(adr, 1),
        won=won,
        competitive_tier=competitive_tier,
    )


def _calculate_adr(
    raw_match: dict, puuid: str, num_rounds: int, fallback_score: float = 0.0
) -> float:
    """
    Sum `playerRoundStats[*].damage[*].damage` when present.
    Falls back to combat-score/rounds (Riot doesn't expose damage on dev keys).
    """
    rounds = raw_match.get("roundResults", [])
    if rounds:
        total = 0
        for rnd in rounds:
            for ps in rnd.get("playerStats", []):
                if ps.get("puuid") != puuid:
                    continue
                for dmg in ps.get("damage", []):
                    total += dmg.get("damage", 0)
        return total / num_rounds if num_rounds > 0 else 0.0
    # Fallback: combat score is a rough proxy
    return fallback_score / num_rounds if num_rounds > 0 else 0.0


def _extract_top_weapon(raw_match: dict, puuid: str) -> str:
    """Best-effort weapon extraction from round results; resolves UUIDs to names."""
    rounds = raw_match.get("roundResults", [])
    weapon_kills: Counter = Counter()

    for rnd in rounds:
        for player_stat in rnd.get("playerStats", []):
            if player_stat.get("puuid") != puuid:
                continue
            for kill in player_stat.get("kills", []):
                weapon_id = kill.get("finishingDamage", {}).get("damageItem", "")
                if weapon_id:
                    weapon_kills[weapon_id] += 1

    if weapon_kills:
        raw_uuid = weapon_kills.most_common(1)[0][0]
        return weapon_uuid_to_name(raw_uuid)
    return "Unknown"


def derive_rank(matches: list[MatchStat]) -> dict:
    """
    Derive current rank and rank_delta from Riot match data.
    `matches` is newest-first (matches[0] is the most recent game).
    rank_delta is the competitiveTier change from the oldest fetched
    match to the newest (+ = climbed, - = dropped).
    Returns {"rank": str, "rank_delta": int}
    """
    ranked = [m for m in matches if m.competitive_tier > 0]
    if not ranked:
        return {"rank": "Unranked", "rank_delta": 0}

    current_tier = ranked[0].competitive_tier
    rank_delta   = current_tier - ranked[-1].competitive_tier
    return {"rank": tier_name(current_tier), "rank_delta": int(rank_delta)}


def build_riot_report(
    puuid: str,
    game_name: str,
    tag_line: str,
    matches: list[MatchStat],
    rank_data: dict,
) -> RiotReport:
    """Aggregate a list of MatchStat into a RiotReport summary."""
    if not matches:
        return RiotReport(
            puuid=puuid,
            game_name=game_name,
            tag_line=tag_line,
            current_rank=rank_data.get("rank", "Unranked"),
            rank_delta=rank_data.get("rank_delta", 0),
            matches=[],
            avg_headshot_pct=0.0,
            avg_adr=0.0,
            top_agent="Unknown",
            top_weapon="Unknown",
            win_rate=0.0,
        )

    avg_hs  = sum(m.headshot_pct for m in matches) / len(matches)
    avg_adr = sum(m.adr          for m in matches) / len(matches)
    wins    = sum(1 for m in matches if m.won)

    agents  = Counter(m.agent  for m in matches if m.agent  != "Unknown")
    weapons = Counter(m.weapon for m in matches if m.weapon != "Unknown")

    top_agent  = agents.most_common(1)[0][0]  if agents  else "Unknown"
    top_weapon = weapons.most_common(1)[0][0] if weapons else "Unknown"

    return RiotReport(
        puuid=puuid,
        game_name=game_name,
        tag_line=tag_line,
        current_rank=rank_data.get("rank", "Unranked"),
        rank_delta=rank_data.get("rank_delta", 0),
        matches=matches,
        avg_headshot_pct=round(avg_hs, 1),
        avg_adr=round(avg_adr, 1),
        top_agent=top_agent,
        top_weapon=top_weapon,
        win_rate=round(wins / len(matches), 2),
    )
