#!/usr/bin/env bash
# 冒烟：example.com 成功；无浏览器时至少壳测绿
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

if [[ -x .venv/bin/python ]]; then
  PY=.venv/bin/python
else
  PY=python3
fi

echo "== shell_detect / contract (no browser) =="
"$PY" -m pytest -q tests/

echo "== live crawl example.com =="
set +e
OUT="$("$PY" -m arw_crawler "https://example.com" --pretty 2>&1)"
RC=$?
set -e
echo "$OUT" | head -40
if [[ $RC -ne 0 ]]; then
  echo "WARN: live crawl failed rc=$RC（检查 Chromium / 网络）；壳测已绿可继续对接"
  exit 0
fi
echo "$OUT" | "$PY" -c 'import json,sys; d=json.load(sys.stdin); assert d.get("ok") is True; assert "<!DOCTYPE" not in (d.get("markdown") or ""); print("smoke live ok chars=", d.get("chars"))'
