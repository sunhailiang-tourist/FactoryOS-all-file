# -*- coding: utf-8 -*-
"""
resource_map · Inject（M1 缺则补 / M3 字段标注）。

作用：合并 op_manifest；给 units 写 field_notes；不升 blocker、不改 binding。
业务关联：G12/A14；G9/A7；禁止 explicit 整表替换丢预核。
上游：ensure 返回 patch；reverse_jobs 挂钩。
下游：run_web_rea_orchestrate / write_capability_units。
关联文档：FD §5；策略 L6。
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


def build_op_manifest_patch(op_hints: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """
    功能：pack.op_hints → op_manifest_patch（可无 selector）。
    业务含义：REA 无选择器可跳过 scenario，属预期（L5）。
    """
    out: list[dict[str, Any]] = []
    for h in op_hints or []:
        if not isinstance(h, dict):
            continue
        oid = str(h.get("op_id") or "").strip()
        title = str(h.get("title") or oid).strip()
        if not oid and not title:
            continue
        out.append(
            {
                "op_id": oid or title,
                "title": title or oid,
                "text": str(h.get("text") or title or oid),
                "selector": None,
            }
        )
    return out


def _base_from_checked(r1_dir: Path) -> list[dict[str, Any]]:
    """功能：与 web_orchestrate 无 explicit 时逻辑一致的 checked_actions 投影。"""
    path = Path(r1_dir) / "checked_actions.json"
    if not path.is_file():
        return []
    try:
        checked = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    rows = checked.get("parallel_actions") or []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        oid = str(row.get("id") or row.get("op_id") or "").strip()
        title = str(row.get("title") or row.get("name") or oid).strip()
        if not oid and not title:
            continue
        out.append(
            {
                "op_id": oid or title,
                "title": title or oid,
                "selector": row.get("selector"),
                "role": row.get("role"),
                "text": row.get("text") or title,
                "steps": row.get("steps"),
            }
        )
    return out


def merge_op_manifest(
    *,
    r1_dir: Path,
    patch: list[dict] | None,
) -> list[dict]:
    """
    功能：checked_actions 投影 ∪ patch（按 op_id 缺则补；已存在不覆盖 selector）。
    业务含义：禁止把 patch 直接当 explicit= 整表替换（G12/A14）。
    观察候选：仅补空的 text/selector/role（不定案、不扩新 op）。
    """
    base = _base_from_checked(r1_dir)
    index: dict[str, dict[str, Any]] = {}
    for row in base:
        oid = str(row.get("op_id") or "")
        if oid:
            index[oid] = dict(row)
    for p in patch or []:
        if not isinstance(p, dict):
            continue
        oid = str(p.get("op_id") or "").strip()
        if not oid:
            continue
        if oid not in index:
            index[oid] = {
                "op_id": oid,
                "title": str(p.get("title") or oid),
                "text": str(p.get("text") or p.get("title") or oid),
                "selector": p.get("selector"),
                "role": p.get("role"),
                "steps": p.get("steps"),
            }
        # 已存在：保留 selector/role/steps
    # 观察回写：只补 clickable 空位
    obs_path = Path(r1_dir) / "web_rea" / "v1" / "observe_candidates.json"
    if obs_path.is_file():
        try:
            obs = json.loads(obs_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            obs = {}
        for cand in (obs.get("items") or obs.get("candidates") or []) if isinstance(obs, dict) else []:
            if not isinstance(cand, dict) or not cand.get("source_ref"):
                continue
            oid = str(cand.get("op_id") or "").strip()
            if not oid or oid not in index:
                continue
            row = index[oid]
            for key in ("text", "selector", "role"):
                if not row.get(key) and cand.get(key):
                    row[key] = cand.get(key)
    return list(index.values())


def annotate_units_fields(
    units: list[dict],
    field_allowlist: list[dict] | None,
) -> list[dict]:
    """
    功能：浅拷贝 unit，写入 evidence.field_notes；不改 api_binding / 金样 / blocker。
    业务含义：M3 只标注不挡门（G9/A7）。
    """
    allow = [x for x in (field_allowlist or []) if isinstance(x, dict)]
    tables = sorted({str(x.get("table") or "") for x in allow if x.get("table")})
    note = {
        "tables": tables,
        "field_count": len(allow),
        "source": "resource_map",
    }
    out: list[dict[str, Any]] = []
    for u in units or []:
        if not isinstance(u, dict):
            continue
        row = copy.deepcopy(u)
        ev = row.get("evidence")
        if not isinstance(ev, dict):
            ev = {}
            row["evidence"] = ev
        if allow:
            ev["field_notes"] = note
        out.append(row)
    return out


__all__ = [
    "annotate_units_fields",
    "build_op_manifest_patch",
    "merge_op_manifest",
]
