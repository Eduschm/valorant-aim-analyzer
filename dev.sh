#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate 2>/dev/null || true
uvicorn services.api.main:app --reload --port 8000 \
  --reload-dir services/api \
  --reload-dir services/riot \
  --reload-dir services/llm \
  --reload-dir contracts
