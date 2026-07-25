"""LLM coaching service — generates personalised Valorant aim coaching reports."""

from __future__ import annotations

import json
import os
import sys
import time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import anthropic
from dotenv import load_dotenv

from contracts.schemas import RiotReport, CVReport, CoachingReport
from services.logging import configure_logging, get_logger

load_dotenv()
configure_logging()
logger = get_logger("services.llm.coach")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL             = os.getenv("LLM_MODEL", "claude-haiku-4-5")

# Where per-call cost entries are appended (jsonl). Override with LLM_COST_LOG.
COST_LOG_PATH = os.getenv("LLM_COST_LOG", "llm_costs.jsonl")

# Approximate cost per million tokens (USD). Update when Anthropic pricing changes.
_MODEL_COST_PER_MTOK: dict[str, dict[str, float]] = {
    "claude-haiku-4-5":           {"input": 1.00, "output": 5.00},
    "claude-haiku-4-5-20251001":  {"input": 1.00, "output": 5.00},
    "claude-sonnet-4-5":          {"input": 3.00, "output": 15.00},
    "claude-opus-4-5":            {"input": 15.00, "output": 75.00},
}
_DEFAULT_COST_RATE = {"input": 3.00, "output": 15.00}

# Rank bracket → (label, coaching focus). Matched against the first word of
# RiotReport.current_rank (e.g. "Gold 2" -> "Gold" -> Silver/Gold bracket).
_RANK_BRACKETS: dict[str, tuple[str, str]] = {
    "iron":     ("Iron/Bronze",      "crosshair placement fundamentals, economy basics, agent utility"),
    "bronze":   ("Iron/Bronze",      "crosshair placement fundamentals, economy basics, agent utility"),
    "silver":   ("Silver/Gold",      "map control, trade discipline, peeking angles"),
    "gold":     ("Silver/Gold",      "map control, trade discipline, peeking angles"),
    "platinum": ("Platinum/Diamond", "anti-strafe timing, spray transfers, rotations, info plays"),
    "diamond":  ("Platinum/Diamond", "anti-strafe timing, spray transfers, rotations, info plays"),
    "ascendant": ("Platinum/Diamond", "anti-strafe timing, spray transfers, rotations, info plays"),
    "immortal": ("Immortal/Radiant", "mental game, opponent reads, meta adaptation"),
    "radiant":  ("Immortal/Radiant", "mental game, opponent reads, meta adaptation"),
}
_DEFAULT_BRACKET = ("Unranked", "fundamentals — crosshair placement, economy basics, agent utility")

SYSTEM_PROMPT = (
    "You are an expert Valorant aim coach. Analyse the player statistics provided "
    "and identify the most impactful aiming mistakes. Be direct, specific, and actionable. "
    "Reference exact numbers from the data — never be vague. "
    "The player's skill bracket and coaching focus are given below — tailor every tip to "
    "that bracket: fundamentals for Iron/Bronze, map sense for Silver/Gold, mechanical "
    "refinement for Platinum/Diamond, strategic depth for Immortal/Radiant. "
    "Respond ONLY with valid JSON matching the schema below. No prose outside the JSON.\n\n"
    "Schema:\n"
    '{\n'
    '  "summary": "string — 2-3 sentences. Mention rank, HS%, win rate.",\n'
    '  "top_weakness": "string — the single biggest issue. Reference a specific stat.",\n'
    '  "tips": ["string", ...],  // 3-5 items. Each tip references a number from the data.\n'
    '  "encouragement": "string — one genuine closing line."\n'
    '}'
)


def _get_rank_bracket(rank: str | None) -> tuple[str, str]:
    """Map a rank string (e.g. 'Gold 2', 'Immortal 1') to a (label, coaching focus) bracket."""
    if not rank:
        return _DEFAULT_BRACKET
    first_word = rank.strip().lower().split(" ")[0]
    return _RANK_BRACKETS.get(first_word, _DEFAULT_BRACKET)


def _build_system_prompt(rank: str | None) -> str:
    """Return SYSTEM_PROMPT with the player's rank bracket injected for tailored coaching."""
    label, focus = _get_rank_bracket(rank)
    return SYSTEM_PROMPT + f"\n\nPlayer's skill bracket: {label}. Coaching focus for this bracket: {focus}."


