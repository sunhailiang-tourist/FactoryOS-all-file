#!/usr/bin/env bash
# 先验工作台 · 锁定一步到位验收（禁抽检 · 禁分层挤牙膏）
# 用例真源：../../02-技术架构/架构落地-透视-先验工作台锁定一步到位验收用例.md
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
  echo "FATAL: no python; set PRIOR_ACCEPT_PY" >&2
  exit 2
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
export OUT_DIR="${PRIOR_ONESHOT_OUT:-/tmp/arw_prior_desk_oneshot_${STAMP}}"
mkdir -p "$OUT_DIR/probes" "$OUT_DIR/deep"
echo "OUT_DIR=$OUT_DIR"
echo "PY=$PY"
echo "ONESHOT: running deep package + locking full probes in ONE gate"

# 内嵌整包深度（含 L1 pytest/tsc/static）
set +e
PRIOR_DEEP_OUT="$OUT_DIR/deep" bash ./scripts/prior_desk_deep_acceptance.sh \
  >"$OUT_DIR/deep.tee.txt" 2>&1
DEEP_RC=$?
set -e
echo "$DEEP_RC" >"$OUT_DIR/deep.rc"
cp "$OUT_DIR/deep/report.json" "$OUT_DIR/deep_report.json" 2>/dev/null || true

"$PY" - <<'PY'
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

out = Path(__import__("os").environ["OUT_DIR"])
root = Path(".").resolve()
fe = root.parent / "前端-web" / "src" / "modules" / "projects"
ws = root.parent / "工作区-workspace" / "项目组" / "金蝶云星空" / "先验资料数据"
probes = out / "probes"

sys.path.insert(0, str(root))

page = (fe / "pages" / "PriorDeskPage.tsx").read_text(encoding="utf-8")
api = (fe / "prior" / "priorApi.ts").read_text(encoding="utf-8")
fx = (fe / "prior" / "fixtureData.ts").read_text(encoding="utf-8")
lib = (root / "app/features/projects/prior_library.py").read_text(encoding="utf-8")
inbox = (root / "app/features/projects/prior_inbox.py").read_text(encoding="utf-8")
search = (root / "app/features/projects/prior_agent_search.py").read_text(encoding="utf-8")
consume = (root / "app/features/projects/prior_consume.py").read_text(encoding="utf-8")
config = (root / "app/features/projects/prior_config.py").read_text(encoding="utf-8")
writer = (root / "app/features/projects/prior_writer.py").read_text(encoding="utf-8")
structure = (root / "app/features/projects/prior_structure.py").read_text(encoding="utf-8")
schemas = (root / "app/features/projects/prior_schemas.py").read_text(encoding="utf-8")
rj = (root / "app/features/projects/reverse_jobs.py").read_text(encoding="utf-8")

deep = {}
dp = out / "deep_report.json"
if dp.is_file():
    deep = json.loads(dp.read_text(encoding="utf-8"))
deep_findings = {f["id"]: f for f in (deep.get("findings") or [])}
# batches 在 deep 内嵌的 L1 report（非 deep_report 顶层）
batches = deep.get("batches") or {}
l1p = out / "deep" / "l1_report.json"
if not batches and l1p.is_file():
    l1 = json.loads(l1p.read_text(encoding="utf-8"))
    batches = l1.get("batches") or {}
    if "acceptance_gate_green" not in deep:
        deep["acceptance_gate_green"] = l1.get("acceptance_gate_green")


findings: dict[str, dict] = {}


