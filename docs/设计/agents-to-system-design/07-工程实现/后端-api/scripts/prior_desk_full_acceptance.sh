#!/usr/bin/env bash
# 先验资料台 · 全量验收脚本（禁抽检）
# 用例真源：../../02-技术架构/架构落地-透视-先验资料台全量验收用例.md
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH=.

if [[ -n "${PRIOR_ACCEPT_PY:-}" && -x "${PRIOR_ACCEPT_PY}" ]]; then
  PY="$PRIOR_ACCEPT_PY"
elif [[ -x /tmp/arw-prior-venv/bin/python ]]; then
  PY=/tmp/arw-prior-venv/bin/python
elif [[ -x "$ROOT/.venv/bin/python" ]]; then
  PY="$ROOT/.venv/bin/python"
else
  echo "FATAL: no python venv; set PRIOR_ACCEPT_PY" >&2
  exit 2
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="${PRIOR_ACCEPT_OUT:-/tmp/arw_prior_desk_accept_${STAMP}}"
mkdir -p "$OUT_DIR"
echo "OUT_DIR=$OUT_DIR"
echo "PY=$PY"

run_batch() {
  local name="$1"
  shift
  local tee_file="$OUT_DIR/${name}.tee.txt"
  set +e
  (
    cd "$ROOT"
    export PYTHONPATH=.
    "$@"
  ) 2>&1 | tee "$tee_file"
  local rc=${PIPESTATUS[0]}
  set -e
  echo "$rc" >"$OUT_DIR/${name}.rc"
  echo "[batch] $name rc=$rc"
  return 0
}

# 00 收集先验相关用例
run_batch "00_collect_prior" \
  "$PY" -m pytest tests/test_prior_library.py tests/test_prior_e2_e6.py tests/test_prior_desk_acceptance_contract.py --collect-only -q

# 01 E1 库 TP
run_batch "01_prior_library_tp" \
  "$PY" -m pytest tests/test_prior_library.py -v --tb=short

# 02 E2/E6 功能
run_batch "02_prior_e2_e6" \
  "$PY" -m pytest tests/test_prior_e2_e6.py -v --tb=short

# 03 落地文档合同验收（硬门禁）
run_batch "03_prior_acceptance_contract" \
  "$PY" -m pytest tests/test_prior_desk_acceptance_contract.py -v --tb=short

# 04 聚焦 §8.4
run_batch "04_focus_section84" \
  "$PY" -m pytest \
    tests/test_capability_units_expand.py \
    tests/test_units_advance_and_r5.py \
    tests/test_unit_evidence_and_m3.py \
    tests/test_r5_code_live.py \
    tests/test_r5_live_execute_bill_query.py \
    tests/test_r5_capability_ct.py \
    tests/test_r5_package_init_local_db.py \
    tests/test_r3_advance_happy.py \
    tests/test_business_flow.py \
    tests/test_web_rea_orchestrate.py \
    -q --tb=line

# 05 GWT
run_batch "05_gwt_smart" \
  "$PY" -m pytest tests/test_full_regression_gwt_smart.py -q --tb=line

# 06 path
run_batch "06_path_scaffold" \
  "$PY" -m pytest tests/test_capability_evidence_path.py -v --tb=short

# 07 静态：源码+实盘全量扫描（非抽检）
run_batch "07_static_contract_scan" \
  "$PY" - <<'PY'
from __future__ import annotations
import json, re, sys
from pathlib import Path

root = Path(".").resolve()
fe = root.parent / "前端-web" / "src" / "modules" / "projects"
ws_cand = root.parent / "工作区-workspace" / "项目组" / "金蝶云星空" / "先验资料数据" / "inbox" / "candidates.json"
search_py = root / "app/features/projects/prior_agent_search.py"
page = fe / "pages" / "PriorDeskPage.tsx"
fx = fe / "prior" / "fixtureData.ts"

findings = []
src = search_py.read_text(encoding="utf-8")
if "API OR openapi OR SDK" in src:
    findings.append({"id": "STATIC-E6-QUERY", "ok": False, "detail": "过宽 GitHub query 仍在源码"})
else:
    findings.append({"id": "STATIC-E6-QUERY", "ok": True})

if not re.search(r"rce|exploit|memshell", src, re.I) or not re.search(
    r"noise|classify|blacklist|黑名单", src, re.I
):
    findings.append({"id": "STATIC-E6-BLACKLIST", "ok": False, "detail": "无攻击向黑名单分类器"})
else:
    findings.append({"id": "STATIC-E6-BLACKLIST", "ok": True})

