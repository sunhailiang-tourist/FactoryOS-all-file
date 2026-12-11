#!/usr/bin/env bash
# 先验资料数据落地前 · 现网全量回归脚本（禁抽检）
# 作用：按固定批次跑完后端全部 pytest 节点 + 前端 tsc；落盘 JSON/tee，供对照不破坏。
# 真源用例文档：../../02-技术架构/架构落地-透视-先验落地前全量功能测试用例.md
# 用法：在 后端-api 目录执行：
#   ./scripts/prior_preflight_full_regression.sh
# 或：
#   bash scripts/prior_preflight_full_regression.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH=.
PY="${ROOT}/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "FATAL: missing venv python at $PY" >&2
  exit 2
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="${PRIOR_PREFLIGHT_OUT:-/tmp/arw_prior_preflight_${STAMP}}"
mkdir -p "$OUT_DIR"
REPORT_JSON="$OUT_DIR/report.json"
SUMMARY_TXT="$OUT_DIR/SUMMARY.txt"

echo "OUT_DIR=$OUT_DIR"
echo "ROOT=$ROOT"

run_batch() {
  local name="$1"
  shift
  local tee_file="$OUT_DIR/${name}.tee.txt"
  local rc_file="$OUT_DIR/${name}.rc"
  set +e
  (
    cd "$ROOT"
    export PYTHONPATH=.
    "$@"
  ) 2>&1 | tee "$tee_file"
  local rc=${PIPESTATUS[0]}
  set -e
  echo "$rc" >"$rc_file"
  echo "[batch] $name rc=$rc -> $tee_file"
  return 0
}

# ---------- 0) 机器清单：全量 collect（114）----------
run_batch "00_collect_all" \
  "$PY" -m pytest tests/ --collect-only -q

# ---------- 1) 锁定 §8.4 聚焦批（历史/现网门禁 46）----------
run_batch "01_focus_section84" \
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

# ---------- 2) 锁定 §8.4 核心批（同 ignore 集；现网基线 ≥95）----------
run_batch "02_core_section84" \
  "$PY" -m pytest tests/ \
    --ignore=tests/test_integration_live_gold.py \
    --ignore=tests/test_full_regression_gwt_smart.py \
    --ignore=tests/test_landed_chain.py \
    --ignore=tests/test_projects_v1_hitl.py \
    -q --tb=line

# ---------- 3) §8.4 排除文件 · 各自整文件全跑（不得漏文件）----------
run_batch "03_projects_v1_hitl" \
  "$PY" -m pytest tests/test_projects_v1_hitl.py -q --tb=line

run_batch "04_landed_chain" \
  "$PY" -m pytest tests/test_landed_chain.py -q --tb=line

run_batch "05_full_regression_gwt_smart" \
  "$PY" -m pytest tests/test_full_regression_gwt_smart.py -q --tb=line

run_batch "06_integration_live_gold" \
  "$PY" -m pytest tests/test_integration_live_gold.py -q --tb=line

# ---------- 4) 路径/脚手架专项（先验落盘直接相邻）----------
run_batch "07_path_scaffold" \
  "$PY" -m pytest tests/test_capability_evidence_path.py -v --tb=short

# ---------- 5) Web-REA 软依赖专项（先验旁路范式样板）----------
run_batch "08_web_rea_soft" \
  "$PY" -m pytest tests/test_web_rea_orchestrate.py -v --tb=short

# ---------- 6) 前端类型门（PriorDesk 已锁 UI；禁回归破编译）----------
FE_ROOT="$(cd "$ROOT/../前端-web" && pwd)"
if [[ -d "$FE_ROOT" ]]; then
  run_batch "09_frontend_tsc" \
    bash -lc "cd \"$FE_ROOT\" && npx tsc --noEmit"
else
  echo "SKIP frontend: $FE_ROOT missing" | tee "$OUT_DIR/09_frontend_tsc.tee.txt"
  echo "0" >"$OUT_DIR/09_frontend_tsc.rc"
fi

