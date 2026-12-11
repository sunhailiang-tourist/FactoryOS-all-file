#!/usr/bin/env bash
# 全量 im-*.mjs 回归；可指定轮数。用法：./scripts/im-full-regression.sh [rounds]
set -euo pipefail
cd "$(dirname "$0")/.."
ROUNDS="${1:-1}"
BIN=./node_modules/.bin/vite-node
SCRIPTS=$(ls scripts/im-*.mjs | grep -v '_tmp' | sort)
COUNT=$(echo "$SCRIPTS" | wc -l | tr -d ' ')
echo "scripts=$COUNT rounds=$ROUNDS"
total_fail=0
r=1
while [ "$r" -le "$ROUNDS" ]; do
  echo "======== ROUND $r/$ROUNDS ========"
  pass=0
  fail=0
  for f in $SCRIPTS; do
    name=$(basename "$f")
    if "$BIN" "$f" >/tmp/im-reg-"$name".out 2>&1; then
      echo "  PASS $name"
      pass=$((pass+1))
    else
      echo "  FAIL $name"
      tail -n 25 /tmp/im-reg-"$name".out
      fail=$((fail+1))
      total_fail=$((total_fail+1))
    fi
  done
  echo "ROUND $r done pass=$pass fail=$fail"
  r=$((r+1))
done
echo "TOTAL_FAIL=$total_fail"
exit "$total_fail"
