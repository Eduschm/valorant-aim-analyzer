"""
Refresh services/riot/data/agents.json from the public Valorant API.

Usage:
    python services/riot/scripts/update_agents.py

Override the source URL via AGENTS_URL env var (useful for testing with a stub).
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

SOURCE_URL = os.getenv("AGENTS_URL", "https://valorant-api.com/v1/agents?isPlayableCharacter=true")
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "agents.json")


def fetch_agents(url: str) -> dict[str, str]:
    with urllib.request.urlopen(url, timeout=15) as resp:
        data = json.loads(resp.read())
    agents: dict[str, str] = {}
    for a in data.get("data", []):
        uuid = (a.get("uuid") or "").lower()
        name = a.get("displayName") or ""
        if uuid and name:
            agents[uuid] = name
    return agents


def main() -> None:
    print(f"Fetching agents from {SOURCE_URL} …")
    try:
        agents = fetch_agents(SOURCE_URL)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    out = os.path.abspath(OUT_PATH)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(agents, f, indent=2)
    print(f"Wrote {len(agents)} agents → {out}")


if __name__ == "__main__":
    main()
