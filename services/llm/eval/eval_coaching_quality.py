"""Periodic quality eval for generate_coaching_report() — issue #9.

Calls the real Anthropic API (unlike services/llm/tests/*, which mock it) across
five fixture RiotReports spanning Iron through Immortal. Checks that coaching
is grounded in the player's actual numbers, not generic filler.

    pytest -m eval services/llm/eval/eval_coaching_quality.py -v

Requires: ANTHROPIC_API_KEY set in environment. Skips otherwise.
Pass threshold: 4/5 fixtures pass.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import pytest

from contracts.schemas import RiotReport
from services.llm.eval.fixtures import ALL_FIXTURES, EvalFixture


def _number_strings_for_report(riot: RiotReport) -> set[str]:
    """Every plausible numeric substring build_prompt() puts in front of the model."""
    numbers = {
        f"{riot.avg_headshot_pct:.0f}",
        f"{riot.avg_headshot_pct:.1f}",
        f"{riot.avg_adr:.0f}",
        f"{riot.avg_adr:.1f}",
        f"{riot.win_rate * 100:.0f}",
        f"{riot.win_rate:.2f}",
    }
    for m in riot.matches:
        numbers.add(str(m.kills))
        numbers.add(str(m.deaths))
        numbers.add(str(m.assists))
        numbers.add(f"{m.headshot_pct:.0f}")
        numbers.add(f"{m.adr:.0f}")
    return numbers


def _tips_reference_numbers(tips: list[str], numbers: set[str]) -> bool:
    return all(any(num in tip for num in numbers) for tip in tips)


def _weakness_references_weak_stat(top_weakness: str, fixture: EvalFixture) -> bool:
    return any(n in top_weakness for n in fixture.weak_stat_numbers)


async def _run_fixture(fixture: EvalFixture) -> tuple[bool, str]:
    from services.llm.coach import generate_coaching_report

    report = await generate_coaching_report(fixture.riot_report)

    numbers = _number_strings_for_report(fixture.riot_report)
    tips_ok = bool(report.tips) and _tips_reference_numbers(report.tips, numbers)
    weakness_ok = _weakness_references_weak_stat(report.top_weakness, fixture)

    if tips_ok and weakness_ok:
        return True, ""
    reasons = []
    if not tips_ok:
        reasons.append(f"tips did not all reference an input stat: {report.tips}")
    if not weakness_ok:
        reasons.append(
            f"top_weakness did not reference the below-median {fixture.weak_stat} "
            f"({fixture.weak_stat_numbers}): {report.top_weakness!r}"
        )
    return False, "; ".join(reasons)


@pytest.mark.eval
@pytest.mark.asyncio
async def test_eval_coaching_quality_across_rank_fixtures():
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        pytest.skip("ANTHROPIC_API_KEY not set — skipping live eval")

    results = []
    for fixture in ALL_FIXTURES:
        passed, reason = await _run_fixture(fixture)
        results.append((fixture.name, passed, reason))

    pass_count = sum(1 for _, passed, _ in results if passed)
    summary = "\n".join(
        f"  {'PASS' if passed else 'FAIL'} {name}" + (f" — {reason}" if reason else "")
        for name, passed, reason in results
    )
    assert pass_count >= 4, f"Only {pass_count}/{len(results)} fixtures passed:\n{summary}"
