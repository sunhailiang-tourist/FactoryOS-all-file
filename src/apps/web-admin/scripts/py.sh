#!/usr/bin/env bash
# 解析 web-admin 脚本用 Python（umbrella .venv 优先 · standalone 须已 pip install -r scripts/requirements.txt）
# 未 export FACTORYOS_ROOT 时向上查找 mode: umbrella 的 devkit.manifest.yaml（与 activate.sh 一致）
set -euo pipefail
APP_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [ -z "${FACTORYOS_ROOT:-}" ]; then
  dir="$APP_ROOT"
  while [ "$dir" != "/" ]; do
    if [ -f "$dir/devkit.manifest.yaml" ] \
      && grep -q 'mode: umbrella' "$dir/devkit.manifest.yaml" 2>/dev/null; then
      export FACTORYOS_ROOT="$dir"
      break
    fi
    dir="$(dirname "$dir")"
  done
fi
if [ -n "${FACTORYOS_ROOT:-}" ] && [ -x "$FACTORYOS_ROOT/.venv/bin/python" ]; then
  exec "$FACTORYOS_ROOT/.venv/bin/python" "$@"
fi
if [ -x "$APP_ROOT/.venv/bin/python" ]; then
  exec "$APP_ROOT/.venv/bin/python" "$@"
fi
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$@"
fi
exec python "$@"