# ---------- 7) 汇总 report.json ----------
"$PY" - << PY
from __future__ import annotations
import json, re
from pathlib import Path

out = Path("$OUT_DIR")
batches = [
    "00_collect_all",
    "01_focus_section84",
    "02_core_section84",
    "03_projects_v1_hitl",
    "04_landed_chain",
    "05_full_regression_gwt_smart",
    "06_integration_live_gold",
    "07_path_scaffold",
    "08_web_rea_soft",
    "09_frontend_tsc",
]
# §8.4 门禁批次：必须绿
gate_must_pass = {"01_focus_section84", "02_core_section84", "07_path_scaffold", "08_web_rea_soft", "09_frontend_tsc"}
# 历史易挂/环境依赖：记录但不作为先验前阻断（仍全量执行）
gate_record_only = {"03_projects_v1_hitl", "04_landed_chain", "05_full_regression_gwt_smart", "06_integration_live_gold"}

def parse_pytest_summary(text: str) -> dict:
    m = re.search(r"(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) failed)?(?:, (\d+) error)?", text)
    # also forms like "2 failed, 3 passed"
    m2 = re.search(
        r"(?:(\d+) failed, )?(?:(\d+) passed)(?:, (\d+) skipped)?(?:, (\d+) error)?|(?:(\d+) passed)(?:, (\d+) skipped)?(?:, (\d+) failed)?",
        text[text.rfind("=") if text.rfind("=") >= 0 else 0 :],
    )
    passed = failed = skipped = errors = None
    # take last non-empty summary-looking line
    for line in reversed(text.splitlines()):
        if "passed" in line or "failed" in line or "error" in line:
            nums = {k: 0 for k in ("passed", "failed", "skipped", "error", "errors")}
            for kind in ("passed", "failed", "skipped", "error", "errors"):
                mm = re.search(rf"(\d+)\s+{kind}", line)
                if mm:
                    key = "error" if kind == "errors" else kind
                    nums[key if key != "errors" else "error"] = int(mm.group(1))
            if any(nums[k] for k in ("passed", "failed", "skipped", "error")):
                return {
                    "passed": nums["passed"],
                    "failed": nums["failed"],
                    "skipped": nums["skipped"],
                    "errors": nums["error"],
                    "summary_line": line.strip(),
                }
    return {"passed": None, "failed": None, "skipped": None, "errors": None, "summary_line": None}

report = {"out_dir": str(out), "batches": {}, "gate_must_pass": sorted(gate_must_pass), "gate_record_only": sorted(gate_record_only)}
blocking_fail = []
for name in batches:
    rc_p = out / f"{name}.rc"
    tee_p = out / f"{name}.tee.txt"
    rc = int(rc_p.read_text().strip()) if rc_p.exists() else 99
    tee = tee_p.read_text(encoding="utf-8", errors="replace") if tee_p.exists() else ""
    summary = parse_pytest_summary(tee) if name != "09_frontend_tsc" else {
        "passed": None, "failed": None, "skipped": None, "errors": None,
        "summary_line": tee.strip().splitlines()[-1] if tee.strip() else "",
    }
    entry = {"rc": rc, "ok": rc == 0, "pytest": summary, "tee": str(tee_p)}
    report["batches"][name] = entry
    if name in gate_must_pass and rc != 0:
        blocking_fail.append(name)

report["blocking_failures"] = blocking_fail
report["preflight_gate_green"] = len(blocking_fail) == 0
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

lines = [
    f"OUT_DIR={out}",
    f"preflight_gate_green={report['preflight_gate_green']}",
    f"blocking_failures={blocking_fail}",
    "",
]
for name, e in report["batches"].items():
    role = "MUST" if name in gate_must_pass else ("RECORD" if name in gate_record_only else "INFO")
    sl = (e.get("pytest") or {}).get("summary_line") or ""
    lines.append(f"[{role}] {name}: rc={e['rc']} ok={e['ok']} {sl}")
(out / "SUMMARY.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
if blocking_fail:
    raise SystemExit(1)
PY

echo "DONE report=$REPORT_JSON"
