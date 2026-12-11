"""
业务流确定性构图与核查（零 LLM）。

作用：从全量 FormOperation + 惯序规则生成/校验 arw.business_flow.v1。
上游：function_profile.build_profile · projects.flow_verify。
下游：profile.business_flow → 待命包快照 → 真逆向 R1。
关联：架构落地-优化步骤-预核业务流呈现与核查.md。
绝对门禁：无 evidence_refs 不得 verified；loop_back 无流程源则失败。
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

# 仅当两端操作均出现在本叶全量 ops 时才连边（平台单据惯序 · 非 LLM）
_BILL_LIFECYCLE_PAIRS: tuple[tuple[str, str], ...] = (
    ("Draft", "Save"),
    ("Save", "Submit"),
    ("Submit", "Audit"),
)

# 线性步骤展示序（一眼可读业务流；未知操作排后）
_NODE_DISPLAY_ORDER: tuple[str, ...] = (
    "Draft",
    "New",
    "Edit",
    "Save",
    "Submit",
    "Audit",
    "UnAudit",
    "Delete",
    "View",
    "Copy",
    "Close",
    "Enable",
    "Disable",
)


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _op_node_id(op_id: str) -> str:
    return f"op:{op_id}"


def _sort_nodes_for_display(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按单据惯序排节点，便于前端线性阅读。"""
    rank = {k: i for i, k in enumerate(_NODE_DISPLAY_ORDER)}

    def _key(n: dict[str, Any]) -> tuple[int, str]:
        oid = str(n.get("id") or "").removeprefix("op:")
        return (rank.get(oid, 100), oid)

    return sorted(nodes, key=_key)


_NO_BILL_KINDS = frozenset({"base_list", "setting", "report"})


def build_business_flow(
    ops: list[dict[str, str]],
    *,
    sources_absent: list[str] | None = None,
    auto_verify: bool = True,
    classify_kind: str | None = None,
) -> dict[str, Any]:
    """
    由全量 ops 构图。

    主链 nodes 仅含惯序边端点（Draft/Save/Submit/Audit 中实际连上的）。
    其余操作进 side_ops，不进流程图。
    有边则 shape=linear（分类不能藏边）；无边且列表/设置/报表 → no_bill_flow。
    """
    absent = list(sources_absent or ["convert_rules", "bf_process", "har_event_log"])
    catalog: list[dict[str, Any]] = []
    op_ids: set[str] = set()
    op_rows: list[dict[str, str]] = []
    for op in ops:
        oid = str(op.get("id") or "").strip()
        if not oid or oid in op_ids:
            continue
        op_ids.add(oid)
        name = str(op.get("name") or oid).strip()
        op_rows.append({"id": oid, "name": name})
        catalog.append(
            {
                "id": _op_node_id(oid),
                "title": name,
                "description": f"FormOperation:{oid}",
                "origin": "system_ops",
                "evidence_refs": [f"xml:FormOperation:{oid}"],
            }
        )

    edges: list[dict[str, Any]] = []
    for a, b in _BILL_LIFECYCLE_PAIRS:
        if a in op_ids and b in op_ids:
            edges.append(
                {
                    "from": _op_node_id(a),
                    "to": _op_node_id(b),
                    "kind": "sequence",
                    "origin": "system_rule",
                    "evidence_refs": [f"rule:bill_lifecycle:{a}->{b}"],
                }
            )

    chain_ids: set[str] = set()
    for e in edges:
        chain_ids.add(str(e["from"]).removeprefix("op:"))
        chain_ids.add(str(e["to"]).removeprefix("op:"))
    nodes = _sort_nodes_for_display([n for n in catalog if str(n["id"]).removeprefix("op:") in chain_ids])
    side_ops = [row for row in op_rows if row["id"] not in chain_ids]
    kind = (classify_kind or "").strip()

    if edges:
        shape = "linear"
    elif kind in _NO_BILL_KINDS:
        shape = "no_bill_flow"
    else:
        shape = "nodes_only"

    flow: dict[str, Any] = {
        "schema": "arw.business_flow.v1",
        "shape": shape,
        "classify_kind": kind or None,
        "coverage": "full" if ops is not None else "incomplete",
        "status": "draft",
        "nodes": nodes,
        "edges": edges,
        "side_ops": side_ops,
        "verify": {
            "engine": "deterministic_v1",
            "last_result": "pending",
            "reasons": [] if (nodes or side_ops) else ["insufficient_ops"],
            "checked_at": None,
        },
        "sources_used": ["objecttype_xml", "bill_lifecycle_rules"],
        "sources_absent": absent,
    }
    if not op_rows:
        flow["coverage"] = "incomplete"
        flow["status"] = "draft"
        return flow
    # 没有顺序边：停在待核查。not_applicable 只由人点的核查写回。
    if not nodes:
        return flow

    if auto_verify:
        return verify_business_flow(flow, ops=ops, write_back=True)
    return flow


