#!/bin/zsh
set -euo pipefail
API="/Users/sunhailiang/hasen-project/FactoryOS/docs/设计/agents-to-system-design/07-工程实现/后端-api"
FE="/Users/sunhailiang/hasen-project/FactoryOS/docs/设计/agents-to-system-design/07-工程实现/前端-web"
LOGDIR="/tmp/arw-restart"
mkdir -p "$LOGDIR"

echo "[ARW] stopping old listeners on 8787 / 5177..."
for port in 8787 5177; do
  pids=$(lsof -nP -tiTCP:$port -sTCP:LISTEN 2>/dev/null || true)
  if [[ -n "${pids:-}" ]]; then
    echo "  kill $port -> $pids"
    kill $pids 2>/dev/null || true
    sleep 1
    pids=$(lsof -nP -tiTCP:$port -sTCP:LISTEN 2>/dev/null || true)
    [[ -n "${pids:-}" ]] && kill -9 $pids 2>/dev/null || true
  fi
done
pkill -f 'uvicorn app.main:app --host 127.0.0.1 --port 8787' 2>/dev/null || true
pkill -f 'vite --host 127.0.0.1 --port 5177' 2>/dev/null || true
sleep 1
echo "[ARW] ports after stop:"
lsof -nP -iTCP:8787 -sTCP:LISTEN 2>/dev/null || echo "  8787 free"
lsof -nP -iTCP:5177 -sTCP:LISTEN 2>/dev/null || echo "  5177 free"

echo "[ARW] starting backend :8787"
cd "$API"
export PYTHONPATH=.
export ARW_PRIOR_ENABLED=1 ARW_PRIOR_LIBRARY=1 ARW_PRIOR_AGENT_SEARCH=1
export ARW_CAPTURE_DRAIN=1 ARW_WEB_REA_ALLOW_WRITES=1 ARW_WEB_REA_DEEP=1
export ARW_WEB_REA_ENABLED=1 ARW_WEB_REA_CDP=http://127.0.0.1:9222
export ARW_WEB_REA_TIERS=L0,L1,L2,L3,L4,L5
export ARW_CAPTURE_DRAIN_MAX_OPS=40 ARW_CAPTURE_DRAIN_BUDGET_SEC=1200
export ARW_CAPTURE_DRAIN_MAX_FAILS=8
unset ARW_PRIOR_SEARCH_FIXTURE || true
nohup .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8787 --reload \
  >"$LOGDIR/api.log" 2>&1 &
echo $! >"$LOGDIR/api.pid"

echo "[ARW] starting frontend :5177"
cd "$FE"
unset npm_config_devdir || true
nohup ./node_modules/.bin/vite --host 127.0.0.1 --port 5177 --clearScreen false \
  >"$LOGDIR/fe.log" 2>&1 &
echo $! >"$LOGDIR/fe.pid"

sleep 3
echo "[ARW] health:"
curl -s -m 3 -o /dev/null -w "  api /docs -> %{http_code}\n" http://127.0.0.1:8787/docs || echo "  api fail"
curl -s -m 3 -o /dev/null -w "  fe  /     -> %{http_code}\n" http://127.0.0.1:5177/ || echo "  fe fail"
echo "[ARW] logs: $LOGDIR/api.log  $LOGDIR/fe.log"
echo "done. you can close this window."
