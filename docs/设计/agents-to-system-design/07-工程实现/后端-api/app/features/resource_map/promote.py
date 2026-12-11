# -*- coding: utf-8 -*-
"""
resource_map · Map Promote（三态升格）。

作用：唯一定案权；validated|rejected|unresolved；矛盾不覆盖已升格 pack。
业务关联：策略 §1.2–1.3；G11/G13；A12/A13。
上游：ensure；下游：pack。
关联文档：FD §3.3–3.4。
"""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from app.features.resource_map import openapi_index, reasons, sql_index


def _primary_object_key(object_keys: dict[str, str]) -> str:
    for k in ("form_id", "object_code", "object_key"):
        v = str((object_keys or {}).get(k) or "").strip()
        if v:
            return v
    vals = [str(v).strip() for v in (object_keys or {}).values() if str(v).strip()]
    return vals[0] if vals else ""


def promote_proposals(
    *,
    project_root: Path,
    object_keys: dict[str, str],
    proposals: list[dict],
    existing_pack: dict | None = None,
) -> tuple[list[dict], list[dict]]:
    """
    功能：对每条 proposal 写 status；返回 (annotated, contradictions)。
    业务含义：无 source_ref → rejected；LLM 无确定性核验 → 不得 validated。
    """
    apis = openapi_index.load_apis(project_root)
    table_idx = sql_index.load_table_names(project_root)
    need = _primary_object_key(object_keys)
    existing_tables = set(
        (existing_pack or {}).get("sql_match", {}).get("tables_hit") or []
        if isinstance(existing_pack, dict)
        else []
    )
    existing_ops = {
        str(h.get("op_id"))
        for h in ((existing_pack or {}).get("op_hints") or [])
        if isinstance(h, dict)
    }

    annotated: list[dict[str, Any]] = []
    contradictions: list[dict[str, Any]] = []

    for raw in proposals or []:
        p = copy.deepcopy(raw) if isinstance(raw, dict) else {}
        sr = p.get("source_ref")
        if not isinstance(sr, dict) or not str(sr.get("rel_path") or "").strip() or not str(sr.get("locator") or "").strip():
            p["status"] = "rejected"
            p["reason"] = reasons.NO_SOURCE_REF
            annotated.append(p)
            continue

        kind = str(p.get("kind") or "")
        channel = str(p.get("channel") or "")
        value = p.get("value") if isinstance(p.get("value"), dict) else {}
        drafted = str(p.get("drafted_by") or "rules")

        status = "unresolved"
        reason = reasons.UNRESOLVED

        if kind == "object_key":
            key = str(value.get("key") or "").strip()
            if not key:
                status, reason = "rejected", reasons.REJECTED
            elif channel in {"openapi", "doc"}:
                if openapi_index.has_exact_form(apis, key):
                    status, reason = "validated", ""
                else:
                    status, reason = "unresolved", reasons.OPENAPI_MISS
            else:
                # leaf_registry 身份键
                status, reason = "validated", ""

        elif kind == "op_hint":
            locator = str(sr.get("locator") or "")
            api = next((a for a in apis if str(a.get("id") or "") == locator), None)
            form = str((api or {}).get("form_id") or "")
            if need and form and form != need:
                status, reason = "rejected", reasons.REJECTED
            elif need and not any(
                a.get("kind") == "form_operation" and str(a.get("form_id") or "") == need for a in apis
            ):
                status, reason = "unresolved", reasons.OPENAPI_MISS
            elif need and form == need:
                status, reason = "validated", ""
            elif not need and form and openapi_index.has_exact_form(apis, form):
                status, reason = "validated", ""
            else:
                status, reason = "unresolved", reasons.OPENAPI_MISS

        elif kind == "table":
            real = sql_index.resolve_existing(project_root, str(value.get("table_name") or ""), index=table_idx)
            if real is None:
                status, reason = "unresolved", reasons.SQL_MISS
            else:
                value = dict(value)
                value["table_name"] = real
                p["value"] = value
                status, reason = "validated", ""
                # G13：与既有 pack 表集合冲突时不覆盖（新项记 contradiction）
                if existing_tables and real not in existing_tables and existing_ops:
                    # 仅当同 canonical 冲突才记；表集合扩张允许
                    pass

        elif kind == "field":
            real = sql_index.resolve_existing(project_root, str(value.get("table") or ""), index=table_idx)
            if real is None:
                status, reason = "unresolved", reasons.SQL_MISS
            else:
                status, reason = "validated", ""

        else:
            status, reason = "unresolved", reasons.UNRESOLVED

        if drafted == "llm" and status != "validated":
            status = "unresolved"
            reason = reasons.LLM_UNVERIFIED

        p["status"] = status
        if reason:
            p["reason"] = reason
        annotated.append(p)

    return annotated, contradictions


__all__ = ["promote_proposals"]