pt = page.read_text(encoding="utf-8")
if "mockFetchToDoc(previewCand" in pt and "fetch-url" not in pt and "body_excerpt" not in pt:
    findings.append({"id": "STATIC-FE-MOCK-PREVIEW", "ok": False, "detail": "预览硬绑 mockFetchToDoc"})
else:
    findings.append({"id": "STATIC-FE-MOCK-PREVIEW", "ok": True})

if fx.is_file() and "mock 转换" in fx.read_text(encoding="utf-8"):
    findings.append({"id": "STATIC-FE-MOCK-COPY", "ok": True, "detail": "fixture 仍含 mock 文案（来源已定位）"})

if ws_cand.is_file():
    rows = json.loads(ws_cand.read_text(encoding="utf-8"))
    exp = re.compile(r"rce|exploit|poc|memshell|webshell|unserialize", re.I)
    bad = []
    for c in rows:
        if not isinstance(c, dict):
            continue
        blob = f"{c.get('title')} {c.get('summary')} {c.get('url')}"
        if exp.search(blob or "") and c.get("tier") in {"core", "secondary"} and c.get("kind") != "noise":
            bad.append(c.get("title"))
    findings.append({
        "id": "STATIC-DISK-INBOX",
        "ok": len(bad) == 0,
        "detail": f"n={len(rows)} bad={bad}",
        "all_titles": [c.get("title") for c in rows if isinstance(c, dict)],
    })
else:
    findings.append({"id": "STATIC-DISK-INBOX", "ok": True, "detail": "no disk inbox"})

out = {"findings": findings, "ok": all(f.get("ok") for f in findings if f["id"] != "STATIC-FE-MOCK-COPY")}
print(json.dumps(out, ensure_ascii=False, indent=2))
sys.exit(0 if out["ok"] else 1)
PY

# 08 tsc
FE_ROOT="$(cd "$ROOT/../前端-web" && pwd)"
if [[ -d "$FE_ROOT" ]]; then
  run_batch "08_frontend_tsc" bash -lc "cd \"$FE_ROOT\" && npx tsc --noEmit"
else
  echo "SKIP tsc" | tee "$OUT_DIR/08_frontend_tsc.tee.txt"
  echo "0" >"$OUT_DIR/08_frontend_tsc.rc"
fi

# 汇总
"$PY" - << PY
from __future__ import annotations
import json, re
from pathlib import Path

out = Path("$OUT_DIR")
# 合同/功能/聚焦/path/tsc 为验收硬门禁；GWT 记录；静态合同硬门禁
must = {
    "01_prior_library_tp",
    "02_prior_e2_e6",
    "03_prior_acceptance_contract",
    "04_focus_section84",
    "06_path_scaffold",
    "07_static_contract_scan",
    "08_frontend_tsc",
}
record = {"00_collect_prior", "05_gwt_smart"}

def parse(text: str):
    for line in reversed(text.splitlines()):
        if "passed" in line or "failed" in line:
            d = {"passed": 0, "failed": 0, "errors": 0, "line": line.strip()}
            for k in ("passed", "failed", "error", "errors"):
                m = re.search(rf"(\d+)\s+{k}", line)
                if m:
                    key = "errors" if k in ("error", "errors") else k
                    d[key] = int(m.group(1))
            return d
    return {"passed": None, "failed": None, "errors": None, "line": None}

report = {"out_dir": str(out), "batches": {}, "must": sorted(must)}
blocking = []
for name in sorted({*must, *record}):
    rc_p = out / f"{name}.rc"
    tee_p = out / f"{name}.tee.txt"
    rc = int(rc_p.read_text().strip()) if rc_p.exists() else 99
    tee = tee_p.read_text(encoding="utf-8", errors="replace") if tee_p.exists() else ""
    entry = {"rc": rc, "ok": rc == 0, "pytest": parse(tee), "tee": str(tee_p)}
    report["batches"][name] = entry
    if name in must and rc != 0:
        blocking.append(name)

report["blocking_failures"] = blocking
report["acceptance_gate_green"] = len(blocking) == 0
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
summary = [
    f"OUT_DIR={out}",
    f"acceptance_gate_green={report['acceptance_gate_green']}",
    f"blocking_failures={blocking}",
]
for n, e in report["batches"].items():
    summary.append(f"  {n}: rc={e['rc']} {e['pytest'].get('line')}")
(out / "SUMMARY.txt").write_text("\n".join(summary) + "\n", encoding="utf-8")
print("\n".join(summary))
raise SystemExit(0 if report["acceptance_gate_green"] else 1)
PY
