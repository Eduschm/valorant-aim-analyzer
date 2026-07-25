"""Gate tests for rank-bracket prompt tuning + cost logging — mocked, no real API calls.

Issue #10 (rank-bracket tuning): build_prompt() / system prompt must vary by rank.
Issue #9  (cost logging):        each API call appends a cost entry to COST_LOG_PATH.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

import json
import pytest
from unittest.mock import MagicMock, patch
from contracts.schemas import RiotReport, MatchStat
from services.llm import coach
from services.llm.coach import (
    build_prompt,
    generate_coaching_report,
    _get_rank_bracket,
    _build_system_prompt,
    _log_cost,
)


def _riot_report(rank: str) -> RiotReport:
    return RiotReport(
        puuid="test-puuid", game_name="TestPlayer", tag_line="NA1",
        current_rank=rank, rank_delta=0,
        matches=[MatchStat("m1", "Jett", "Vandal", 18, 12, 3, 25.0, 160.0, True)],
        avg_headshot_pct=21.5, avg_adr=140.0, top_agent="Jett", top_weapon="Vandal", win_rate=0.5,
    )


VALID_RESPONSE = json.dumps({
    "summary": "summary text",
    "top_weakness": "weakness text",
    "tips": ["tip one", "tip two", "tip three"],
    "encouragement": "encouragement text",
})


# ---------- _get_rank_bracket ----------

@pytest.mark.parametrize("rank,expected_label", [
    ("Iron 1", "Iron/Bronze"),
    ("Bronze 3", "Iron/Bronze"),
    ("Silver 2", "Silver/Gold"),
    ("Gold 3", "Silver/Gold"),
    ("Platinum 1", "Platinum/Diamond"),
    ("Diamond 2", "Platinum/Diamond"),
    ("Immortal 1", "Immortal/Radiant"),
    ("Radiant", "Immortal/Radiant"),
])
def test_get_rank_bracket_maps_known_ranks(rank, expected_label):
    label, _focus = _get_rank_bracket(rank)
    assert label == expected_label


def test_get_rank_bracket_falls_back_for_unranked():
    label, _focus = _get_rank_bracket("Unranked")
    assert label == "Unranked"


def test_get_rank_bracket_falls_back_for_none():
    label, _focus = _get_rank_bracket(None)
    assert label == "Unranked"


# ---------- system prompt / build_prompt vary by bracket ----------

def test_system_prompt_differs_between_iron_and_diamond():
    iron_prompt = _build_system_prompt("Iron 2")
    diamond_prompt = _build_system_prompt("Diamond 1")
    assert iron_prompt != diamond_prompt
    assert "Iron/Bronze" in iron_prompt
    assert "Platinum/Diamond" in diamond_prompt


def test_build_prompt_includes_skill_bracket_line():
    prompt = build_prompt(_riot_report("Iron 2"))
    assert "Iron/Bronze" in prompt


# ---------- generate_coaching_report uses the bracket-aware system prompt ----------

@pytest.mark.asyncio
async def test_generate_coaching_report_passes_bracket_system_prompt(tmp_path, monkeypatch):
    monkeypatch.setattr(coach, "COST_LOG_PATH", str(tmp_path / "costs.jsonl"))

    mock_content = MagicMock()
    mock_content.text = VALID_RESPONSE
    mock_message = MagicMock()
    mock_message.content = [mock_content]
    mock_message.usage.input_tokens = 500
    mock_message.usage.output_tokens = 200

    with patch("services.llm.coach.anthropic.Anthropic") as MockClient, \
         patch("services.llm.coach.ANTHROPIC_API_KEY", "test-key"):
        instance = MockClient.return_value
        instance.messages.create.return_value = mock_message
        await generate_coaching_report(_riot_report("Immortal 3"))

    _, kwargs = instance.messages.create.call_args
    assert "Immortal/Radiant" in kwargs["system"]


# ---------- cost logging ----------

def test_log_cost_writes_jsonl_entry(tmp_path, monkeypatch):
    log_path = tmp_path / "costs.jsonl"
    monkeypatch.setattr(coach, "COST_LOG_PATH", str(log_path))

    _log_cost("claude-haiku-4-5", 1000, 500)

    lines = log_path.read_text().strip().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["model"] == "claude-haiku-4-5"
    assert entry["input_tokens"] == 1000
    assert entry["output_tokens"] == 500
    assert entry["cost_usd"] > 0


def test_log_cost_silently_skips_non_numeric_tokens(tmp_path, monkeypatch):
    log_path = tmp_path / "costs.jsonl"
    monkeypatch.setattr(coach, "COST_LOG_PATH", str(log_path))

    _log_cost("claude-haiku-4-5", MagicMock(), MagicMock())

    assert not log_path.exists()


@pytest.mark.asyncio
async def test_generate_coaching_report_logs_cost(tmp_path, monkeypatch):
    log_path = tmp_path / "costs.jsonl"
    monkeypatch.setattr(coach, "COST_LOG_PATH", str(log_path))

    mock_content = MagicMock()
    mock_content.text = VALID_RESPONSE
    mock_message = MagicMock()
    mock_message.content = [mock_content]
    mock_message.usage.input_tokens = 800
    mock_message.usage.output_tokens = 150

    with patch("services.llm.coach.anthropic.Anthropic") as MockClient, \
         patch("services.llm.coach.ANTHROPIC_API_KEY", "test-key"):
        instance = MockClient.return_value
        instance.messages.create.return_value = mock_message
        await generate_coaching_report(_riot_report("Gold 2"))

    lines = log_path.read_text().strip().splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["input_tokens"] == 800
    assert entry["output_tokens"] == 150