def _ops_index(ops: list[dict[str, str]]) -> dict[str, str]:
    """op_id -> name（小写 id 也索引）。"""
    idx: dict[str, str] = {}
    for op in ops:
        oid = str(op.get("id") or "").strip()
        if not oid:
            continue
        name = str(op.get("name") or oid).strip()
        idx[oid] = name
        idx[oid.lower()] = name
    return idx


def _node_op_key(node: dict[str, Any]) -> str:
    nid = str(node.get("id") or "")
    if nid.startswith("op:"):
        return nid[3:]
    for ref in node.get("evidence_refs") or []:
        s = str(ref)
        if s.startswith("xml:FormOperation:"):
            return s.split(":", 2)[-1]
    return nid


def _ops_id_set(ops: list[dict[str, str]]) -> dict[str, str]:
    """规范 Id（原样）→ name；另建 lower→规范 Id。"""
    by_id: dict[str, str] = {}
    for op in ops:
        oid = str(op.get("id") or "").strip()
        if not oid or oid in by_id:
            continue
        by_id[oid] = str(op.get("name") or oid).strip()
    return by_id


def _lookup_op_id(key: str, by_id: dict[str, str]) -> str | None:
    if not key:
        return None
    if key in by_id:
        return key
    low = key.lower()
    for oid in by_id:
        if oid.lower() == low:
            return oid
    return None


def _resolve_human_op(
    node: dict[str, Any],
    *,
    ops: list[dict[str, str]],
) -> tuple[str | None, str | None]:
    """
    人节点对齐 FormOperation（确定性 · 零 LLM）。

    优先级：mapped_op_id → 非 Human 的 id → title/描述精确名 → 描述唯一关键词。
    返回 (op_id, fail_reason)；成功时 fail_reason 为 None。
    """
    from adapters.flow_suggest import (
        match_keyword_op_ids,
        op_title_zh,
        resolve_unique_op_from_text,
    )

    by_id = _ops_id_set(ops)
    mapped = str(node.get("mapped_op_id") or "").strip()
    if mapped:
        hit = _lookup_op_id(mapped, by_id)
        if hit:
            return hit, None
        return None, f"human_mapped_not_in_ops:{mapped}"

    raw_key = _node_op_key(node)
    if raw_key and not raw_key.startswith("Human"):
        hit = _lookup_op_id(raw_key, by_id)
        if hit:
            return hit, None

    title = str(node.get("title") or "").strip()
    desc = str(node.get("user_description") or "").strip()
    label_map: dict[str, str] = {}
    for oid, oname in by_id.items():
        label_map[oid] = oid
        label_map[oid.lower()] = oid
        label_map[oname] = oid
        label_map[oname.lower()] = oid
        label_map[op_title_zh(oid, oname)] = oid

    for label in (desc, title):
        if label and label in label_map:
            return label_map[label], None
        if label and label.lower() in label_map:
            return label_map[label.lower()], None

    text = desc or title
    unique = resolve_unique_op_from_text(text, ops)
    if unique:
        return unique, None

    multi = [h for h in match_keyword_op_ids(text) if h in by_id]
    if len(multi) > 1:
        return None, f"human_ambiguous_description:{','.join(multi)}"
    return None, f"human_node_not_in_ops:{node.get('id')}"


