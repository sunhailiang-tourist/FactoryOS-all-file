# -*- coding: utf-8 -*-
"""
能力单元清单（方案 B · 零 LLM）。

作用：从 R1 证据机械展开 Capability Unit；写/读 capability_units.json；对账禁静默丢弃。
业务关联：架构落地-优化步骤-真逆向多能力单元独立实现.md。
上游：reverse_jobs.run_leaf_reverse_pipeline / advance / run_r5。
下游：unit_adapters.* · R4 draft.units · R5/units/。
绝对门禁：不得把 side_ops 伪装成 is_injectable 主链；FormId 非空必有 lookup_eq。
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.function_profile.business_flow import (
    is_injectable,
    iter_linear_chain_components,
)
from app.features.projects.unit_evidence import is_noop_title

UNITS_FILENAME = "capability_units.json"


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_slug(raw: str, *, max_len: int = 48) -> str:
    """
    功能：把 op_id/标题收成目录安全段。
    上游：expand；下游：package_rel。
    """
    text = str(raw or "").strip() or "op"
    text = re.sub(r"[^\w\u4e00-\u9fff\-]+", "_", text, flags=re.UNICODE)
    text = text.strip("_") or "op"
    return text[:max_len]


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _unit(
    *,
    kind: str,
    op_id: str,
    title: str,
    source: str,
    morphology: str,
    form_id: str,
    node_id: str,
    package_rel: str,
) -> dict[str, Any]:
    slug = safe_slug(op_id)
    uid = f"u.{safe_slug(form_id or node_id or 'leaf', max_len=24)}.{slug}"
    return {
        "unit_id": uid,
        "kind": kind,
        "op_id": op_id,
        "title": title,
        "source": source,
        "morphology": morphology,
        "form_id": form_id,
        "risk_class": "R0_read" if kind == "lookup_eq" else "Rx_unresolved",
        "evidence": {"har": None, "gold_samples": 0, "api_binding": None},
        "status": "discovered",
        "package_rel": package_rel,
        "reasons": [],
    }


def expand_capability_units(
    r1_dir: Path,
    *,
    form_id: str,
    node_id: str,
    verb: str = "",
) -> dict[str, Any]:
    """
    功能：按 M0/M1/M2 规则展开单元清单（确定性）。
    上游：R1 落盘后；下游：写 JSON / R5 循环。
    返回：{version, generated_at, form_id, node_id, verb, units[], summary}。
    """
    fid = str(form_id or "").strip()
    nid = str(node_id or "").strip()
    units: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(u: dict[str, Any]) -> None:
        key = (str(u.get("kind")), str(u.get("op_id")))
        if key in seen:
            return
        seen.add(key)
        units.append(u)

    if fid:
        add(
            _unit(
                kind="lookup_eq",
                op_id="lookup",
                title=f"只读查询({fid})",
                source="form_id",
                morphology="M0_lookup",
                form_id=fid,
                node_id=nid,
                package_rel="R5/代码包/",
            )
        )

    checked = _read_json(r1_dir / "checked_actions.json")
    if checked:
        for item in checked.get("parallel_actions") or []:
            if not isinstance(item, dict):
                continue
            oid = str(item.get("id") or "").strip()
            title = str(item.get("title") or oid).strip()
            if not oid:
                continue
            u = _unit(
                kind="form_operation",
                op_id=oid,
                title=title,
                source="checked_actions.parallel_actions",
                morphology="M1_parallel",
                form_id=fid,
                node_id=nid,
                package_rel=f"R5/units/{safe_slug(oid)}/",
            )
            if is_noop_title(title):
                u["noop_allowed"] = True
                u["risk_class"] = "R0_noop"
            add(u)

    flow_path = r1_dir / "business_flow.json"
    flow = _read_json(flow_path)
    # side_ops：无 checked 时从 flow 取；有 checked 时已覆盖并列，不重复
    if flow and not checked:
        for item in flow.get("side_ops") or []:
            if not isinstance(item, dict):
                continue
            oid = str(item.get("id") or "").strip()
            title = str(item.get("name") or oid).strip()
            if not oid:
                continue
            u = _unit(
                kind="form_operation",
                op_id=oid,
                title=title,
                source="business_flow.side_ops",
                morphology="M1_parallel",
                form_id=fid,
                node_id=nid,
                package_rel=f"R5/units/{safe_slug(oid)}/",
            )
            if is_noop_title(title):
                u["noop_allowed"] = True
                u["risk_class"] = "R0_noop"
            add(u)
    # M2/M3：有 injectable flow 即展开（与 checked 可并存）
    if flow and is_injectable(flow):
        edge_list = [e for e in (flow.get("edges") or []) if isinstance(e, dict)]
        components = iter_linear_chain_components(edge_list)
        multi = len(components) > 1
        for idx, comp in enumerate(components):
            steps: list[dict[str, str]] = [
                {"from": str(e.get("from") or ""), "to": str(e.get("to") or "")} for e in comp
            ]
            op_id = "main_chain" if not multi and idx == 0 else f"chain_{idx + 1}"
            morph = "M3_multi_chain" if multi else "M2_single_chain"
            chain = _unit(
                kind="flow_chain",
                op_id=op_id,
                title="单据主链" if op_id == "main_chain" else f"子链{idx + 1}",
                source="business_flow.injectable",
                morphology=morph,
                form_id=fid,
                node_id=nid,
                package_rel=f"R5/units/{op_id}/",
            )
            chain["steps"] = steps
            # 有 steps 的主链视为可本地编排
            chain["evidence"] = {
                "har": None,
                "gold_samples": 1,
                "api_binding": {"mode": "local_replay", "path": f"chain:{op_id}"},
            }
            add(chain)

    if not checked and not flow:
        ref = _read_json(r1_dir / "business_flow_reference.json")
        ref_flow = ref.get("flow") if isinstance(ref, dict) else None
        if isinstance(ref_flow, dict):
            for item in ref_flow.get("side_ops") or []:
                if not isinstance(item, dict):
                    continue
                oid = str(item.get("id") or "").strip()
                title = str(item.get("name") or oid).strip()
                if not oid:
                    continue
                u = _unit(
                    kind="form_operation",
                    op_id=oid,
                    title=title,
                    source="business_flow_reference.side_ops",
                    morphology="M1_parallel",
                    form_id=fid,
                    node_id=nid,
                    package_rel=f"R5/units/{safe_slug(oid)}/",
                )
                if is_noop_title(title):
                    u["noop_allowed"] = True
                    u["risk_class"] = "R0_noop"
                add(u)

    # lookup 置顶，其余按 op_id
    units.sort(key=lambda u: (0 if u.get("kind") == "lookup_eq" else 1, str(u.get("op_id") or "")))
    summary = summarize_units(units)
    return {
        "version": 1,
        "schema": "arw.capability_units.v1",
        "generated_at": _utc(),
        "form_id": fid,
        "node_id": nid,
        "verb": str(verb or ""),
        "units": units,
        "summary": summary,
    }


def summarize_units(units: list[dict[str, Any]]) -> dict[str, int]:
    """功能：统计 ready/blocked/discovered/total。"""
    ready = blocked = discovered = 0
    for u in units:
        st = str(u.get("status") or "")
        if st in {"unit_verified", "package_ready"}:
            ready += 1
        elif st == "unit_blocked":
            blocked += 1
        else:
            discovered += 1
    return {
        "total": len(units),
        "ready": ready,
        "blocked": blocked,
        "discovered": discovered,
    }


def write_capability_units(r1_dir: Path, payload: dict[str, Any]) -> Path:
    """功能：落盘 R1/capability_units.json。"""
    r1_dir.mkdir(parents=True, exist_ok=True)
    path = r1_dir / UNITS_FILENAME
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def load_capability_units(r1_dir: Path) -> dict[str, Any] | None:
    """功能：读取清单；损坏则 None。"""
    return _read_json(r1_dir / UNITS_FILENAME)


def reconcile_units_processed(
    units: list[dict[str, Any]],
    processed_ids: set[str],
) -> list[str]:
    """
    功能：清单对账；返回 silent-drop 原因列表（空=通过）。
    上游：run_r5；下游：reasons / 禁假绿。
    """
    missing: list[str] = []
    for u in units:
        uid = str(u.get("unit_id") or "")
        if uid and uid not in processed_ids:
            missing.append(uid)
    if not missing:
        return []
    return ["units_silent_drop:" + ",".join(missing[:12])]


__all__ = [
    "UNITS_FILENAME",
    "expand_capability_units",
    "write_capability_units",
    "load_capability_units",
    "summarize_units",
    "reconcile_units_processed",
    "safe_slug",
]
