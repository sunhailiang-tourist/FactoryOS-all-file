#!/usr/bin/env bash
# 作用：检查本机 REA（rea-agents）技术就绪项；不修改 Cursor/MCP 配置。
# 依据：REA 官方要求 Node 22.19+/24.11+/26+；Websites 需 Chrome 系浏览器。
set -euo pipefail

ok=0
warn=0
fail=0

say() { printf '%s\n' "$*"; }
pass() { say "[PASS] $*"; ok=$((ok + 1)); }
warn() { say "[WARN] $*"; warn=$((warn + 1)); }
fail() { say "[FAIL] $*"; fail=$((fail + 1)); }

say "=== REA readiness (tech only) ==="

# Node
if command -v node >/dev/null 2>&1; then
  ver="$(node -v | sed 's/^v//')"
  major="${ver%%.*}"
  minor="$(echo "$ver" | cut -d. -f2)"
  if [[ "$major" -eq 22 && "$minor" -ge 19 ]] || [[ "$major" -eq 24 && "$minor" -ge 11 ]] || [[ "$major" -ge 26 ]]; then
    pass "Node.js $ver (REA supported band)"
  elif [[ "$major" -eq 23 || "$major" -eq 25 ]]; then
    fail "Node.js $ver unsupported by REA (23/25 excluded)"
  else
    warn "Node.js $ver — check REA docs (need 22.19+ / 24.11+ / 26+)"
  fi
else
  fail "node not found"
fi

if command -v npm >/dev/null 2>&1; then
  pass "npm $(npm -v)"
else
  fail "npm not found"
fi

# Chrome family (macOS + common paths)
chrome_ok=0
if [[ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]]; then
  pass "Google Chrome.app present"
  chrome_ok=1
elif command -v google-chrome >/dev/null 2>&1 || command -v chromium >/dev/null 2>&1; then
  pass "chrome/chromium on PATH"
  chrome_ok=1
else
  warn "Chrome-family browser not detected (REA Websites target needs it)"
fi

# rea CLI / npx package
if command -v rea >/dev/null 2>&1; then
  pass "rea CLI on PATH: $(command -v rea)"
  if rea doctor --json >/tmp/rea-doctor.json 2>/dev/null; then
    pass "rea doctor exited 0 (see /tmp/rea-doctor.json)"
  else
    warn "rea doctor failed or not fully configured — run setup after approval"
  fi
else
  warn "rea CLI not installed globally — use: npx rea-agents@latest (after you approve MCP setup)"
fi

# Evidence dirs
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
for d in "05-证据与试金石/REA主粮/har" "05-证据与试金石/REA主粮/js_app"; do
  if [[ -d "$ROOT/$d" ]]; then
    pass "dir exists: $d"
  else
    warn "missing dir: $d (scaffold should create it)"
  fi
done

# .env presence (no secret print)
if [[ -f "$ROOT/.env" ]]; then
  pass ".env present (secrets not printed)"
  if grep -q '^WEB_URL=' "$ROOT/.env" 2>/dev/null || grep -q '^web_url=' "$ROOT/.env" 2>/dev/null; then
    pass "WEB_URL / web_url key found in .env"
  else
    warn ".env missing WEB_URL/web_url"
  fi
else
  warn "no .env — copy .env.example"
fi

say "=== summary: pass=$ok warn=$warn fail=$fail ==="
say "Non-tech still required: legal auth, MCP setup approval, business chain, HAR from real clicks, golden samples."
if [[ "$fail" -gt 0 ]]; then
  exit 1
fi
exit 0
