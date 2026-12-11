#!/usr/bin/env bash
# ARW CI 门禁（P0）：pytest -v + 覆盖率≥80% + 前端 tsc
# 用法：在任意目录执行 bash docs/设计/agents-to-system-design/07-工程实现/scripts/ci.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API="$ROOT/后端-api"
WEB="$ROOT/前端-web"

echo "== ARW CI: backend pytest + coverage =="
cd "$API"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt pytest-cov
export PYTHONPATH=.
# 默认不含 integration（外网库）；CI_FULL=1 时加上
MARK_EXPR='not integration'
if [[ "${CI_FULL:-0}" == "1" ]]; then
  MARK_EXPR=''
fi
if [[ -n "$MARK_EXPR" ]]; then
  pytest -v --tb=short -m "$MARK_EXPR" \
    --cov=app --cov=adapters \
    --cov-report=term-missing:skip-covered \
    --cov-fail-under=80
else
  pytest -v --tb=short \
    --cov=app --cov=adapters \
    --cov-report=term-missing:skip-covered \
    --cov-fail-under=80
fi

echo "== ARW CI: frontend tsc =="
cd "$WEB"
if [[ ! -d node_modules ]]; then
  npm install
fi
npx tsc --noEmit

echo "== ARW CI: playwright (P1) =="
if [[ "${SKIP_PW:-0}" != "1" ]]; then
  # 配置使用 channel=chrome；无系统 Chrome 时再尝试安装浏览器
  if ! command -v google-chrome >/dev/null 2>&1 && [[ ! -d "/Applications/Google Chrome.app" ]]; then
    npx playwright install chromium
  fi
  npm run test:e2e
fi

echo "ARW CI ALL GREEN"
