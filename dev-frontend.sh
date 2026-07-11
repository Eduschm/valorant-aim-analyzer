#!/usr/bin/env bash
# Development startup script — Frontend (Linux/Mac)
set -e
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$root/frontend"

# Clear stale Next.js cache (prevents old pages showing up)
if [ -d ".next" ]; then
    rm -rf ".next"
    echo "Cleared .next cache"
fi

echo "Starting frontend on http://localhost:3000 ..."
npm run dev
