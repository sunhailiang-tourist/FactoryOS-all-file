#!/usr/bin/env bash
# 安装 Crawl4AI + Playwright（本机 Chrome 通道亦可跑，见 fetch.py）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export CRAWL4_AI_BASE_DIRECTORY="${CRAWL4_AI_BASE_DIRECTORY:-$ROOT/.crawl4ai_home}"
mkdir -p "$CRAWL4_AI_BASE_DIRECTORY"

if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  if command -v uv >/dev/null 2>&1; then
    uv venv "$ROOT/.venv"
  else
    python3 -m venv "$ROOT/.venv"
  fi
fi
PY="$ROOT/.venv/bin/python"

if command -v uv >/dev/null 2>&1; then
  uv pip install -r requirements.txt --python "$PY"
  uv pip install pytest --python "$PY"
else
  "$PY" -m pip install -U pip
  "$PY" -m pip install -r requirements.txt pytest
fi

set +e
# Playwright 打包 Chromium 可选（网络慢时可跳过；fetch 会优先用本机 chrome 通道）
"$PY" -m playwright install chromium
set -e
echo "setup ok · PY=$PY · root=$ROOT"
echo "activate: source $ROOT/.venv/bin/activate && export PYTHONPATH=$ROOT"
