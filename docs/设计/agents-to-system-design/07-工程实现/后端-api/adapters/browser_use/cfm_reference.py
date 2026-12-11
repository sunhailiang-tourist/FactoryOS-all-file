"""
CFM 摸路参考包投影（WP3）。

作用：真实层+建议层浅投影；禁止逐步剧本键；截断标记。
业务关联：FD-BU-CFM §7.4 · AC-CFM-07。
上游：Compile/Enrich/Align。
下游：能力图/摸路参考.json · Brief 浅取。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_io import (
    EXPLORE_REFERENCE_NAME,
    atomic_write_json,
    ensure_cfm_dir,
    load_prior_map,
    read_json,
    CFM_REL,
    AI_SUGGESTIONS_NAME,
    GAP_SET_NAME,
)
from adapters.browser_use.cfm_schemas import (
    SCHEMA_EXPLORE_REFERENCE,
    explore_reference_forbidden_keys,
)
from adapters.browser_use.config import (
    cfm_ref_ai_cap_max,
    cfm_ref_field_hint_max,
    cfm_ref_include_ai,
    cfm_ref_real_cap_max,
)
from adapters.browser_use.paths import normalize_leaf_dir


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_explore_reference(
    leaf_dir: str | Path,
    *,
    prior_map: dict[str, Any] | None = None,
    ai_suggestions: dict[str, Any] | None = None,
    gaps: list[dict[str, Any]] | None = None,
    field_hints: list[str] | None = None,
    single_gap_id: str | None = None,
    write: bool = True,
) -> dict[str, Any]:
    """
    功能：组装摸路参考包（非逐步剧本）。

    参数 single_gap_id：补跑时只突出一条缺口。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    prior = prior_map or load_prior_map(leaf) or {"capabilities": [], "leaf_ref": {}}
    if ai_suggestions is None:
        ai_suggestions = read_json(leaf / "browser_use" / "v1" / CFM_REL / AI_SUGGESTIONS_NAME) or {
            "capabilities": []
        }
    if gaps is None:
        gap_doc = read_json(leaf / "browser_use" / "v1" / CFM_REL / GAP_SET_NAME) or {}
        gaps = list(gap_doc.get("gaps") or []) if isinstance(gap_doc, dict) else []

    real_caps = []
    for c in prior.get("capabilities") or []:
        if not isinstance(c, dict):
            continue
        if c.get("scope") == "infra_or_noise":
            continue
        real_caps.append(
            {
                "capability_id": c.get("capability_id"),
                "display": c.get("display"),
                "role_in_flow": c.get("role_in_flow"),
                "priority": c.get("priority") or "optional",
            }
        )
    real_max = cfm_ref_real_cap_max()
    truncated = False
    if len(real_caps) > real_max:
        # required 优先
        real_caps.sort(key=lambda x: 0 if x.get("priority") == "required" else 1)
        real_caps = real_caps[:real_max]
        truncated = True

    suggested = []
    if cfm_ref_include_ai():
        for c in ai_suggestions.get("capabilities") or []:
            if not isinstance(c, dict):
                continue
            en = c.get("enrichment") if isinstance(c.get("enrichment"), dict) else {}
            suggested.append(
                {
                    "capability_id": c.get("capability_id"),
                    "display": c.get("display"),
                    "confidence": en.get("confidence"),
                    "gap_reason": en.get("gap_reason"),
                }
            )
        ai_max = cfm_ref_ai_cap_max()
        if len(suggested) > ai_max:
            suggested = suggested[:ai_max]
            truncated = True

    open_gaps = []
    for g in gaps or []:
        if not isinstance(g, dict):
            continue
        if single_gap_id and str(g.get("gap_id")) != str(single_gap_id):
            continue
        open_gaps.append(
            {
                "gap_id": g.get("gap_id"),
                "capability_id": g.get("capability_id"),
                "display": g.get("display") or g.get("capability_id"),
                "priority": g.get("priority"),
            }
        )
        if single_gap_id:
            break

    hints = list(field_hints or [])
    fh_max = cfm_ref_field_hint_max()
    if len(hints) > fh_max:
        hints = hints[:fh_max]
        truncated = True

    digest = []
    for n in ai_suggestions.get("insufficiency_notes") or []:
        if isinstance(n, dict) and n.get("text"):
            digest.append(str(n["text"]))
        elif isinstance(n, str) and n.strip():
            digest.append(n.strip())

    doc = {
        "schema_version": SCHEMA_EXPLORE_REFERENCE,
        "leaf_ref": dict(prior.get("leaf_ref") or {}),
        "object_key_hint": None,
        "real_capabilities": real_caps,
        "suggested_capabilities": suggested,
        "insufficiency_digest": digest[:12],
        "field_hints": hints,
        "open_gaps": open_gaps,
        "policy": {
            "phases": ["enter", "enumerate", "crud"],
            "max_steps": 0,
            "allow_mutations": True,
        },
        "truncated": truncated,
        "generated_at": _now(),
    }
    bad = explore_reference_forbidden_keys(doc)
    if bad:
        raise ValueError(f"摸路参考含禁止键: {bad}")

    if write:
        d = ensure_cfm_dir(leaf)
        atomic_write_json(d / EXPLORE_REFERENCE_NAME, doc)
    return doc


def merge_ref_into_brief_hints(brief: dict[str, Any], ref: dict[str, Any]) -> dict[str, Any]:
    """
    功能：把参考包短名单浅并入 Brief.hints（截断）。

    业务含义：不倾倒全图；不写入逐步剧本。
    """
    out = dict(brief)
    hints = list(out.get("hints") or [])
    for c in (ref.get("real_capabilities") or [])[:8]:
        if isinstance(c, dict) and c.get("display"):
            h = f"参考能力：{c['display']}"
            if h not in hints:
                hints.append(h)
    for g in (ref.get("open_gaps") or [])[:3]:
        if isinstance(g, dict) and g.get("display"):
            h = f"待补验：{g['display']}"
            if h not in hints:
                hints.append(h)
    out["hints"] = hints[:12]
    return out
