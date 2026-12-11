#!/bin/bash
# 在 Terminal.app 中运行（绕过 Cursor seatbelt）：杀僵死进程并重启 :8787/:5177
set -euo pipefail
cd "$(dirname "$0")/.."
WEB="$(cd ../前端-web && pwd)"

echo "[1/3] kill listeners 8787/5177/8788/5178/5179"
for port in 8787 5177 8788 5178 5179; do
  pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
  if [[ -n "${pids}" ]]; then
    echo "  :$port -> $pids"
    kill -9 $pids 2>/dev/null || true
  fi
done
pkill -9 -f 'uvicorn app.main:app' 2>/dev/null || true
pkill -9 -f 'vite' 2>/dev/null || true
sleep 1

echo "[2/3] start API :8787"
export PYTHONPATH=.
export ARW_PRIOR_ENABLED=1
export ARW_PRIOR_LIBRARY=1
export ARW_PRIOR_AGENT_SEARCH=1
unset ARW_PRIOR_SEARCH_FIXTURE || true
nohup .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787 --reload \
  >/tmp/arw-api.log 2>&1 &

echo "[3/3] start Web :5177"
cd "$WEB"
# 恢复代理到 8787（正式配置）
nohup npm run dev -- --host 127.0.0.1 --port 5177 \
  >/tmp/arw-web.log 2>&1 &

sleep 3
echo "=== health ==="
curl -sS --max-time 5 http://127.0.0.1:8787/health || true
echo
curl -sS --max-time 5 -o /dev/null -w "web:%{http_code}\n" http://127.0.0.1:5177/ || true
echo "logs: /tmp/arw-api.log /tmp/arw-web.log"
echo "DONE — 用 http://127.0.0.1:5177/"
read -r -p "按回车关闭…" _
