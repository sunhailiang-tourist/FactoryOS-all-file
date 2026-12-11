# -*- coding: utf-8 -*-
"""
resource_map · 叶级 Checklist（required / optional）。

作用：从 business_flow + checked_actions 派生必达 op；目录/先验 hint 为 optional。
业务关联：落地-PLAT-FULL-v1.0.1；清单驱动全量取证。
上游：gap_ledger / capture_plan。
下游：drain 调度优先级。
绝对门禁：零厂商符号；不编造 path。
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

_WRITE_RE = re.compile(
    r"(save|submit|delete|export|draft|entry|分录|保存|提交|删除|导出|新增|修改|写入)",
    re.I,
)
_NOOP_RE = re.compile(r"(noop|do\s*nothing|同步|空操作)", re.I)


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _canonical(raw: str) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    if "." in text and not text.startswith("http"):
        tail = text.rsplit(".", 1)[-1].strip()
        if tail and "/" not in tail:
            return tail
    if text.startswith("op:"):
        return text[3:].strip() or text
    return text


def _flow_dict(r1: Path) -> dict[str, Any]:
    for fname in ("business_flow_reference.json", "business_flow.json"):
        doc = _read_json(r1 / fname) or {}
        flow = doc.get("flow") if isinstance(doc.get("flow"), dict) else doc
        if isinstance(flow, dict) and (flow.get("side_ops") or flow.get("nodes") or flow.get("edges")):
            return flow
    return {}


def normalize_capture_mode(raw: str | None) -> str:
    """
    功能：归一 capture_mode。
    业务含义：full_capture=全量开火；其余一律 read_only（安全默认）。
    """
    m = str(raw or "").strip().lower()
    if m in {"full_capture", "full-fire", "full_fire", "full"}:
        return "full_capture"
    return "read_only"


def required_op_ids(r1_dir: Path | None, *, form_id: str = "") -> set[str]:
    """
    功能：必达 op 集合（平台通用）。
    来源：lookup(form_id) ∪ checked parallel ∪ flow.side_ops ∪ flow.nodes(id) ∪ main_chain。
    """
    out: set[str] = set()
    fid = str(form_id or "").strip()
    if fid:
        out.add("lookup")
    if r1_dir is None:
        return out
    r1 = Path(r1_dir)
    checked = _read_json(r1 / "checked_actions.json") or {}
    for row in checked.get("parallel_actions") or []:
        if not isinstance(row, dict):
            continue
        oid = _canonical(str(row.get("id") or row.get("op_id") or "").strip())
        if oid:
            out.add(oid)
    flow = _flow_dict(r1)
    for row in flow.get("side_ops") or []:
        if not isinstance(row, dict):
            continue
        oid = _canonical(str(row.get("id") or row.get("op_id") or "").strip())
        if oid:
            out.add(oid)
    for row in flow.get("nodes") or []:
        if not isinstance(row, dict):
            continue
        oid = _canonical(str(row.get("id") or row.get("op_id") or "").strip())
        if oid:
            out.add(oid)
    if flow.get("edges") or flow.get("nodes"):
        out.add("main_chain")
    units_doc = _read_json(r1 / "capability_units.json") or {}
    for u in units_doc.get("units") or []:
        if not isinstance(u, dict):
            continue
        kind = str(u.get("kind") or "")
        oid = _canonical(str(u.get("op_id") or "").strip())
        if not oid:
            continue
        if kind in {"form_operation", "lookup_eq", "flow_chain"}:
            out.add(oid)
    return {x for x in out if x and x.lower() not in {"none", "null"}}


def lane_for_op(op_id: str, required: set[str]) -> str:
    """功能：required | optional。"""
    oid = _canonical(op_id)
    if oid in required or op_id in required:
        return "required"
    return "optional"


def _risk_class(op_id: str, title: str = "", kind: str = "") -> str:
    blob = f"{op_id} {title} {kind}"
    if _NOOP_RE.search(blob) or str(kind).lower() in {"noop", "lookup_eq"}:
        if "lookup" in str(op_id).lower() or str(kind).lower() == "lookup_eq":
            return "read"
        if _NOOP_RE.search(blob):
            return "noop"
    if _WRITE_RE.search(blob):
        return "write"
    return "read"


def _kind_for(op_id: str, *, form_id: str = "") -> str:
    oid = _canonical(op_id)
    if oid == "lookup" or (form_id and oid == f"lookup"):
        return "lookup_eq"
    if oid == "main_chain" or oid.startswith("chain_"):
        return "flow_chain"
    return "form_operation"


def build_checklist(
    r1_dir: Path | None,
    *,
    form_id: str = "",
    optional_op_ids: list[str] | set[str] | None = None,
    titles: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    功能：产出 required[] / optional[]（含 B4 字段）。
    业务含义：Units/Capture 同源真源；optional 不抢熔断预算。
    """
    req = required_op_ids(r1_dir, form_id=form_id)
    title_map = titles if isinstance(titles, dict) else {}
    required_rows: list[dict[str, Any]] = []
    for oid in sorted(req):
        title = str(title_map.get(oid) or oid)
        kind = _kind_for(oid, form_id=form_id)
        required_rows.append(
            {
                "op_id": oid,
                "title": title,
                "kind": kind,
                "required": True,
                "risk_class": _risk_class(oid, title, kind),
                "lane": "required",
            }
        )
    opt_ids = {
        _canonical(str(x))
        for x in (optional_op_ids or [])
        if _canonical(str(x)) and _canonical(str(x)) not in req
    }
    optional_rows: list[dict[str, Any]] = []
    for oid in sorted(opt_ids):
        title = str(title_map.get(oid) or oid)
        kind = _kind_for(oid, form_id=form_id)
        optional_rows.append(
            {
                "op_id": oid,
                "title": title,
                "kind": kind,
                "required": False,
                "risk_class": _risk_class(oid, title, kind),
                "lane": "optional",
            }
        )
    return {
        "required": required_rows,
        "optional": optional_rows,
        "required_ids": sorted(req),
        "optional_ids": sorted(opt_ids),
        "required_total": len(required_rows),
        "optional_total": len(optional_rows),
    }


def is_full_fire_enabled(*, capture_mode: str | None = None) -> bool:
    """
    功能：是否全量开火。
    业务含义：默认关（read_only）；仅 capture_mode=full_capture 或显式环境打开。
    优先级：显式 capture_mode → ARW_CAPTURE_FULL_FIRE（无 mode 时）→ 默认 false。
    """
    if capture_mode is not None and str(capture_mode).strip() != "":
        return normalize_capture_mode(capture_mode) == "full_capture"
    raw = str(os.environ.get("ARW_CAPTURE_FULL_FIRE", "") or "").strip().lower()
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return False


__all__ = [
    "build_checklist",
    "is_full_fire_enabled",
    "lane_for_op",
    "normalize_capture_mode",
    "required_op_ids",
]
