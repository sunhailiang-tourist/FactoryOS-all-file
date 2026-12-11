#!/usr/bin/env bash
# 本机真体验：先验旗开 + 关 SEARCH_FIXTURE；持久跑在 :8787
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH=.
export ARW_PRIOR_ENABLED=1
export ARW_PRIOR_LIBRARY=1
export ARW_PRIOR_AGENT_SEARCH=1
unset ARW_PRIOR_SEARCH_FIXTURE || true

if lsof -nP -iTCP:8787 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "8787 already listening:"
  lsof -nP -iTCP:8787 -sTCP:LISTEN
  exit 0
fi

exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787 --reload
