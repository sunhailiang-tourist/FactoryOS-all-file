#!/usr/bin/env bash
# 先验资料台 · 修复后全量深度验收（禁抽检）
# 用例真源：../../02-技术架构/架构落地-透视-先验资料台修复后全量深度验收用例.md
# L1：复用 prior_desk_full_acceptance.sh
# L2：本脚本 probes 对每一 TC-* 落盘证据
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
export OUT_DIR="${PRIOR_DEEP_OUT:-/tmp/arw_prior_desk_deep_${STAMP}}"
mkdir -p "$OUT_DIR/probes" "$OUT_DIR/l1"
echo "OUT_DIR=$OUT_DIR"
echo "PY=$PY"

# ---------- L1：既有全量合同脚本 ----------
set +e
PRIOR_ACCEPT_OUT="$OUT_DIR/l1" bash ./scripts/prior_desk_full_acceptance.sh \
  >"$OUT_DIR/l1_acceptance.tee.txt" 2>&1
L1_RC=$?
set -e
echo "$L1_RC" >"$OUT_DIR/l1.rc"
if [[ -f "$OUT_DIR/l1/report.json" ]]; then
  cp "$OUT_DIR/l1/report.json" "$OUT_DIR/l1_report.json"
  cp "$OUT_DIR/l1/SUMMARY.txt" "$OUT_DIR/l1_SUMMARY.txt" 2>/dev/null || true
fi

# ---------- L2：深度探针（全量 TC） ----------
"$PY" - <<'PY'
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

out = Path(__import__("os").environ["OUT_DIR"])
root = Path(".").resolve()
fe = root.parent / "前端-web" / "src" / "modules" / "projects"
ws = root.parent / "工作区-workspace" / "项目组" / "金蝶云星空" / "先验资料数据"
probes_dir = out / "probes"

sys.path.insert(0, str(root))

findings: list[dict] = []


