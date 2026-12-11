"""
先验 vs 摸路对比。

作用：落盘 prior_compare.json；冲突诚实点名；不改摸路 success。
业务关联：FD-BU-UPSTREAM M-Compare · U5。
上游：摸路 completed 后。
下游：资料库 Tab / 工作台。
关联文档：browser-use上游打通 FD-v1.0.2 §9。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapters.browser_use.paths import normalize_leaf_dir

PRIOR_COMPARE_REL = "browser_use/v1/prior_compare.json"


def write_prior_compare(
    leaf_dir: str | Path,
    *,
    trace: dict[str, Any],
    expect_intents: list[str] | None = None,
    expect_controls: list[str] | None = None,
) -> Path:
    """
    功能：写 prior_compare.json。

    业务含义：match/partial/conflict/skipped；conflicts 诚实点名。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    out_path = leaf / PRIOR_COMPARE_REL
    out_path.parent.mkdir(parents=True, exist_ok=True)

    intents = [str(x).strip() for x in (expect_intents or []) if str(x).strip()]
    controls = [str(x).strip() for x in (expect_controls or []) if str(x).strip()]
    if not intents and not controls:
        doc = {
            "schema_version": "bu.prior_compare.v1",
            "leaf_ref": dict(trace.get("leaf_ref") or {}),
            "status": "skipped",
            "items": [],
            "conflicts": [],
            "skipped_reason": "no_expect_intents_or_controls",
        }
        out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
        return out_path

    from adapters.browser_use.qualify import resolve_step_crud_intent

    steps = trace.get("steps") if isinstance(trace.get("steps"), list) else []
    found_intents = {
        resolve_step_crud_intent(s)
        for s in steps
        if isinstance(s, dict) and s.get("ok") is True
    }
    found_intents.discard("")
    # 去掉非 CRUD 噪声
    found_intents = {x for x in found_intents if x in {"read", "create", "update", "delete"}}
    ctrl_names = {
        str(c.get("name") or "").strip()
        for c in (trace.get("controls_found") or [])
        if isinstance(c, dict) and c.get("name")
    }

    items: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    for intent in intents:
        found = intent in found_intents
        verdict = "match" if found else "missing"
        item = {
            "kind": "intent",
            "expect": intent,
            "found": found,
            "verdict": verdict,
        }
        items.append(item)
        if not found:
            conflicts.append(
                {
                    "kind": "intent",
                    "expect": intent,
                    "found": None,
                    "detail": f"期望意图 {intent} 在 steps 终态成功中未出现",
                }
            )

    for name in controls:
        found = name in ctrl_names or any(name in n for n in ctrl_names)
        verdict = "match" if found else "missing"
        item = {
            "kind": "control",
            "expect": name,
            "found": found,
            "verdict": verdict,
        }
        items.append(item)
        if not found:
            conflicts.append(
                {
                    "kind": "control",
                    "expect": name,
                    "found": None,
                    "detail": f"期望控件「{name}」未在 controls_found.name 中命中",
                }
            )

    if not items:
        status = "skipped"
    elif conflicts and any(i["verdict"] == "match" for i in items):
        status = "partial"
    elif conflicts:
        status = "conflict"
    else:
        status = "match"

    doc = {
        "schema_version": "bu.prior_compare.v1",
        "leaf_ref": dict(trace.get("leaf_ref") or {}),
        "status": status,
        "items": items,
        "conflicts": conflicts,
        "skipped_reason": None,
    }
    out_path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path
