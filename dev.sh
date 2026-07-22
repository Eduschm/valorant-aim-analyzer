#!/usr/bin/env bash
# Development startup script — Backend API (Linux/Mac)
set -e
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "$root/.venv/bin/activate" ]; then
    source "$root/.venv/bin/activate"
fi

cd "$root/services/api"
echo "Starting API on http://localhost:8000 ..."

# --reload-dir limits watchfiles to only source dirs, avoiding venv/data restart loops
python -m uvicorn main:app --reload \
    --reload-dir . \
    --reload-dir "$root/contracts" \
    --reload-dir "$root/services/riot" \
    --reload-dir "$root/services/llm" \
    --port 8000
