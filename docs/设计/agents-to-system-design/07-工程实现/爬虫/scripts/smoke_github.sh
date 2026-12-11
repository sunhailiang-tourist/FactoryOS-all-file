#!/usr/bin/env bash
# 冒烟：arw_github 无网单测绿；可选公开小仓 live（无网/限流仅 WARN）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

if [[ -x .venv/bin/python ]]; then
  PY=.venv/bin/python
else
  PY=python3
fi

echo "== arw_github unit (no network) =="
"$PY" -m pytest -q tests/github/

REPO_URL="${ARW_GITHUB_SMOKE_URL:-https://github.com/octocat/Hello-World}"
OUT="${TMPDIR:-/tmp}/arw_github_smoke_$$"
mkdir -p "$OUT"
trap 'rm -rf "$OUT"' EXIT

echo "== live bundle: $REPO_URL =="
set +e
OUT_JSON="$("$PY" -m arw_github "$REPO_URL" --out "$OUT" 2>&1)"
LIVE_RC=$?
set -e
echo "$OUT_JSON" | head -60
# Also treat ok:false JSON as soft-fail (CLI may still print contract)
LIVE_OK="$("$PY" -c 'import json,sys; d=json.loads(sys.argv[1]); print("1" if d.get("ok") else "0")' "$OUT_JSON" 2>/dev/null || echo 0)"
if [[ "${LIVE_RC}" -ne 0 || "${LIVE_OK}" != "1" ]]; then
  echo "WARN: live github bundle failed rc=${LIVE_RC} (check network / GITHUB_TOKEN / rate limit); unit tests already green"
  exit 0
fi
echo "$OUT_JSON" | "$PY" -c '
import json, sys
d = json.load(sys.stdin)
assert d.get("ok") is True, d
assert d.get("bundle_mode") == "full", d
assert (d.get("zipball") or {}).get("present") is True, d
tree = d.get("tree") or {}
assert int(tree.get("file_count") or 0) >= 1 or (tree.get("root") is not None), d
print("smoke_github live ok owner=", d.get("owner"), "repo=", d.get("repo"), "files=", tree.get("file_count"))
'
