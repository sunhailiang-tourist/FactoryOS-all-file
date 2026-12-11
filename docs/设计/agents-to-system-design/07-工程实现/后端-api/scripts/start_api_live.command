#!/bin/bash
cd "$(dirname "$0")/.."
export PYTHONPATH=.
export ARW_PRIOR_ENABLED=1
export ARW_PRIOR_LIBRARY=1
export ARW_PRIOR_AGENT_SEARCH=1
unset ARW_PRIOR_SEARCH_FIXTURE
echo "Starting ARW API on :8787 (Ctrl+C to stop)"
exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787 --reload
