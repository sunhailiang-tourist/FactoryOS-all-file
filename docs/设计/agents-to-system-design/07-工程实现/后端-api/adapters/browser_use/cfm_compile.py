"""
CFM-Compile：真实层 PriorMap 确定性编译（WP1）。

作用：叶盘结构化前置 → from_prior 能力节点；无 LLM；无 R1 不阻塞。
业务关联：FD-BU-CFM §7.2 · PLAT-BU-CFM §5.2。
上游：工作台 / phase_runner 钩子 / compile API。
下游：假说能力图/真实层图谱.json · 编译报告.json。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_io import (
    COMPILE_REPORT_NAME,
    PRIOR_MAP_NAME,
    atomic_write_json,
    ensure_cfm_dir,
    read_json,
)
from adapters.browser_use.cfm_schemas import SCHEMA_PRIOR_MAP
from adapters.browser_use.paths import normalize_leaf_dir

_ROLE_RANK = {"main_chain": 3, "side_op": 2, "hint_only": 1}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slug(text: str) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "_", (text or "").strip(), flags=re.UNICODE)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:64] or "op"


def _src(rel_path: str, *, channel: str, pointer: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"rel_path": rel_path, "channel": channel}
    if pointer:
        out["pointer"] = pointer
    return out


def _merge_node(
    store: dict[str, dict[str, Any]],
    *,
    capability_id: str,
    display: str,
    role_in_flow: str,
    scope: str,
    priority: str,
    source: dict[str, Any],
) -> None:
    cid = str(capability_id or "").strip()
    if not cid:
        return
    cur = store.get(cid)
    if cur is None:
        store[cid] = {
            "capability_id": cid,
            "origin": "from_prior",
            "display": display or cid,
            "role_in_flow": role_in_flow,
            "scope": scope,
            "priority": priority if priority in {"required", "optional"} else "optional",
            "sources": [source],
        }
        return
    # merge sources
    existing = {(s.get("rel_path"), s.get("pointer"), s.get("channel")) for s in cur["sources"]}
    key = (source.get("rel_path"), source.get("pointer"), source.get("channel"))
    if key not in existing:
        cur["sources"].append(source)
    if display and (not cur.get("display") or cur["display"] == cid):
        cur["display"] = display
    if _ROLE_RANK.get(role_in_flow, 0) > _ROLE_RANK.get(str(cur.get("role_in_flow")), 0):
        cur["role_in_flow"] = role_in_flow
    if scope == "infra_or_noise":
        cur["scope"] = "infra_or_noise"
    if priority == "required":
        cur["priority"] = "required"


def _norm_op_id(raw: str) -> str:
    s = str(raw or "").strip()
    if s.lower().startswith("op:"):
        s = s[3:]
    return s


def compile_cfm_prior_map(
    leaf_dir: str | Path,
    *,
    leaf_ref: dict[str, Any] | None = None,
    write: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    功能：编译真实层 PriorMap + compile_report。

    业务含义：对照分母升维；字段不进能力节点；R1 可选叠加。
    返回：(prior_map, compile_report)。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    pack_rel = "先验/印证包/v1.json"
    rmap_rel = "先验/资源图/v1/包.json"
    ledger_rel = "先验/资源图/v1/缺口台账.json"
    flow_rel = "R1/business_flow.json"
    flow_ref_rel = "R1/business_flow_reference.json"

    pack = read_json(leaf / pack_rel)
    rmap = read_json(leaf / rmap_rel)
    ledger = read_json(leaf / ledger_rel)
    flow = read_json(leaf / flow_rel)
    flow_ref = read_json(leaf / flow_ref_rel)

    sources_present = {
        "corroboration_pack": pack is not None,
        "resource_map_pack": rmap is not None,
        "gap_ledger": ledger is not None,
        "business_flow": flow is not None,
        "business_flow_reference": flow_ref is not None,
    }
    missing_sources = [k for k, ok in sources_present.items() if not ok and k not in {
        "business_flow",
        "business_flow_reference",
    }]
    # R1 缺失只记 notes，不进 missing_sources（不单独降 partial）

    store: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    # 2a op_hints
    if isinstance(rmap, dict):
        for h in rmap.get("op_hints") or []:
            if not isinstance(h, dict):
                continue
            oid = _norm_op_id(str(h.get("op_id") or ""))
            if not oid:
                continue
            _merge_node(
                store,
                capability_id=oid,
                display=str(h.get("title") or h.get("text") or oid),
                role_in_flow="hint_only",
                scope="leaf_business",
                priority="optional",
                source=_src(rmap_rel, channel="resource_map", pointer=f"op_hints.{oid}"),
            )

    # 2b ledger ops
    if isinstance(ledger, dict):
        for op in ledger.get("ops") or []:
            if not isinstance(op, dict):
                continue
            oid = _norm_op_id(str(op.get("op_id") or ""))
            if not oid:
                continue
            noop = bool(op.get("noop"))
            required = bool(op.get("required")) or str(op.get("lane") or "") == "required"
            _merge_node(
                store,
                capability_id=oid,
                display=str(op.get("title") or oid),
                role_in_flow="hint_only",
                scope="infra_or_noise" if noop else "leaf_business",
                priority="required" if required else "optional",
                source=_src(ledger_rel, channel="gap_ledger", pointer=f"ops.{oid}"),
            )

    # 2c openapi candidates
    if isinstance(pack, dict):
        openapi = pack.get("openapi") if isinstance(pack.get("openapi"), dict) else {}
        for i, c in enumerate(openapi.get("candidates") or []):
            if not isinstance(c, dict):
                continue
            title = str(c.get("summary") or c.get("title") or "").strip()
            sref = c.get("source_ref") if isinstance(c.get("source_ref"), dict) else {}
            locator = str(sref.get("id") or sref.get("locator") or "").strip()
            op_from_loc = locator.rsplit(".", 1)[-1] if locator else ""
            oid = _norm_op_id(op_from_loc) or _slug(title) or f"cand_{i}"
            _merge_node(
                store,
                capability_id=oid,
                display=title or oid,
                role_in_flow="hint_only",
                scope="leaf_business",
                priority="optional",
                source=_src(pack_rel, channel="corroboration", pointer=locator or f"candidates[{i}]"),
            )

    # 3 business_flow(+reference)
    for rel, doc, channel in (
        (flow_rel, flow, "business_flow"),
        (flow_ref_rel, flow_ref, "business_flow_reference"),
    ):
        if not isinstance(doc, dict):
            continue
        prev_id: str | None = None
        for n in doc.get("nodes") or []:
            if not isinstance(n, dict):
                continue
            nid = _norm_op_id(str(n.get("id") or ""))
            if not nid:
                continue
            _merge_node(
                store,
                capability_id=nid,
                display=str(n.get("title") or n.get("name") or nid),
                role_in_flow="main_chain",
                scope="leaf_business",
                priority="required",
                source=_src(rel, channel=channel, pointer=f"nodes.{nid}"),
            )
            if prev_id:
                edges.append(
                    {
                        "from": prev_id,
                        "to": nid,
                        "kind": "flow",
                        "sources": [_src(rel, channel=channel)],
                    }
                )
            prev_id = nid
        for s in doc.get("side_ops") or []:
            if not isinstance(s, dict):
                continue
            sid = _norm_op_id(str(s.get("id") or ""))
            if not sid:
                continue
            _merge_node(
                store,
                capability_id=sid,
                display=str(s.get("title") or s.get("name") or sid),
                role_in_flow="side_op",
                scope="leaf_business",
                priority="optional",
                source=_src(rel, channel=channel, pointer=f"side_ops.{sid}"),
            )

    # 6 field_allowlist count only
    field_n = 0
    if isinstance(rmap, dict):
        fa = rmap.get("field_allowlist")
        if isinstance(fa, list):
            field_n = len(fa)

    # 7 channel_status
    channel_status: dict[str, Any] = {}
    if isinstance(pack, dict):
        sql = pack.get("sql") if isinstance(pack.get("sql"), dict) else {}
        channel_status["sql"] = sql.get("status")
        channel_status["rules"] = pack.get("rules_status")
        openapi = pack.get("openapi") if isinstance(pack.get("openapi"), dict) else {}
        channel_status["openapi"] = openapi.get("status")
    if isinstance(rmap, dict):
        cov = rmap.get("coverage") if isinstance(rmap.get("coverage"), dict) else {}
        channel_status["resource_map_coverage"] = cov.get("state")
        sm = rmap.get("sql_match") if isinstance(rmap.get("sql_match"), dict) else {}
        if sm:
            channel_status["sql_match"] = sm.get("status")

    caps = list(store.values())
    business_caps = [c for c in caps if c.get("scope") == "leaf_business"]

    # 9 compile_status
    critical_ok = all(
        [
            sources_present["corroboration_pack"],
            sources_present["resource_map_pack"],
            sources_present["gap_ledger"],
        ]
    )
    if not business_caps:
        compile_status = "empty"
    elif critical_ok:
        compile_status = "full"
    else:
        compile_status = "partial"

    notes: list[str] = []
    if not sources_present["business_flow"] and not sources_present["business_flow_reference"]:
        notes.append("R1_business_flow_absent_ok")

    ref = dict(leaf_ref or {})
    if not ref.get("artifact_root"):
        ref["artifact_root"] = str(leaf)

    prior_map: dict[str, Any] = {
        "schema_version": SCHEMA_PRIOR_MAP,
        "leaf_ref": ref,
        "compile_status": compile_status,
        "capabilities": caps,
        "edges": edges,
        "generated_at": _now(),
    }
    report: dict[str, Any] = {
        "schema_version": "arw.cfm.compile_report.v1",
        "sources_present": sources_present,
        "missing_sources": missing_sources,
        "field_allowlist_count": field_n,
        "channel_status": channel_status,
        "node_count": len(caps),
        "leaf_business_count": len(business_caps),
        "compile_status": compile_status,
        "notes": notes,
        "generated_at": _now(),
    }

    if write:
        d = ensure_cfm_dir(leaf)
        atomic_write_json(d / PRIOR_MAP_NAME, prior_map)
        atomic_write_json(d / COMPILE_REPORT_NAME, report)

    return prior_map, report