def apply_intent_matches(
    flow: dict[str, Any],
    *,
    ops: list[dict[str, str]],
) -> dict[str, Any]:
    """
    核查前：按节点业务意图（user_description）对本叶 ops 做启发式匹配。

    本刀 engine=heuristic_v1（非 LLM）；写入 ai_suggestion，唯一高分则预填 mapped_op_id。
    不改变 status / verify 结果——须随后跑 verify_business_flow。
    """
    from adapters.flow_suggest import suggest_from_description

    out = deepcopy(flow)
    nodes = list(out.get("nodes") or [])
    for n in nodes:
        if str(n.get("origin") or "") != "human":
            continue
        intent = str(n.get("user_description") or n.get("title") or "").strip()
        if not intent:
            continue
        sug = suggest_from_description(intent, ops)
        cands = list(sug.get("candidates") or [])
        n["ai_suggestion"] = {
            "candidates": cands,
            "engine": sug.get("engine") or "heuristic_v1",
            "suggested_at": _utc(),
        }
        # 已有人工映射则保留；否则唯一候选预填
        if str(n.get("mapped_op_id") or "").strip():
            continue
        if len(cands) == 1:
            n["mapped_op_id"] = str(cands[0].get("op_id") or "").strip()
        elif len(cands) >= 2:
            top, second = cands[0], cands[1]
            if float(top.get("score") or 0) - float(second.get("score") or 0) >= 0.15:
                n["mapped_op_id"] = str(top.get("op_id") or "").strip()
    out["nodes"] = nodes
    return out


