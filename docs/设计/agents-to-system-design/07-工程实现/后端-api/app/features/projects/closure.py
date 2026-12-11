# -*- coding: utf-8 -*-
"""
项目逆向 · R5 结案口径（full / slice · progressive≡slice）。

作用：解析 closure_mode；过滤 slice 单元；计算 suggested_closure（只读建议）。
业务关联：FD-CORR-v1.2.1 §6；默认 slice（覆盖平台 FD 旧默认 full）。
上游：controller/service R5 可选 body；gap_ledger.summary。
下游：run_r5_code_and_live_verify 门禁段。
关联文档：REA-资料切片与活证印证闭环-功能开发技术文档-FD。
绝对门禁：suggested 绝不单独改相位；slice 文案禁「整叶完成」。
"""
from __future__ import annotations

import os
from typing import Any


def _env_closure_default() -> str:
    raw = str(os.environ.get("ARW_CLOSURE_DEFAULT", "") or "").strip().lower()
    if raw in {"full", "slice"}:
        return raw
    return "slice"


def _normalize_mode(mode: str) -> str | None:
    m = str(mode or "").strip().lower()
    if m == "progressive":
        return "slice"
    if m in {"full", "slice"}:
        return m
    return None


def resolve_closure_mode(
    *,
    request_body: dict | None = None,
    job_payload: dict | None = None,
    capture_mode: str | None = None,
) -> str:
    """
    功能：解析 closure_mode。
    优先级：request body → job payload →（full_capture 默认 full）→ ARW_CLOSURE_DEFAULT → slice。
    业务含义：CI-A.7 / F3；read_only 保持 slice 缺省。
    """
    for src in (request_body, job_payload):
        if not isinstance(src, dict):
            continue
        norm = _normalize_mode(str(src.get("closure_mode") or ""))
        if norm:
            return norm
        if capture_mode is None and src.get("capture_mode"):
            capture_mode = str(src.get("capture_mode") or "")
    try:
        from app.features.resource_map.checklist import normalize_capture_mode

        if normalize_capture_mode(capture_mode) == "full_capture":
            return "full"
    except Exception:  # noqa: BLE001
        pass
    return _env_closure_default()


def suggested_closure_from_ledger(ledger: dict | None) -> str:
    """功能：只读建议；无则 unknown。"""
    if not isinstance(ledger, dict):
        return "unknown"
    summary = ledger.get("summary") if isinstance(ledger.get("summary"), dict) else {}
    sug = str(summary.get("suggested_closure") or "").strip().lower()
    if sug in {"full", "slice", "unknown"}:
        return sug
    return "unknown"


def filter_units_for_closure(
    units: list[dict],
    *,
    closure_mode: str,
    slice_unit_ids: list[str] | None,
    count_noop: bool = False,
) -> list[dict]:
    """
    功能：按结案口径筛选单元。
    full → 原列表（调用方仍走现网硬门）。
    slice → 按 ids；空 ids 则取已 unit_verified 且非 noop。
    """
    rows = [u for u in (units or []) if isinstance(u, dict)]
    mode = _normalize_mode(str(closure_mode or "")) or "slice"
    if mode != "slice":
        return rows
    ids = [str(x).strip() for x in (slice_unit_ids or []) if str(x).strip()]
    if ids:
        idset = set(ids)
        return [
            u
            for u in rows
            if str(u.get("unit_id") or u.get("id") or u.get("op_id") or "") in idset
        ]
    out: list[dict] = []
    for u in rows:
        status = str(u.get("status") or u.get("unit_status") or "")
        if status != "unit_verified":
            continue
        evidence = u.get("evidence") if isinstance(u.get("evidence"), dict) else {}
        binding = evidence.get("api_binding") if isinstance(evidence.get("api_binding"), dict) else {}
        mode_b = str(binding.get("mode") or "").lower()
        oid = str(u.get("op_id") or u.get("unit_id") or "").lower()
        is_noop = mode_b == "noop" or oid == "noop"
        if is_noop and not count_noop:
            continue
        out.append(u)
    return out


def gap_pending_ops(ledger: dict | None) -> list[str]:
    """功能：仍需取证的 op_id 列表（摘要用）。"""
    if not isinstance(ledger, dict):
        return []
    out: list[str] = []
    for op in ledger.get("ops") or []:
        if not isinstance(op, dict):
            continue
        if str(op.get("next_action") or "") in {
            "capture_scenario",
            "recapture",
            "observe",
            "manual_har",
        }:
            oid = str(op.get("op_id") or "").strip()
            if oid:
                out.append(oid)
    return out


__all__ = [
    "filter_units_for_closure",
    "gap_pending_ops",
    "resolve_closure_mode",
    "suggested_closure_from_ledger",
]