def add(tid: str, ok: bool, detail: str = "", **extra):
    findings[tid] = {"id": tid, "ok": bool(ok), "detail": detail, **extra}
    (probes / f"{tid}.json").write_text(
        json.dumps(findings[tid], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def from_deep(deep_id: str, on_id: str, detail: str = ""):
    f = deep_findings.get(deep_id)
    if f is None:
        # batch fallback
        add(on_id, False, f"missing deep id {deep_id}")
        return
    add(on_id, bool(f.get("ok")), detail or f.get("detail") or f"←{deep_id}")


def batch_ok(name: str) -> bool:
    return (batches.get(name) or {}).get("rc") == 0


# ----- O0 REG -----
add("ON-REG-FOCUS", batch_ok("04_focus_section84"))
add("ON-REG-PATH", batch_ok("06_path_scaffold"))
add("ON-REG-GWT", batch_ok("05_gwt_smart"))
add("ON-REG-TSC", batch_ok("08_frontend_tsc"))
add("ON-REG-PRIOR-LIB", batch_ok("01_prior_library_tp"))
add("ON-REG-PRIOR-E2E6", batch_ok("02_prior_e2_e6"))
add("ON-REG-PRIOR-CONTRACT", batch_ok("03_prior_acceptance_contract"))

# ----- O1 FLAG/SOFT -----
from_deep("TC-FLAG-01", "ON-FLAG-01")
from_deep("TC-FLAG-02", "ON-FLAG-02")
from_deep("TC-FLAG-03", "ON-FLAG-03")
from_deep("TC-FLAG-04", "ON-FLAG-04")
from_deep("TC-FLAG-05", "ON-FLAG-05")
from_deep("TC-E4-02", "ON-SOFT-01")
add(
    "ON-SOFT-02",
    "try:" in consume
    and "soft_collect_confirmed_for_ct" in consume
    and "JSONDecodeError" in consume,
)
add(
    "ON-SOFT-03",
    ("soft_read_hypotheses_for_r1" in rj and "except" in rj[rj.find("soft_read_hypotheses_for_r1") : rj.find("soft_read_hypotheses_for_r1") + 400])
    or ("soft_fail" in consume and "raise" not in consume.split("soft_read_hypotheses_for_r1")[1].split("def ")[0]),
)

# ----- O2 PATH -----
from_deep("TC-PATH-01", "ON-PATH-01")
from_deep("TC-ROUTE-01", "ON-ROUTE-01")
from_deep("TC-SCAFFOLD-01", "ON-SCAFFOLD-01")
add("ON-WRITER-01", "class PriorWriter" in writer and "def locked" in writer and "write_bytes_atomic" in writer)

# ----- O3 CHANNELS -----
add(
    "ON-CH-01",
    all(x in search for x in ("_search_github", "_search_gitee", "_official_probe", "_openapi_search")),
)
from_deep("TC-E6-04", "ON-CH-02")
add(
    "ON-CH-03",
    "sources" in search.lower()
    and ("默认" in search or "four" in search.lower() or "_search_github" in search)
    and "空" in search or "entries" in search,
)
# refine ON-CH-03: empty sources still searches
add(
    "ON-CH-03",
    "_load_sources" in search
    and "_search_github" in search
    and "run_agent_search" in search,
    "空 sources 仍走四渠道搜",
)
from_deep("TC-E6-02", "ON-CH-04")
from_deep("TC-E6-03", "ON-CH-05")
from_deep("TC-E6-07", "ON-CH-06")
from_deep("TC-E6-08", "ON-CH-07")
from_deep("TC-E6-09", "ON-CH-08")
from_deep("TC-E6-06", "ON-CH-09")
from_deep("TC-E6-10", "ON-CH-10")
from_deep("TC-E6-11", "ON-CH-11")
from_deep("TC-E6-12", "ON-CH-12")
from_deep("TC-E6-05", "ON-CH-13")

# §7.1.5 host match
lock_host = bool(
    re.search(r"def fetch_url[\s\S]{0,3500}(SOURCES_REL|sources\.json|_load_sources|host)", lib)
) and (
    "SOURCES_REL" in lib
    or "_load_sources" in lib
    or ("sources" in lib and "host" in lib and "fetch_url" in lib)
)
# stricter: fetch_url body must reference sources matching
fu = re.search(r"def fetch_url\([\s\S]*?(?=\ndef )", lib)
fu_src = fu.group(0) if fu else ""
add(
    "ON-CH-14",
    bool(re.search(r"SOURCES|sources\.json|entry.*host|host.*match|allow.*host", fu_src, re.I)),
    "§7.1.5 fetch_url 须校验 sources host",
)

# §7.1.6 official confirm gate
add(
    "ON-CH-15",
    bool(
        re.search(
            r"confirm.?official|official_confirm|待确认|probe_confirm|官网.*确认|confirmOfficial",
            page + api + search,
            re.I,
        )
    ),
    "§7.1.6 官网域人点选确认闸",
)

from_deep("TC-E3-02", "ON-CH-16")

# ----- O4 HITL -----
from_deep("TC-FE-03", "ON-HITL-01")
from_deep("TC-FE-04", "ON-HITL-02")
fe01 = deep_findings.get("TC-FE-01", {})
commit_default_false = bool(
    re.search(r"commit_approved\s*:\s*bool\s*=\s*Field\(\s*default=False", schemas)
    or "commit_approved: false" in api
)
add(
    "ON-HITL-03",
    bool(fe01.get("ok")) and commit_default_false,
    "live 预览 fetch-url/body_excerpt + commit_approved 默认 false",
)
from_deep("TC-E2-04", "ON-HITL-04")
add(
    "ON-HITL-05",
    "approvePriorCandidate" in page
    and "bodyOverride" in page
    and "body_override" in schemas,
    "live 入库 approve + 草稿 body_override",
)

ingest_guard = bool(
    re.search(
        r"ingestSelected[\s\S]{0,1500}(approvable_ids|approvable|tier\s*===\s*[\"']aux[\"'])",
        page,
    )
    or re.search(r"toggleSelect[\s\S]{0,600}(approvable|approvable_ids|tier)", page)
    or ("approvable_ids" in page)
)
add(
    "ON-HITL-06",
    ingest_guard,
    "§7.1.4 FE 默认可勾选须对齐 approvable_ids/守卫",
)
from_deep("TC-E3-03", "ON-HITL-07")
# search 入口只 replace_inbox，禁止直调 library.upload
idx = search.find("def run_agent_search")
run_src = search[idx : idx + 4500] if idx >= 0 else ""
add(
    "ON-HITL-08",
    idx >= 0
    and "replace_inbox" in run_src
    and "prior_library.upload" not in run_src
    and "library.upload" not in run_src,
    "search→inbox only（不直 upload library）",
)

# ----- O5 MIME -----
add("ON-MIME-01", "pdf" in lib.lower() and ("拒" in lib or "octet" in lib or "MAX_TEXT" in lib) and "text/markdown" in lib)
add("ON-MIME-02", "MAX_TEXT_BYTES" in lib or "2 * 1024 * 1024" in lib)
add("ON-MIME-03", "30" in lib and ("timeout" in lib.lower() or "TIMEOUT" in lib))
add(
    "ON-MIME-04",
    "fetch_failed" in lib and (batch_ok("01_prior_library_tp") or bool(deep.get("acceptance_gate_green"))),
    "fetch_failed 路径存在 + library TP 包绿",
)
add(
    "ON-MIME-05",
    "commit_approved" in schemas
    and re.search(r"commit_approved[^\n]{0,80}False|default=False", schemas) is not None,
)

# ----- O6 LIB UX -----
from_deep("TC-FE-06", "ON-LIB-01")
add(
    "ON-LIB-02",
    "onDropToFolder" in page
    and ("confirm_non_empty" in api or "confirmNonEmpty" in api or "confirm(" in page)
    and ("_assets" in page or "_assets" in lib),
    "拖拽/非空确认/禁 _assets",
)
from_deep("TC-FE-07", "ON-LIB-03")
add(
    "ON-LIB-04",
    bool(re.search(r"patchPriorDoc\([\s\S]{0,160}?name\s*:", page)),
    "§7.4 文档改名 UI",
)
add(
    "ON-LIB-05",
    "source_missing" in (page + lib + inbox + structure),
    "§7.4 source_missing",
)
from_deep("TC-STATUS-01", "ON-LIB-06")
add(
    "ON-LIB-07",
    "content_sha256" in lib and ("approve" in inbox.lower() or "upload" in lib),
)

# ----- O7 DISK / STRAT -----
from_deep("TC-DISK-01", "ON-DISK-01")
from_deep("TC-DISK-02", "ON-DISK-02")
from_deep("TC-DISK-03", "ON-DISK-03")
for i in range(1, 6):
    from_deep(f"TC-STRAT-0{i}", f"ON-STRAT-0{i}")

# ----- HP 人眼路径（禁 live→mock 回退 · 写死分类上屏）-----
# HP-01：fixture 态不得绿装可入库
add(
    "ON-HP-01",
    "fixture·禁止当真抓" in page or "fixture·不可当真抓" in page,
    "fixture 预览 Chip 须标明禁止当真抓",
)
# HP-02：live 分支禁止 mockBase.body 回退
live_body_ok = bool(
    re.search(
        r"body:\s*liveSearch\s*\?[\s\S]{0,400}livePreviewBody",
        page,
    )
) and not bool(
    re.search(
        r"liveSearch && livePreviewBody != null\s*\?[\s\S]{0,80}livePreviewBody[\s\S]{0,40}:\s*mockBase\.body",
        page,
    )
)
add(
    "ON-HP-02",
    live_body_ok,
    "live 预览不得回退 mockBase.body（禁 mock 转换假正文）",
)
add(
    "ON-HP-03",
    "live · body_excerpt" in page and "fetch_failed" in page and "fetching" in page,
    "live 预览 Chip 枚举含 body_excerpt/fetching/fetch_failed",
)
add(
    "ON-HP-04",
    bool(
        re.search(
            r"kind\s*!==\s*[\"']noise[\"'][\s\S]{0,120}officialPending",
            page,
        )
        or re.search(
            r"officialPending[\s\S]{0,120}kind\s*!==\s*[\"']noise[\"']",
            page,
        )
    ),
    "可入库公式须同时排除 noise 与 officialPending",
)
add(
    "ON-HP-05",
    "officialPending" in page and ("确认官网" in page or "confirmOfficial" in page),
    "官网待确认上屏 + 确认官网入口",
)
add(
    "ON-HP-06",
    ("showNoise" in page or "显示噪声" in page)
    and ("showAux" in page or "显示辅助" in page),
    "价值优先：aux/噪声默认折叠可展开",
)
# HP-07：金蝶盘官网探测须 official_pending
disk_official_ok = True
disk_detail = "no candidates"
cands_path = ws / "inbox" / "candidates.json"
if cands_path.is_file():
    try:
        cands = json.loads(cands_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        cands = []
        disk_detail = str(exc)
    else:
        of_pending = [
            c
            for c in cands
            if isinstance(c, dict)
            and c.get("channel") == "official"
            and c.get("status", "pending") == "pending"
        ]
        disk_official_ok = all(
            c.get("official_pending") and c.get("approvable") is False for c in of_pending
        ) if of_pending else True
        disk_detail = f"official_pending_rows={len(of_pending)}"
add("ON-HP-07", disk_official_ok, f"脏盘官网探测闸 · {disk_detail}")
add(
    "ON-HP-08",
    "repair_legacy_official_pending" in inbox or "official_pending" in inbox,
    "inbox 具备官网 pending 兼容/字段",
)
# HP-09：五缺口关键项字面仍在（详细由既有 ON-CH-14/15 等覆盖）
add(
    "ON-HP-09",
    findings["ON-CH-14"]["ok"]
    and findings["ON-CH-15"]["ok"]
    and findings["ON-HITL-06"]["ok"]
    and findings["ON-LIB-04"]["ok"]
    and findings["ON-LIB-05"]["ok"],
    "五缺口 ON-CH-14/15·HITL-06·LIB-04/05 不回退",
)

# ----- oneshot gate -----
ordered = sorted(findings.values(), key=lambda x: x["id"])
blocking = [f["id"] for f in ordered if not f["ok"]]
# also require deep green
deep_green = bool(deep.get("deep_gate_green")) and bool(deep.get("acceptance_gate_green"))
if not deep_green:
    for b in deep.get("blocking_failures") or ["deep_package"]:
        bid = f"ON-DEEP-PKG:{b}"
        if bid not in findings:
            add(bid, False, "deep package blocking")
            blocking.append(bid)

oneshot = len(blocking) == 0 and deep_green
report = {
    "out_dir": str(out),
    "oneshot_gate_green": oneshot,
    "deep_gate_green": deep_green,
    "blocking_failures": blocking,
    "pass_count": sum(1 for f in ordered if f["ok"]),
    "fail_count": len(blocking),
    "total": len(ordered),
    "oos": ["OOS-01", "OOS-02", "OOS-03", "OOS-04"],
    "findings": ordered,
    "strategy_validation": {
        f"ON-STRAT-0{i}": findings.get(f"ON-STRAT-0{i}", {}).get("ok") for i in range(1, 6)
    },
}
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

lines = [
    f"OUT_DIR={out}",
    f"oneshot_gate_green={oneshot}",
    f"deep_gate_green={deep_green}",
    f"pass={report['pass_count']}/{report['total']}",
    f"blocking_failures={blocking}",
    f"strategy_validation={report['strategy_validation']}",
    f"oos={report['oos']}",
    "--- ALL FINDINGS (complete, no sampling) ---",
]
for f in ordered:
    lines.append(f"  [{'PASS' if f['ok'] else 'FAIL'}] {f['id']}: {f.get('detail','')}")
(out / "SUMMARY.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
raise SystemExit(0 if oneshot else 1)
PY
