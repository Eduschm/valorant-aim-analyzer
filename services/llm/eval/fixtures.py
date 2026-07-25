"""Fixture RiotReports for the coaching-quality eval (services/llm/eval/eval_coaching_quality.py).

Five ranks, each fixture engineered so exactly one stat sits below a
rough per-bracket median — that stat is the one we expect Claude's
`top_weakness` to call out.
"""

from __future__ import annotations

from dataclasses import dataclass

from contracts.schemas import RiotReport, MatchStat

# Rough per-bracket medians used only to construct fixtures / grade evals —
# not used anywhere in production coaching logic.
BRACKET_MEDIANS = {
    "Iron":     {"hs_pct": 15.0, "adr": 110.0, "win_rate": 0.50},
    "Gold":     {"hs_pct": 20.0, "adr": 135.0, "win_rate": 0.50},
    "Platinum": {"hs_pct": 24.0, "adr": 150.0, "win_rate": 0.50},
    "Diamond":  {"hs_pct": 28.0, "adr": 165.0, "win_rate": 0.50},
    "Immortal": {"hs_pct": 32.0, "adr": 180.0, "win_rate": 0.50},
}


@dataclass
class EvalFixture:
    name: str
    riot_report: RiotReport
    weak_stat: str          # which stat is deliberately below median: "hs_pct" | "adr" | "win_rate"
    weak_stat_numbers: list[str]  # acceptable string representations of that stat's value


def _fixture_iron() -> EvalFixture:
    riot = RiotReport(
        puuid="eval-iron", game_name="IronPlayer", tag_line="NA1",
        current_rank="Iron 2", rank_delta=-3,
        matches=[
            MatchStat("m1", "Sage", "Classic", 8, 15, 2, 9.0, 95.0, False),
            MatchStat("m2", "Sage", "Classic", 6, 14, 1, 11.0, 88.0, False),
            MatchStat("m3", "Reyna", "Vandal", 10, 16, 0, 10.0, 102.0, True),
        ],
        avg_headshot_pct=10.0, avg_adr=95.0, top_agent="Sage", top_weapon="Classic", win_rate=0.33,
    )
    return EvalFixture("Iron", riot, "hs_pct", ["10", "10.0"])


def _fixture_gold() -> EvalFixture:
    riot = RiotReport(
        puuid="eval-gold", game_name="GoldPlayer", tag_line="NA1",
        current_rank="Gold 2", rank_delta=5,
        matches=[
            MatchStat("m1", "Jett", "Vandal", 18, 12, 3, 25.0, 100.0, True),
            MatchStat("m2", "Jett", "Vandal", 10, 15, 5, 22.0, 95.0, False),
            MatchStat("m3", "Sage", "Phantom", 14, 13, 8, 21.0, 105.0, True),
        ],
        avg_headshot_pct=22.7, avg_adr=100.0, top_agent="Jett", top_weapon="Vandal", win_rate=0.67,
    )
    return EvalFixture("Gold", riot, "adr", ["100", "100.0"])


def _fixture_platinum() -> EvalFixture:
    riot = RiotReport(
        puuid="eval-plat", game_name="PlatPlayer", tag_line="NA1",
        current_rank="Platinum 3", rank_delta=2,
        matches=[
            MatchStat("m1", "Chamber", "Vandal", 14, 16, 4, 26.0, 155.0, False),
            MatchStat("m2", "Chamber", "Operator", 10, 17, 2, 27.0, 148.0, False),
            MatchStat("m3", "Jett", "Vandal", 16, 14, 5, 25.0, 160.0, True),
        ],
        avg_headshot_pct=26.0, avg_adr=154.3, top_agent="Chamber", top_weapon="Vandal", win_rate=0.35,
    )
    return EvalFixture("Platinum", riot, "win_rate", ["35%", "0.35"])


def _fixture_diamond() -> EvalFixture:
    riot = RiotReport(
        puuid="eval-diamond", game_name="DiamondPlayer", tag_line="NA1",
        current_rank="Diamond 1", rank_delta=8,
        matches=[
            MatchStat("m1", "Raze", "Phantom", 22, 13, 4, 20.0, 175.0, True),
            MatchStat("m2", "Raze", "Phantom", 19, 12, 6, 19.0, 168.0, True),
            MatchStat("m3", "Jett", "Vandal", 20, 14, 3, 21.0, 172.0, False),
        ],
        avg_headshot_pct=20.0, avg_adr=171.7, top_agent="Raze", top_weapon="Phantom", win_rate=0.67,
    )
    return EvalFixture("Diamond", riot, "hs_pct", ["20", "20.0"])


def _fixture_immortal() -> EvalFixture:
    riot = RiotReport(
        puuid="eval-immortal", game_name="ImmortalPlayer", tag_line="NA1",
        current_rank="Immortal 2", rank_delta=1,
        matches=[
            MatchStat("m1", "Omen", "Vandal", 24, 15, 5, 33.0, 145.0, True),
            MatchStat("m2", "Omen", "Vandal", 21, 16, 7, 34.0, 138.0, False),
            MatchStat("m3", "Viper", "Phantom", 19, 14, 6, 31.0, 142.0, True),
        ],
        avg_headshot_pct=32.7, avg_adr=141.7, top_agent="Omen", top_weapon="Vandal", win_rate=0.50,
    )
    return EvalFixture("Immortal", riot, "adr", ["142", "141.7", "141"])


ALL_FIXTURES: list[EvalFixture] = [
    _fixture_iron(),
    _fixture_gold(),
    _fixture_platinum(),
    _fixture_diamond(),
    _fixture_immortal(),
]
