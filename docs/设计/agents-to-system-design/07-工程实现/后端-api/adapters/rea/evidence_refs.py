# -*- coding: utf-8 -*-
"""
Web-REA · Evidence 引用归一（§13.E1）。

作用：将 CLI 返回 / 本地路径归一为 evidence_ref；收集 limitations。
业务关联：FD-v1.2.2 §13.1.3；禁止空引用标 captured。
上游：web_orchestrate 主动档成功/部分成功。
下游：ledger / plan / report.active.per_op。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any


def build_evidence_ref(
    *,
    parsed: dict | None,
    local_paths: list[str] | None = None,
    limitations: list[str] | None = None,
) -> dict[str, Any] | None:
    """
    功能：构造 evidence_ref；无任何 id/path → None。
    """
    evidence_id = None
    parent_id = None
    lims = [str(x) for x in (limitations or []) if str(x).strip()]
    if isinstance(parsed, dict):
        evidence_id = parsed.get("evidence_id") or parsed.get("id")
        ev = parsed.get("evidence")
        if not evidence_id and isinstance(ev, dict):
            evidence_id = ev.get("id") or ev.get("evidence_id")
        parent_id = parsed.get("parent_evidence_id") or parsed.get("parent_id")
        # 从 omissions 抽 limitation
        omissions = parsed.get("omissions") or (parsed.get("events") or {}).get("omissions")
        if isinstance(omissions, dict):
            by_kind = omissions.get("by_kind") or {}
            if isinstance(by_kind, dict) and by_kind.get("network-content"):
                lims.append("response_body_unavailable_over_limit")
        for key in ("limitations", "limitation"):
            val = parsed.get(key)
            if isinstance(val, list):
                lims.extend(str(x) for x in val if x)
            elif isinstance(val, str) and val.strip():
                lims.append(val.strip())
    paths = [str(p) for p in (local_paths or []) if str(p).strip()]
    # 过滤不存在的本地路径仍保留字符串（Job 可能稍后写出）
    if not evidence_id and not paths:
        return None
    kind = "rea_evidence_id" if evidence_id else "local_path"
    return {
        "kind": kind,
        "evidence_id": str(evidence_id) if evidence_id else None,
        "parent_evidence_id": str(parent_id) if parent_id else None,
        "local_paths": paths,
        "limitations": sorted(set(lims)),
    }


def has_usable_response_body(evidence_ref: dict | None, *, parsed: dict | None = None) -> bool:
    """
    功能：判定是否具备可用于金样/AgentEnv 的响应体。
    业务含义：仅有 metadata / unavailable → False。
    """
    if isinstance(evidence_ref, dict):
        lims = evidence_ref.get("limitations") or []
        bad = {
            "response_body_unavailable_over_limit",
            "missing_response_body",
            "body_over_limit",
        }
        if any(str(x) in bad for x in lims):
            return False
        if evidence_ref.get("local_paths") or evidence_ref.get("evidence_id"):
            # 有本地 HAR 时进一步由调用方用 gold/har 判断；此处默认 True 除非 limitations
            return True
    if isinstance(parsed, dict):
        # 粗检：显式 unavailable
        blob = str(parsed)[:5000].lower()
        if "unavailable" in blob and "network" in blob:
            return False
    return False


def local_paths_exist(evidence_ref: dict | None) -> bool:
    if not isinstance(evidence_ref, dict):
        return False
    for p in evidence_ref.get("local_paths") or []:
        if Path(str(p)).is_file():
            return True
    return False


__all__ = ["build_evidence_ref", "has_usable_response_body", "local_paths_exist"]