def verify_business_flow(
    flow: dict[str, Any],
    *,
    ops: list[dict[str, str]],
    write_back: bool = True,
    match_intents: bool = True,
) -> dict[str, Any]:
    """
    确定性核查：主链、还留在图上的并列功能、人手加的功能，都对当前这份 flow。

    不从元数据重列，不把人删掉的并列功能加回去。
    match_intents=True（默认）：先按业务意图启发式匹配本叶 ops，再规则核查。
    不调用 LLM 拍板。人节点通过后保留原 id，写 mapped_op_id + evidence_refs。
    没有惯序边时不得写成 verified，避免被接口误当成可注入。
    """
    base = deepcopy(flow) if write_back else flow
    if match_intents:
        base = apply_intent_matches(base, ops=ops)
    out = base if write_back else deepcopy(base)
    reasons: list[str] = []
    idx = _ops_index(ops)
    nodes = list(out.get("nodes") or [])
    edges = list(out.get("edges") or [])
    node_ids = {str(n.get("id")) for n in nodes}
    sources_absent = set(out.get("sources_absent") or [])
    has_process = "bf_process" not in sources_absent and "har_event_log" not in sources_absent
    side_ops = [s for s in (out.get("side_ops") or []) if isinstance(s, dict)]

    if not nodes and not side_ops:
        reasons.append("empty_flow")

    for n in nodes:
        nid = str(n.get("id") or "")
        origin = str(n.get("origin") or "")
        refs = list(n.get("evidence_refs") or [])
        op_key = _node_op_key(n)
        if origin.startswith("system"):
            if op_key not in idx and op_key.lower() not in idx:
                reasons.append(f"node_not_in_ops:{nid}")
            if not refs:
                reasons.append(f"node_missing_evidence:{nid}")
        elif origin == "human":
            resolved, fail = _resolve_human_op(n, ops=ops)
            if fail or not resolved:
                reasons.append(fail or f"human_node_not_in_ops:{nid}")
                continue
            if not str(n.get("user_description") or "").strip():
                n["user_description"] = str(n.get("title") or "").strip()
            n["mapped_op_id"] = resolved
            n["evidence_refs"] = [f"xml:FormOperation:{resolved}"]
        else:
            reasons.append(f"unknown_origin:{nid}:{origin}")

    for s in side_ops:
        key = str(s.get("id") or "").strip()
        label = str(s.get("name") or key or "未命名").strip()
        if not key or (key not in idx and key.lower() not in idx):
            reasons.append(f"side_op_not_in_ops:{label}")

    for i, e in enumerate(edges):
        frm = str(e.get("from") or "")
        to = str(e.get("to") or "")
        kind = str(e.get("kind") or "sequence")
        refs = list(e.get("evidence_refs") or [])
        if frm not in node_ids:
            reasons.append(f"edge_from_missing:{i}:{frm}")
        if to not in node_ids:
            reasons.append(f"edge_to_missing:{i}:{to}")
        if not refs:
            reasons.append(f"edge_missing_evidence:{i}")
        if kind == "loop_back" and not has_process:
            reasons.append(f"loop_back_without_process_source:{i}")

    if not edges:
        # 没有单据顺序：对得上只说明没有过程；对不上指出是哪一项。都不注入。
        if not reasons:
            reasons = ["no_bill_lifecycle"]
            passed = True
            status = "not_applicable"
        else:
            passed = False
            status = "rejected"
        out["status"] = status
        out["verify"] = {
            "engine": "deterministic_v1",
            "last_result": "pass" if passed else "fail",
            "reasons": reasons,
            "checked_at": _utc(),
        }
        return out

    coverage = str(out.get("coverage") or "incomplete")
    if coverage != "full" and "coverage_incomplete" not in reasons:
        reasons.append("coverage_incomplete")
    ok = not reasons
    out["verify"] = {
        "engine": "deterministic_v1",
        "last_result": "pass" if ok else "fail",
        "reasons": reasons,
        "checked_at": _utc(),
    }
    if ok:
        out["status"] = "verified"
    elif reasons:
        out["status"] = "rejected"
    else:
        out["status"] = "draft"
    return out


def is_injectable(flow: dict[str, Any] | None) -> bool:
    """可否写入待命包 / R1 权威消费。须是有惯序边的线性主链。"""
    if not isinstance(flow, dict):
        return False
    edges = flow.get("edges") or []
    return (
        flow.get("schema") == "arw.business_flow.v1"
        and flow.get("shape") == "linear"
        and bool(edges)
        and flow.get("status") == "verified"
        and flow.get("coverage") == "full"
        and (flow.get("verify") or {}).get("last_result") == "pass"
    )


def iter_linear_chain_components(edges: list[Any]) -> list[list[dict[str, Any]]]:
    """
    功能：把 edges 按连通分量拆成多条线性子链（M3 最小合成器）。
    上游：capability_units.expand；下游：多条 flow_chain 单元。
    说明：无向连通；分量内保持原 edges 出现顺序。
    """
    clean: list[dict[str, Any]] = [e for e in edges if isinstance(e, dict)]
    if not clean:
        return []
    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for e in clean:
        a = str(e.get("from") or "").strip()
        b = str(e.get("to") or "").strip()
        if a and b:
            union(a, b)
        elif a:
            find(a)
        elif b:
            find(b)

    buckets: dict[str, list[dict[str, Any]]] = {}
    for e in clean:
        a = str(e.get("from") or "").strip()
        b = str(e.get("to") or "").strip()
        root = find(a or b or "_")
        buckets.setdefault(root, []).append(e)
    return list(buckets.values())


__all__ = [
    "build_business_flow",
    "apply_intent_matches",
    "verify_business_flow",
    "is_injectable",
    "iter_linear_chain_components",
]
