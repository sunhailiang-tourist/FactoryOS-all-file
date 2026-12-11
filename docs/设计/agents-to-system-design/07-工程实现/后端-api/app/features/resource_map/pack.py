# -*- coding: utf-8 -*-
"""
resource_map · Pack / Report / 指纹 / 原子写盘。

作用：仅 validated 进 pack；算 coverage；写 proposals/pack/report。
业务关联：产物合同；S0/S1_partial/S1；A15 输入侧指纹。
上游：ensure；下游：inject / artifacts。
关联文档：FD §3.5–3.6 / §6。
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.resource_map import openapi_index, reasons, sql_index

VIA_OK = frozenset({"auto_fetch", "auto_export", "proposer", "meta"})
FIELD_LIMIT = 512


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any] | list[Any]) -> None:
    """
    功能：原子写 JSON（tmp → replace）。
    业务含义：防止半截文件；UTF-8 + indent=2 + 末尾换行。
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def compute_source_fingerprint(
    *,
    object_keys: dict[str, str],
    project_root: Path,
) -> str:
    """
    功能：输入侧 source_fingerprint（早停用）。
    业务含义：不含本轮 proposals/升格表名（FD §6）。
    """
    apis = openapi_index.load_apis(project_root)
    tables = sql_index.load_table_names(project_root)
    metas = [
        str(a.get("id") or "")
        for a in apis
        if a.get("kind") == "business_meta"
    ]
    blob = {
        "object_keys": dict(sorted((object_keys or {}).items())),
        "openapi": openapi_index.catalog_digest(apis),
        "tables": sql_index.tables_digest(tables),
        "business_meta_ids": sorted(metas),
    }
    raw = json.dumps(blob, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def compute_coverage(pack: dict[str, Any], *, object_keys: dict[str, str] | None = None) -> dict[str, Any]:
    """
    功能：S0 / S1_partial / S1 + 用户感知文案 + channels_miss。
    """
    op_hints = pack.get("op_hints") or []
    fields = pack.get("field_allowlist") or []
    op_ok = len(op_hints) >= 1
    field_ok = len(fields) >= 1
    if op_ok and field_ok:
        state, aligned, display = "S1", True, "已对齐"
    elif op_ok or field_ok:
        state, aligned, display = "S1_partial", False, "部分对齐"
    else:
        state, aligned, display = "S0", False, "未对齐"
    channels_hit: list[str] = []
    if op_ok:
        channels_hit.append("openapi")
    if field_ok:
        channels_hit.append("sql_schema")
    channels_miss: list[str] = []
    if object_keys:
        if not op_ok:
            channels_miss.append("openapi")
        if not field_ok:
            channels_miss.append("sql_schema")
    missing_hint = ",".join(channels_miss) if channels_miss else ""
    return {
        "state": state,
        "aligned": aligned,
        "display": display,
        "channels_hit": channels_hit,
        "channels_miss": channels_miss,
        "missing_hint": missing_hint,
    }


def build_pack(
    *,
    project_id: str,
    leaf: dict[str, Any],
    promoted: list[dict],
    project_root: Path,
) -> dict:
    """
    功能：由 validated 提案构建 pack（剥离可调用 path）。
    业务含义：op_hints / field_allowlist 均须带 source_ref（G6）。
    """
    object_keys = leaf.get("object_keys") if isinstance(leaf.get("object_keys"), dict) else {}
    op_hints: list[dict[str, Any]] = []
    validated_tables: list[str] = []
    reasons_out: list[str] = []

    for p in promoted or []:
        if not isinstance(p, dict) or p.get("status") != "validated":
            continue
        kind = p.get("kind")
        value = p.get("value") if isinstance(p.get("value"), dict) else {}
        sr = p.get("source_ref") if isinstance(p.get("source_ref"), dict) else {}
        # 补 via 默认
        if sr and sr.get("via") not in VIA_OK:
            sr = dict(sr)
            sr["via"] = "proposer"
        if kind == "op_hint":
            op_hints.append(
                {
                    "op_id": str(value.get("op_id") or ""),
                    "title": str(value.get("title") or value.get("op_id") or ""),
                    "text": str(value.get("text") or value.get("title") or value.get("op_id") or ""),
                    "source_ref": sr,
                }
            )
        elif kind == "table":
            tn = str(value.get("table_name") or "")
            if tn:
                validated_tables.append(tn)

    field_allowlist: list[dict[str, Any]] = []
    truncated = False
    if validated_tables:
        cols_map = sql_index.load_columns_for_tables(project_root, validated_tables, limit_per_table=FIELD_LIMIT)
        for tn in validated_tables:
            real = sql_index.resolve_existing(project_root, tn) or tn
            cols = cols_map.get(real) or cols_map.get(tn) or []
            if len(cols) >= FIELD_LIMIT:
                truncated = True
            for cn in cols:
                field_allowlist.append(
                    {
                        "name": cn,
                        "table": real,
                        "confidence": "medium",
                        "source_ref": {
                            "channel": "sql_schema",
                            "rel_path": f"完整sql库表结构/columns.json",
                            "locator": f"{real}.{cn}",
                            "via": "proposer",
                        },
                    }
                )
    if truncated:
        reasons_out.append(reasons.FIELDS_TRUNCATED)

    pack: dict[str, Any] = {
        "schema": "arw.resource_map.pack.v1",
        "project_id": project_id,
        "leaf": {
            "node_id": str(leaf.get("node_id") or ""),
            "object_keys": dict(object_keys or {}),
            "display_name": str(leaf.get("display_name") or ""),
        },
        "op_hints": op_hints,
        "field_allowlist": field_allowlist,
        "rea_inject": {"forbid_openapi_path_binding": True},
        "sql_match": {
            "strategy": "proposed_existence",
            "tables_hit": sorted(set(validated_tables)),
        },
        "reasons": reasons_out,
    }
    pack["coverage"] = compute_coverage(pack, object_keys=object_keys or {})
    if pack["coverage"].get("state") != "S0" or op_hints or field_allowlist:
        if reasons.PACK_OK not in pack["reasons"]:
            pack["reasons"].append(reasons.PACK_OK)
    return pack


def build_report(
    *,
    fingerprint: str,
    autofill: list[dict[str, Any]],
    promoted: list[dict],
    contradictions: list[dict],
    coverage: dict[str, Any],
    extra_reasons: list[str] | None = None,
) -> dict:
    """
    功能：构建 report.json。
    """
    stats = {"proposed": 0, "validated": 0, "rejected": 0, "unresolved": 0}
    reason_list: list[str] = []
    for p in promoted or []:
        stats["proposed"] += 1
        st = str(p.get("status") or "")
        if st in stats:
            stats[st] += 1
        r = str(p.get("reason") or "").strip()
        if r and r not in reason_list:
            reason_list.append(r)
    for step in autofill or []:
        r = str(step.get("reason") or "").strip()
        if r and r not in reason_list:
            reason_list.append(r)
    for r in extra_reasons or []:
        if r and r not in reason_list:
            reason_list.append(r)
    return {
        "schema": "arw.resource_map.report.v1",
        "updated_at": _utc_now(),
        "source_fingerprint": fingerprint,
        "autofill": list(autofill or []),
        "promote_stats": stats,
        "contradictions": list(contradictions or []),
        "reasons": reason_list,
        "coverage": coverage,
    }


def out_dir_for_leaf(leaf_dir: Path) -> Path:
    """功能：叶 先验/资源图/v1 目录。"""
    from app.platform.workspace import leaf_resource_map_v1_dir

    return leaf_resource_map_v1_dir(leaf_dir)


__all__ = [
    "VIA_OK",
    "atomic_write_json",
    "build_pack",
    "build_report",
    "compute_coverage",
    "compute_source_fingerprint",
    "out_dir_for_leaf",
]
