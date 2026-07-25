"""Summarize LLM coaching-call cost logs written by services/llm/coach.py.

Reads the jsonl cost log (default llm_costs.jsonl, override with LLM_COST_LOG)
and prints total spend, call count, and average cost per report.

Usage:
    python scripts/cost_summary.py [path/to/llm_costs.jsonl]
"""

from __future__ import annotations

import json
import os
import sys


def load_entries(log_path: str) -> list[dict]:
    if not os.path.exists(log_path):
        return []

    entries = []
    with open(log_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def print_summary(entries: list[dict], log_path: str) -> None:
    if not entries:
        print(f"No cost data found at {log_path} — no coaching calls logged yet.")
        return

    total_cost = sum(e.get("cost_usd", 0.0) for e in entries)
    total_input = sum(e.get("input_tokens", 0) for e in entries)
    total_output = sum(e.get("output_tokens", 0) for e in entries)
    call_count = len(entries)
    avg_cost = total_cost / call_count

    models = sorted({e.get("model", "unknown") for e in entries})

    print(f"LLM cost summary — {log_path}")
    print(f"  Calls logged:      {call_count}")
    print(f"  Models seen:       {', '.join(models)}")
    print(f"  Total input tok:   {total_input:,}")
    print(f"  Total output tok:  {total_output:,}")
    print(f"  Total spend:       ${total_cost:.4f}")
    print(f"  Avg cost/call:     ${avg_cost:.6f}")


def main() -> None:
    log_path = sys.argv[1] if len(sys.argv) > 1 else os.getenv("LLM_COST_LOG", "llm_costs.jsonl")
    entries = load_entries(log_path)
    print_summary(entries, log_path)


if __name__ == "__main__":
    main()
