# -*- coding: utf-8 -*-
"""
先验资料台 · E4 R1 软读 / E5 CT 软注入。

作用：主链旁路；旗 off ≡ skipped；异常只记 artifacts，禁止 raise 打穿。
业务关联：锁定 §2.3 · §5；对齐 Web-REA 软依赖。
上游：reverse_jobs R1 / R5。
下游：叶 先验/假设.json（只读）。
门禁：坏 JSON / IO 错误一律 soft_fail，禁止 re-raise。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.features.projects import prior_config
from app.features.projects.prior_paths import (
    flags_json_path,
    prior_root_for_label,
    resolve_system_label,
)
from app.platform.workspace import leaf_hypotheses_path


def _flags_for_project(project_id: str):
    try:
        label = resolve_system_label(project_id)
        return flags_json_path(prior_root_for_label(label, create=False))
    except Exception:  # noqa: BLE001
        return None


def soft_read_hypotheses_for_r1(
    *,
    project_id: str,
    leaf_dir: Path,
    artifacts: dict[str, Any],
) -> dict[str, Any]:
    """
    功能：R1 旁路读叶 hypotheses；写入 artifacts 摘要。
    返回：{skipped|ok|soft_fail, ...}；永不抛到调用方（坏 JSON/IO → soft_fail）。
    """
    flags_path = _flags_for_project(project_id)
    if not prior_config.is_prior_r1_consume_enabled(flags_path=flags_path):
        artifacts["prior_r1_skipped"] = "r1_consume_disabled"
        return {"skipped": True, "reason": "r1_consume_disabled"}
    path = leaf_hypotheses_path(leaf_dir)
    if not path.is_file():
        artifacts["prior_r1_skipped"] = "no_hypotheses"
        return {"skipped": True, "reason": "no_hypotheses"}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        artifacts["prior_error"] = type(exc).__name__
        artifacts["prior_r1_soft_fail"] = "hypotheses_unreadable"
        return {"skipped": False, "ok": False, "soft_fail": True, "reason": type(exc).__name__}
    if not isinstance(data, dict):
        artifacts["prior_error"] = "TypeError"
        artifacts["prior_r1_soft_fail"] = "hypotheses_not_object"
        return {"skipped": False, "ok": False, "soft_fail": True, "reason": "not_object"}
    hyps = [h for h in (data.get("hypotheses") or []) if isinstance(h, dict)]
    # 不直写 binding；仅暴露给 artifacts / 后续 manifest 拼装位
    summary = {
        "count": len(hyps),
        "confirmed": sum(1 for h in hyps if h.get("status") == "confirmed"),
        "hypothesis": sum(1 for h in hyps if h.get("status") in {"hypothesis", "observed_doc"}),
    }
    artifacts["prior_hypotheses"] = str(path)
    artifacts["prior_r1_summary"] = summary
    return {"skipped": False, "ok": True, "summary": summary, "path": str(path)}


def soft_collect_confirmed_for_ct(
    *,
    project_id: str,
    leaf_dir: Path,
    artifacts: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    功能：R5 旁路收集 confirmed 规则行；旗 off → []；坏 JSON → [] + artifact。
    """
    flags_path = _flags_for_project(project_id)
    if not prior_config.is_prior_ct_inject_enabled(flags_path=flags_path):
        artifacts["prior_ct_skipped"] = "ct_inject_disabled"
        return []
    path = leaf_hypotheses_path(leaf_dir)
    if not path.is_file():
        artifacts["prior_ct_skipped"] = "no_hypotheses"
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        artifacts["prior_ct_error"] = type(exc).__name__
        artifacts["prior_ct_soft_fail"] = "hypotheses_unreadable"
        return []
    if not isinstance(data, dict):
        artifacts["prior_ct_error"] = "TypeError"
        return []
    confirmed = [
        h
        for h in (data.get("hypotheses") or [])
        if isinstance(h, dict) and h.get("status") == "confirmed"
    ]
    artifacts["prior_ct_confirmed_count"] = len(confirmed)
    return confirmed


def merge_confirmed_into_ct_draft(
    ct_draft: dict[str, Any] | None,
    confirmed: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    功能：把 confirmed 规则合并进 CT 草稿字段（不覆盖已有非空主语义时可追加）。
    """
    draft = dict(ct_draft or {})
    cans = list(draft.get("what_it_can_do") or [])
    cannots = list(draft.get("what_it_cannot_do") or [])
    negatives = list((draft.get("exports_for_ai") or {}).get("negative_examples") or [])
    refs = list(draft.get("evidence_refs") or [])
    for h in confirmed:
        stmt = str(h.get("statement") or h.get("op_name") or h.get("object") or "").strip()
        kind = str(h.get("kind") or "")
        if kind in {"ban", "negative"} and stmt:
            cannots.append(stmt)
            negatives.append(stmt)
        elif stmt:
            cans.append(stmt)
        ref = h.get("source_ref") or {}
        if isinstance(ref, dict) and ref.get("doc_id"):
            refs.append(str(ref.get("doc_id")))
    exports = dict(draft.get("exports_for_ai") or {})
    exports["negative_examples"] = negatives[:40]
    draft["what_it_can_do"] = cans[:40]
    draft["what_it_cannot_do"] = cannots[:40]
    draft["exports_for_ai"] = exports
    draft["evidence_refs"] = refs[:40]
    draft["prior_ct_injected"] = True
    return draft