def _log_cost(model: str, input_tokens: object, output_tokens: object) -> None:
    """Append a cost entry to COST_LOG_PATH. Silently no-ops when token counts aren't real
    ints (e.g. unittest mocks, whose attributes coerce via __int__ but aren't real numbers)
    or on write failure — cost logging must never break a coaching call."""
    if not isinstance(input_tokens, int) or not isinstance(output_tokens, int):
        return
    in_tok, out_tok = input_tokens, output_tokens
    rates = _MODEL_COST_PER_MTOK.get(model, _DEFAULT_COST_RATE)
    cost_usd = (in_tok * rates["input"] + out_tok * rates["output"]) / 1_000_000
    entry = {
        "ts": time.time(),
        "model": model,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "cost_usd": round(cost_usd, 6),
    }
    try:
        with open(COST_LOG_PATH, "a") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError as exc:
        logger.warning("Could not write cost log to %s: %s", COST_LOG_PATH, exc)


def build_prompt(riot: RiotReport, cv: CVReport | None = None) -> str:
    n = len(riot.matches)
    bracket_label, bracket_focus = _get_rank_bracket(riot.current_rank)

    lines = [
        f"Player: {riot.game_name}#{riot.tag_line}",
        f"Rank: {riot.current_rank} (rank change over last matches: {riot.rank_delta:+d})",
        f"Skill bracket: {bracket_label} — coaching focus for this tier: {bracket_focus}",
        f"Last {n} matches:",
        f"  Win rate:          {riot.win_rate * 100:.0f}%",
        f"  Avg headshot %:    {riot.avg_headshot_pct:.1f}%",
        f"  Avg ADR:           {riot.avg_adr:.0f}",
        f"  Most-played agent: {riot.top_agent}",
        f"  Most-used weapon:  {riot.top_weapon}",
    ]

    # Recent match breakdown (last 5)
    if riot.matches:
        lines.append("\nRecent matches (newest first):")
        for m in riot.matches[:5]:
            result = "W" if m.won else "L"
            lines.append(
                f"  [{result}] {m.agent} — {m.kills}/{m.deaths}/{m.assists} "
                f"HS%:{m.headshot_pct:.0f}% ADR:{m.adr:.0f} weapon:{m.weapon}"
            )

    # CV clip analysis (Phase 2)
    if cv is not None:
        lines.append(f"\nClip analysis ({cv.total_engagements} engagements, {cv.duration_s:.0f}s):")
        lines.append(f"  Mistakes per minute: {cv.mistakes_per_minute:.1f}")
        lines.append(f"  Most impactful mistake: {cv.most_impactful or 'none detected'}")
        if cv.ranked_mistakes:
            lines.append("  Top mistakes by impact:")
            for r in cv.ranked_mistakes[:3]:
                lines.append(
                    f"    {r['rank']}. {r['label']} — x{r['count']} "
                    f"(avg severity {r['avg_severity']:.2f}, {r['share_of_total']})"
                )

    lines.append("\nProvide coaching based on this data.")
    return "\n".join(lines)


async def generate_coaching_report(
    riot: RiotReport,
    cv: CVReport | None = None,
) -> CoachingReport:
    """Call Claude and parse the JSON response into a CoachingReport."""
    if not ANTHROPIC_API_KEY:
        logger.error("ANTHROPIC_API_KEY is not set")
        raise ValueError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")

    logger.info("Generating coaching report for %s#%s using model=%s", riot.game_name, riot.tag_line, MODEL)
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    prompt = build_prompt(riot, cv)
    system_prompt = _build_system_prompt(riot.current_rank)
    logger.debug("Built coaching prompt length=%d for rank=%s", len(prompt), riot.current_rank)

    message = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=system_prompt,
        messages=[{"role": "user", "content": prompt}],
    )
    _log_cost(MODEL, message.usage.input_tokens, message.usage.output_tokens)
    raw = message.content[0].text.strip()

    # Strip markdown code fences if Claude wraps the JSON
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Claude response not valid JSON, retrying once")
        # Retry once with an explicit nudge
        retry_msg = client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=system_prompt,
            messages=[
                {"role": "user",  "content": prompt},
                {"role": "assistant", "content": raw},
                {"role": "user",  "content": "Your response was not valid JSON. Reply with valid JSON only, no other text."},
            ],
        )
        _log_cost(MODEL, retry_msg.usage.input_tokens, retry_msg.usage.output_tokens)
        raw = retry_msg.content[0].text.strip()
        parsed = json.loads(raw)

    return CoachingReport(
        summary=parsed["summary"],
        top_weakness=parsed["top_weakness"],
        tips=parsed["tips"],
        encouragement=parsed["encouragement"],
        raw_response=raw,
    )
