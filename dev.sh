#!/usr/bin/env bash
# Development startup script — Backend API
set -e
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python="$root/.venv/bin/python"

if [ ! -x "$python" ]; then
    echo "ERROR: venv not found at $python" >&2
    echo "Run: python -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
    exit 1
fi

cd "$root/services/api"
echo "Starting API on http://localhost:8000 ..."

# --reload-dir limits watchfiles to only source dirs, avoiding venv/data restart loops
exec "$python" -m uvicorn main:app --reload \
    --reload-dir . \
    --reload-dir "$root/contracts" \
    --reload-dir "$root/services/riot" \
    --reload-dir "$root/services/llm" \
    --port 8000