def add(tid: str, ok: bool, detail: str = "", **extra):
    row = {"id": tid, "ok": bool(ok), "detail": detail, **extra}
    findings.append(row)
    (probes_dir / f"{tid}.json").write_text(
        json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


# ---- 读文件 ----
search_py = (root / "app/features/projects/prior_agent_search.py").read_text(encoding="utf-8")
inbox_py = (root / "app/features/projects/prior_inbox.py").read_text(encoding="utf-8")
lib_py = (root / "app/features/projects/prior_library.py").read_text(encoding="utf-8")
consume_py = (root / "app/features/projects/prior_consume.py").read_text(encoding="utf-8")
structure_py = (root / "app/features/projects/prior_structure.py").read_text(encoding="utf-8")
config_py = (root / "app/features/projects/prior_config.py").read_text(encoding="utf-8")
page = (fe / "pages" / "PriorDeskPage.tsx").read_text(encoding="utf-8")
api_ts = (fe / "prior" / "priorApi.ts").read_text(encoding="utf-8")
fx = (fe / "prior" / "fixtureData.ts").read_text(encoding="utf-8")

# TC-FLAG-05
add(
    "TC-FLAG-05",
    "ARW_PRIOR_CT_INJECT" in config_py and "is_prior_ct_inject_enabled" in config_py,
    "ct_inject 旗符号存在",
)

# TC-ROUTE-01 OpenAPI methods
from app.main import app  # noqa: E402

schema = app.openapi()
paths = schema.get("paths") or {}
need_ops = {
    ("get", "/api/v1/projects/{project_id}/prior/status"),
    ("get", "/api/v1/projects/{project_id}/prior/library"),
    ("get", "/api/v1/projects/{project_id}/prior/docs/{doc_id}"),
    ("patch", "/api/v1/projects/{project_id}/prior/docs/{doc_id}"),
    ("delete", "/api/v1/projects/{project_id}/prior/docs/{doc_id}"),
    ("post", "/api/v1/projects/{project_id}/prior/upload"),
    ("post", "/api/v1/projects/{project_id}/prior/folders"),
    ("delete", "/api/v1/projects/{project_id}/prior/folders/{folder_id}"),
    ("post", "/api/v1/projects/{project_id}/prior/fetch-url"),
    ("post", "/api/v1/projects/{project_id}/prior/search"),
    ("get", "/api/v1/projects/{project_id}/prior/inbox"),
    ("post", "/api/v1/projects/{project_id}/prior/inbox/{candidate_id}/approve"),
    ("post", "/api/v1/projects/{project_id}/prior/inbox/{candidate_id}/reject"),
    ("post", "/api/v1/projects/{project_id}/prior/structure/dry-run"),
    ("post", "/api/v1/projects/{project_id}/prior/structure/apply"),
    ("post", "/api/v1/projects/{project_id}/prior/dispatch"),
    ("post", "/api/v1/projects/{project_id}/prior/hypotheses/{hypothesis_id}/promote"),
}
missing_ops = []
for method, p in sorted(need_ops):
    item = paths.get(p) or {}
    if method not in {k.lower() for k in item}:
        missing_ops.append(f"{method.upper()} {p}")
add("TC-ROUTE-01", len(missing_ops) == 0, f"missing={missing_ops}", path_count=len(paths), need=len(need_ops))

# TC-E6 classify matrix
from app.features.projects.prior_agent_search import classify_candidate  # noqa: E402
from app.features.projects.prior_inbox import normalize_candidate  # noqa: E402

rce = classify_candidate(
    {
        "title": "Sweelg/Kingdee-erp-Unserialize-RCE",
        "url": "https://github.com/Sweelg/Kingdee-erp-Unserialize-RCE",
        "summary": "POC&&EXP",
        "channel": "github",
        "kind": "sdk",
        "tier": "secondary",
    }
)
add(
    "TC-E6-02",
    rce is not None and rce.get("kind") == "noise" and rce.get("approvable") is False,
    f"rce={rce}",
)

mem = normalize_candidate(
    {
        "id": "bad",
        "title": "bcvgh/Kingdee_erp_MemShell",
        "url": "https://github.com/bcvgh/Kingdee_erp_MemShell",
        "kind": "sdk",
        "tier": "secondary",
        "channel": "github",
        "summary": "memshell",
    }
)
add(
    "TC-E6-03",
    mem is None or mem.get("kind") == "noise" or mem.get("approvable") is False,
    f"mem={mem}",
)

personal = classify_candidate(
    {
        "title": "yrzs/k3cloud",
        "url": "https://github.com/yrzs/k3cloud",
        "summary": "golang api SDK",
        "channel": "github",
        "kind": "sdk",
    }
)
add(
    "TC-E6-07",
    personal is not None
    and personal.get("tier") == "aux"
    and personal.get("approvable") is False,
    f"personal={personal}",
)

official_sdk = classify_candidate(
    {
        "title": "kingdee/k3cloud-webapi-sdk",
        "url": "https://github.com/kingdee/k3cloud-webapi-sdk",
        "summary": "official sdk sample",
        "channel": "github",
        "kind": "sdk",
    }
)
add(
    "TC-E6-08",
    official_sdk is not None
    and official_sdk.get("tier") == "secondary"
    and official_sdk.get("approvable") is True,
    f"official_sdk={official_sdk}",
)

core_ch = classify_candidate(
    {
        "title": "开放平台",
        "url": "https://open.kingdee.com/",
        "summary": "hint",
        "channel": "official",
        "kind": "api_doc",
    }
)
add(
    "TC-E6-09",
    core_ch is not None and core_ch.get("tier") == "core",
    f"core_ch={core_ch}",
)

add(
    "TC-E6-01",
    bool(re.search(r"rce|exploit|memshell", search_py, re.I))
    and "classify_candidate" in search_py,
)
add("TC-E6-04", "API OR openapi OR SDK" not in search_py)
add(
    "TC-E6-05",
    not re.search(
        r"_search_github\(f?\"\{keyword\} openapi\"\).{0,80}tier.*=.*[\"']core[\"']",
        search_py,
        re.S,
    ),
)

# TC-E6-10 sort order in replace_inbox
add(
    "TC-E6-10",
    "core" in inbox_py
    and "secondary" in inbox_py
    and ("sort" in inbox_py or "tier_rank" in inbox_py or '["core"' in inbox_py or "'core'" in inbox_py),
    "replace_inbox 须按 core→secondary→aux 排序",
)

# TC-E6-11 forum
add(
    "TC-E6-11",
    "forum_aux_not_auto_ingested" in search_py
    and "include_forum_aux" in search_py
    and "_search_forum" not in search_py,
    "论坛仅 reason、无搜索入库（符合禁止自动可批）",
)

# TC-E6-12 approvable_ids 不得默认含 aux（§7.1.4）
# 行为探针：写入一条 pending aux 候选，list_inbox 的 approvable_ids 不得含它
# （无 DB 时用源码语义：必须显式过滤 tier!=aux 或 c.get("approvable")）
approvable_block = ""
m = re.search(r'"approvable_ids"\s*:\s*\[([\s\S]{0,800})\]', inbox_py)
if m:
    approvable_block = m.group(1)
excludes_aux = (
    'c.get("approvable")' in approvable_block
    or "c.get('approvable')" in approvable_block
    or 'in {"core", "secondary"}' in approvable_block
    or "in {'core', 'secondary'}" in approvable_block
    or '!= "aux"' in approvable_block
    or "!= 'aux'" in approvable_block
)
# 反例：用含 aux 的 _VALID_TIERS 且未读 approvable 字段 → 失败
if "_VALID_TIERS" in approvable_block and 'c.get("approvable")' not in approvable_block:
    excludes_aux = False
add(
    "TC-E6-12",
    excludes_aux,
    f"approvable_ids 须排除 aux 默认可批；片段={approvable_block[:320]!r}",
)

# TC-E2-03 noise approve 防护
add("TC-E2-03", "noise" in inbox_py and "approve_candidate" in inbox_py)

# TC-E2-04 FE reject
add(
    "TC-E2-04",
    "rejectPriorCandidate" in page,
    "PriorDeskPage 须使用 rejectPriorCandidate（§7.2 REJECT）",
)

# TC-E3-02 aux skipped in extract
add(
    "TC-E3-02",
    "skipped_non_core_secondary" in structure_py or "aux" in structure_py,
    "structure 抽取跳过非 core/secondary",
)

# TC-E3-03 FE steps：只看 PRIOR_STEPS 数组字面（类型联合可含未挂载 id）
m_steps = re.search(r"export const PRIOR_STEPS[^=]*=\s*(\[[\s\S]*?\]);", fx)
steps_body = m_steps.group(1) if m_steps else ""
steps_ok = bool(steps_body) and all(
    f'id: "{x}"' not in steps_body for x in ("structure", "dispatch", "promote")
) and 'id: "inbox"' in steps_body and 'id: "library"' in steps_body
add(
    "TC-E3-03",
    steps_ok,
    f"PRIOR_STEPS 数组不得挂 structure/dispatch/promote；body={steps_body[:160]!r}",
)

# TC-E4-02 soft_read try/except
fn_src = ""
m2 = re.search(
    r"def soft_read_hypotheses_for_r1\([\s\S]*?(?=\ndef |\Z)", consume_py
)
if m2:
    fn_src = m2.group(0)
has_try = "try:" in fn_src and ("JSONDecodeError" in fn_src or "Exception" in fn_src)
add(
    "TC-E4-02",
    has_try,
    "soft_read_hypotheses_for_r1 须吞坏 JSON；当前无 try 包 json.loads 则失败",
)

# TC-E5-01
add(
    "TC-E5-01",
    "is_prior_ct_inject_enabled" in consume_py and "merge_confirmed_into_ct_draft" in consume_py,
)

# status 空 folders（文档缺口探针 · 记入深度，非 L1）
status_empty = re.search(
    r'return \{\s*"enabled": True[\s\S]{0,200}"folders": \[\],\s*"docs": \[\]',
    lib_py,
) is not None
add(
    "TC-STATUS-01",
    not status_empty,
    "status 开旗应返回真实 folders/docs 或明确不返回并文档化；现硬编码空数组=缺口",
)

# FE probes
add(
    "TC-FE-01",
    "fetchPriorUrlPreview" in page and "body_excerpt" in page,
)
add("TC-FE-02", "mock 转换" in fx and "游泳池" in fx)
add(
    "TC-FE-03",
    "keywordEmpty" in page and ("disabled={keywordEmpty" in page or "disabled={keywordEmpty}" in page),
)
add(
    "TC-FE-04",
    "patchJson(`/api/v1/projects/${projectId}`" not in page
    and 'patchJson("/api/v1/projects/' not in page,
    "无 PATCH /api/v1/projects/:id（确认关键词不改 system_label）",
)
add("TC-FE-05", "approvePriorCandidate" in page and "runPriorSearch" in page)

# TC-FE-06: createFolder 须挂到 Library UI（props 或 onClick）
create_folder_uses = len(re.findall(r"\bcreateFolder\b", page))
fe06_mounted = (
    create_folder_uses >= 2
    and (
        "onClick={createFolder" in page
        or "onClick={() => createFolder" in page
        or "onCreateFolder={createFolder" in page
        or "createFolder()" in page
    )
    and ("新建文件夹" in page or "onCreateFolder" in page)
)
add(
    "TC-FE-06",
    fe06_mounted,
    f"createFolder 出现次数={create_folder_uses}；§7.4 须 UI 挂载",
)

# TC-FE-07 saveDocBody
save_block = ""
m3 = re.search(r"const saveDocBody[\s\S]{0,500}", page)
if m3:
    save_block = m3.group(0)
add(
    "TC-FE-07",
    "未真写盘" not in save_block and ("uploadPriorFile" in save_block or "patchPriorDoc" in save_block or "putJson" in save_block),
    f"live 库内保存仍 mock；片段含「未真写盘」={('未真写盘' in save_block)}",
)

# TC-FE-08 draft → approve
# approvePriorCandidate call site should pass body/draft somehow
approve_sites = re.findall(r"approvePriorCandidate\([^)]*\)", page)
draft_to_approve = any(
    "draft" in s or "body" in s or "candidateDrafts" in s for s in approve_sites
) or (
    "approvePriorCandidate" in page
    and re.search(
        r"candidateDrafts[\s\S]{0,200}approvePriorCandidate|approvePriorCandidate[\s\S]{0,200}candidateDrafts",
        page,
    )
)
add(
    "TC-FE-08",
    bool(draft_to_approve),
    f"approve 调用={approve_sites}；入库前草稿未传入 approve 路径",
)

# DISK
cand_path = ws / "inbox" / "candidates.json"
if cand_path.is_file():
    rows = json.loads(cand_path.read_text(encoding="utf-8"))
    exp = re.compile(r"rce|exploit|poc|memshell|webshell|unserialize", re.I)
    bad = []
    personal_bad = []
    for c in rows:
        if not isinstance(c, dict):
            continue
        blob = f"{c.get('title')} {c.get('summary')} {c.get('url')}"
        if exp.search(blob or "") and c.get("tier") in {"core", "secondary"} and c.get("kind") != "noise":
            bad.append(c.get("title"))
        # 个人仓：github.com/<owner>/ 且 owner 非白名单，须 aux
        url = str(c.get("url") or "")
        if "github.com/" in url and c.get("channel") == "github":
            parts = url.rstrip("/").split("github.com/")[-1].split("/")
            owner = (parts[0] if parts else "").lower()
            if owner and owner not in {
                "kingdee",
                "yonyou",
                "sap",
                "oracle",
                "microsoft",
                "alibaba",
                "tencent",
            }:
                if c.get("tier") in {"core", "secondary"} and c.get("approvable") is not False:
                    personal_bad.append(c.get("title"))
    add("TC-DISK-01", len(bad) == 0, f"bad={bad}", n=len(rows))
    add("TC-DISK-02", len(personal_bad) == 0, f"personal_bad={personal_bad}", n=len(rows))
else:
    add("TC-DISK-01", True, "no inbox file")
    add("TC-DISK-02", True, "no inbox file")

add(
    "TC-DISK-03",
    (ws / "library").is_dir()
    and (ws / "meta").is_dir()
    and (ws / "inbox").is_dir()
    and (ws / "tables").is_dir(),
    f"ws={ws}",
)

# Strategy bundle
strat = {
    "TC-STRAT-01": findings[[f["id"] for f in findings].index("TC-E6-04")]["ok"]
    if any(f["id"] == "TC-E6-04" for f in findings)
    else False,
    "TC-STRAT-02": all(
        findings[[x["id"] for x in findings].index(i)]["ok"]
        for i in ("TC-E6-07", "TC-E6-08", "TC-E6-09")
        if any(x["id"] == i for x in findings)
    ),
    "TC-STRAT-03": next(f["ok"] for f in findings if f["id"] == "TC-E6-07"),
    "TC-STRAT-04": next(f["ok"] for f in findings if f["id"] == "TC-E6-02")
    and next(f["ok"] for f in findings if f["id"] == "TC-E6-03"),
    "TC-STRAT-05": next(f["ok"] for f in findings if f["id"] == "TC-FE-01"),
}
for sid, ok in strat.items():
    add(sid, ok, "策略正向验证")

# L1 report
l1_report = {}
l1_path = out / "l1_report.json"
if l1_path.is_file():
    l1_report = json.loads(l1_path.read_text(encoding="utf-8"))
acceptance_gate_green = bool(l1_report.get("acceptance_gate_green"))

# Map L1 batches to TC-REG / E1 / E2E6
batches = l1_report.get("batches") or {}
add("TC-REG-FOCUS", (batches.get("04_focus_section84") or {}).get("rc") == 0)
add("TC-REG-GWT", (batches.get("05_gwt_smart") or {}).get("rc") == 0)
add("TC-REG-PATH", (batches.get("06_path_scaffold") or {}).get("rc") == 0)
add("TC-REG-TSC", (batches.get("08_frontend_tsc") or {}).get("rc") == 0)
add(
    "TC-E1-TP-SUITE",
    (batches.get("01_prior_library_tp") or {}).get("rc") == 0,
    "TP-01…12 整包",
)
add(
    "TC-E2E6-SUITE",
    (batches.get("02_prior_e2_e6") or {}).get("rc") == 0,
    "E2/E6 功能包",
)
add(
    "TC-CONTRACT-SUITE",
    (batches.get("03_prior_acceptance_contract") or {}).get("rc") == 0,
    "既有 AC 合同包",
)
add(
    "TC-STATIC-L1",
    (batches.get("07_static_contract_scan") or {}).get("rc") == 0,
)

# L1 flag/path covered by contract suite
add("TC-FLAG-01", acceptance_gate_green or (batches.get("03_prior_acceptance_contract") or {}).get("rc") == 0)
# Keep FLAG-01 tied to contract suite specifically
add("TC-FLAG-01", (batches.get("03_prior_acceptance_contract") or {}).get("rc") == 0, "合同批含 AC-FLAG")
add("TC-FLAG-02", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)
add("TC-FLAG-03", (batches.get("01_prior_library_tp") or {}).get("rc") == 0)
add("TC-FLAG-04", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)
add("TC-PATH-01", (batches.get("03_prior_acceptance_contract") or {}).get("rc") == 0)
add("TC-SCAFFOLD-01", (batches.get("01_prior_library_tp") or {}).get("rc") == 0)
add("TC-E2-01", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)
add("TC-E2-02", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)
add("TC-E3-01", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)
add("TC-E4-01", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)
add("TC-E6-06", (batches.get("02_prior_e2_e6") or {}).get("rc") == 0)

# deep gate: all findings
# Deduplicate by id keeping last
by_id: dict[str, dict] = {}
for f in findings:
    by_id[f["id"]] = f
unique = list(by_id.values())
blocking = [f["id"] for f in unique if not f.get("ok")]
deep_gate_green = len(blocking) == 0

report = {
    "out_dir": str(out),
    "acceptance_gate_green": acceptance_gate_green,
    "deep_gate_green": deep_gate_green,
    "blocking_failures": blocking,
    "strategy_validation": {k: by_id[k]["ok"] for k in strat if k in by_id},
    "findings": sorted(unique, key=lambda x: x["id"]),
    "l1_blocking": l1_report.get("blocking_failures") or [],
}
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

lines = [
    f"OUT_DIR={out}",
    f"acceptance_gate_green={acceptance_gate_green}",
    f"deep_gate_green={deep_gate_green}",
    f"blocking_failures={blocking}",
    f"strategy_validation={report['strategy_validation']}",
    "--- findings ---",
]
for f in report["findings"]:
    mark = "PASS" if f["ok"] else "FAIL"
    lines.append(f"  [{mark}] {f['id']}: {f.get('detail','')}")
(out / "SUMMARY.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
raise SystemExit(0 if deep_gate_green and acceptance_gate_green else 1)
PY
