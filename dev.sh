#!/usr/bin/env bash
# Start the StockLab API and the Vite dev server together.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

cleanup() {
  [[ -n "${API_PID:-}" ]] && kill "$API_PID" 2>/dev/null || true
  [[ -n "${WEB_PID:-}" ]] && kill "$WEB_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "→ starting API on http://127.0.0.1:8000"
(cd backend && uv run stocklab serve) &
API_PID=$!

echo "→ starting UI on http://127.0.0.1:5173"
(cd frontend && npm run dev) &
WEB_PID=$!

wait
