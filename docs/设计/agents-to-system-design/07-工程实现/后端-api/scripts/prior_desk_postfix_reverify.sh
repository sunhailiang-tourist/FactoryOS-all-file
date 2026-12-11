#!/usr/bin/env bash
# 先验资料台 · 修复落地后全量复验（禁抽检）
# 用例：../../02-技术架构/架构落地-透视-先验资料台修复落地后全量复验用例.md
# 层 A：prior_desk_deep_acceptance.sh
# 层 B：锁定全文残余 TC-LOCK-*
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
export OUT_DIR="${PRIOR_REVERIFY_OUT:-/tmp/arw_prior_desk_reverify_${STAMP}}"
mkdir -p "$OUT_DIR/probes" "$OUT_DIR/layer_a"
echo "OUT_DIR=$OUT_DIR"
echo "PY=$PY"

# ---------- 层 A：完整深度验收（内含 L1） ----------
set +e
PRIOR_DEEP_OUT="$OUT_DIR/layer_a" bash ./scripts/prior_desk_deep_acceptance.sh \
  >"$OUT_DIR/layer_a.tee.txt" 2>&1
A_RC=$?
set -e
echo "$A_RC" >"$OUT_DIR/layer_a.rc"
if [[ -f "$OUT_DIR/layer_a/report.json" ]]; then
  cp "$OUT_DIR/layer_a/report.json" "$OUT_DIR/layer_a_report.json"
  cp "$OUT_DIR/layer_a/SUMMARY.txt" "$OUT_DIR/layer_a_SUMMARY.txt" 2>/dev/null || true
fi

# ---------- 层 B：锁定全文残余 ----------
"$PY" - <<'PY'
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

out = Path(__import__("os").environ["OUT_DIR"])
root = Path(".").resolve()
fe = root.parent / "前端-web" / "src" / "modules" / "projects"
probes = out / "probes"

page = (fe / "pages" / "PriorDeskPage.tsx").read_text(encoding="utf-8")
api = (fe / "prior" / "priorApi.ts").read_text(encoding="utf-8")
lib = (root / "app/features/projects/prior_library.py").read_text(encoding="utf-8")
search = (root / "app/features/projects/prior_agent_search.py").read_text(encoding="utf-8")
inbox = (root / "app/features/projects/prior_inbox.py").read_text(encoding="utf-8")

findings: list[dict] = []


def add(tid: str, ok: bool, detail: str = ""):
    row = {"id": tid, "ok": bool(ok), "detail": detail}
    findings.append(row)
    (probes / f"{tid}.json").write_text(
        json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


# TC-LOCK-01：FE 对齐默认可批
lock01 = (
    "approvable_ids" in page
    or re.search(r"approvable\s*!==\s*false|approvable\s*===\s*true", page)
    or re.search(r'tier\s*===\s*[\'"]core[\'"]|tier\s*!==\s*[\'"]aux[\'"]', page)
    or (
        "approvable" in page
        and ("toggleSelect" in page)
        and re.search(r"approvable|tier", page[page.find("toggleSelect") : page.find("toggleSelect") + 400])
    )
)
# 更严：入库或勾选路径须挡 aux 默认可批
ingest_guard = bool(
    re.search(
        r"ingestSelected[\s\S]{0,1200}(approvable|tier\s*===\s*[\"']aux[\"']|approvable_ids)",
        page,
    )
    or re.search(
        r"toggleSelect[\s\S]{0,500}(approvable|tier)",
        page,
    )
)
add(
    "TC-LOCK-01",
    ingest_guard or ("approvable_ids" in page and "setSelected" in page),
    "FE 须消费 approvable_ids 或在勾选/入库守卫 aux；"
    f"ingest_guard={ingest_guard} approvable_ids_in_page={'approvable_ids' in page}",
)

# TC-LOCK-02：fetch host vs sources
lock02 = (
    ("SOURCES_REL" in lib or "sources.json" in lib)
    and re.search(r"host|allowlist|白名单|sources", lib, re.I)
    and "fetch_url" in lib
    and bool(
        re.search(
            r"def fetch_url[\s\S]{0,2500}(SOURCES|sources\.json|host)",
            lib,
        )
    )
)
add(
    "TC-LOCK-02",
    lock02,
    "fetch_url 须在有 sources entries 时校验 URL host 匹配",
)

# TC-LOCK-03：官网人点选闸
lock03 = bool(
    re.search(
        r"confirm.?official|official_confirm|待确认.*域|probe.?confirm|官网.*确认",
        page + api + search,
        re.I,
    )
) or (
    "official" in page
    and "confirm" in page
    and re.search(r"official[\s\S]{0,200}confirm|confirm[\s\S]{0,200}official", page, re.I)
)
add(
    "TC-LOCK-03",
    lock03,
    "须有官网域人点选确认闸（非仅 reason 字段写入 inbox）",
)

# TC-LOCK-04：文档改名 UI
lock04 = bool(
    re.search(r"patchPriorDoc\([^)]*name\s*:", page)
    or re.search(r"patchPriorDoc\([\s\S]{0,120}name:", page)
    or ("rename" in page.lower() and "patchPriorDoc" in page)
)
add(
    "TC-LOCK-04",
    lock04,
    "§7.4 文档改名：FE 须 patchPriorDoc 传 name",
)

# TC-LOCK-05：source_missing
lock05 = "source_missing" in (page + lib + inbox) or bool(
    re.search(r"引用|referenced|ct_ref|rules_bounds.*delete", page + lib, re.I)
    and "delete_doc" in lib
    and re.search(r"def delete_doc[\s\S]{0,800}(warn|warning|引用|missing)", lib, re.I)
)
add(
    "TC-LOCK-05",
    lock05,
    "删文档须 source_missing 或等价引用警告",
)

# 层 A
a_report = {}
ap = out / "layer_a_report.json"
if ap.is_file():
    a_report = json.loads(ap.read_text(encoding="utf-8"))
desk_contract_green = bool(a_report.get("deep_gate_green")) and bool(
    a_report.get("acceptance_gate_green")
)
strat = a_report.get("strategy_validation") or {}

blocking_b = [f["id"] for f in findings if not f["ok"]]
locking_full_green = len(blocking_b) == 0
fully = desk_contract_green and locking_full_green

report = {
    "out_dir": str(out),
    "desk_contract_green": desk_contract_green,
    "locking_full_green": locking_full_green,
    "acceptance_fully_green": fully,
    "blocking_failures": (
        list(a_report.get("blocking_failures") or []) + blocking_b
        if not fully
        else []
    ),
    "layer_a_blocking": a_report.get("blocking_failures") or [],
    "layer_b_blocking": blocking_b,
    "strategy_validation": strat,
    "layer_b_findings": findings,
}
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

lines = [
    f"OUT_DIR={out}",
    f"desk_contract_green={desk_contract_green}",
    f"locking_full_green={locking_full_green}",
    f"acceptance_fully_green={fully}",
    f"layer_a_blocking={report['layer_a_blocking']}",
    f"layer_b_blocking={blocking_b}",
    f"strategy_validation={strat}",
    "--- layer B ---",
]
for f in findings:
    lines.append(f"  [{'PASS' if f['ok'] else 'FAIL'}] {f['id']}: {f.get('detail','')}")
(out / "SUMMARY.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
raise SystemExit(0 if fully else 1)
PY
