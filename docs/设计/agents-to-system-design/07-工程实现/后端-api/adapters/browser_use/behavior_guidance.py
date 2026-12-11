"""
REA 行为指引投影（bu.rea_handoff.v1）。

作用：合格 L1 → 结构化指引；替换 staging dump 达标态。
业务关联：FD-BU-UPSTREAM M-Handoff · 策略 §0.4。
上游：摸路合格后 · 开逆前 ensure。
下游：rea_transfer/handoff.json（REA 只读）。
关联文档：browser-use上游打通 FD-v1.0.2 §8。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from adapters.browser_use.explore_brief import strip_secrets
from adapters.browser_use.paths import normalize_leaf_dir
from adapters.browser_use.qualify import (
    EXPLORE_TRACE_REL,
    HANDOFF_REL,
    qualify_leaf_l1,
)
from adapters.browser_use.config import rea_transfer_leaf_dir

_GUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def _is_volatile_locator(loc: dict[str, Any]) -> bool:
    if any(k.startswith("backendNodeId") for k in loc):
        return True
    sel = str(loc.get("selector") or loc.get("css") or "")
    if _GUID_RE.search(sel) or "nth-of-type" in sel:
        return True
    return False


def _nav_hints(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for s in steps:
        if not isinstance(s, dict):
            continue
        intent = str(s.get("intent") or "")
        phase = str(s.get("phase") or "")
        if intent not in {"enter", "navigate", "login"} and "enter" not in phase and "nav" not in phase:
            if intent != "enter":
                continue
        text = " ".join(
            x for x in [str(s.get("action") or ""), str(s.get("note") or "")] if x
        ).strip()
        # 剔 backendNodeId 数字串
        text = re.sub(r"backendNodeId\s*\d+", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        hint: dict[str, Any] = {
            "step_id": s.get("step_id"),
            "text": text[:240],
            "intent": intent or "enter",
        }
        loc = s.get("locator") if isinstance(s.get("locator"), dict) else {}
        if loc and not _is_volatile_locator(loc):
            # 稳定选择器策略：仅保留语义字段
            stable = {
                k: loc[k]
                for k in ("role", "name", "text", "placeholder", "title")
                if k in loc and loc[k]
            }
            if stable:
                hint["stable_selector"] = stable
        out.append(hint)
        if len(out) >= 16:
            break
    return out


def _controls_semantic(controls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for c in controls:
        if not isinstance(c, dict):
            continue
        item: dict[str, Any] = {
            "name": c.get("name") or "",
            "role": c.get("role") or "",
        }
        loc = c.get("locator") if isinstance(c.get("locator"), dict) else {}
        text = loc.get("text") or loc.get("value") or loc.get("placeholder")
        if text:
            item["text"] = text
        if loc and _is_volatile_locator(loc):
            item["weak_ref"] = {
                k: loc[k] for k in loc if str(k).startswith("backendNodeId")
            }
        out.append(item)
        if len(out) >= 40:
            break
    return out


def _mutation_constraints(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_intent: dict[str, list[dict[str, Any]]] = {}
    for s in steps:
        if not isinstance(s, dict):
            continue
        intent = str(s.get("intent") or "")
        if intent not in {"create", "update", "delete"}:
            continue
        by_intent.setdefault(intent, []).append(s)
    out: list[dict[str, Any]] = []
    for intent, seq in by_intent.items():
        failed = next((s for s in seq if s.get("ok") is False), None)
        success = next((s for s in seq if s.get("ok") is True), None)
        if failed and success:
            # recovery = 失败与成功之间的 other/unlock 步
            mid = [
                s
                for s in seq
                if s is not failed
                and s is not success
                and str(s.get("intent") or "") in {"other", intent}
            ]
            recovery = ""
            if mid:
                recovery = str(mid[0].get("action") or mid[0].get("note") or "")
            elif failed.get("note"):
                recovery = f"依据失败说明补前置：{failed.get('note')}"
            out.append(
                {
                    "intent": intent,
                    "failed_note": str(failed.get("note") or "")[:240],
                    "recovery_action": recovery[:240],
                    "success_step_id": success.get("step_id"),
                }
            )
    return out


def project_behavior_guidance(
    leaf_dir: str | Path,
    *,
    require_qualified: bool = True,
    allow_fixture: bool = False,
) -> Path | None:
    """
    功能：写 v1 handoff（仅合格时可 qualified=true）。

    返回：handoff 路径；若 require_qualified 且不合格则返回 None（不冒充）。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    gate = qualify_leaf_l1(leaf, allow_fixture=allow_fixture)
    trace_path = leaf / EXPLORE_TRACE_REL
    if not trace_path.is_file():
        return None
    try:
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(trace, dict):
        return None

    is_qualified = bool(gate.get("qualified"))
    if require_qualified and not is_qualified:
        # 开逆场景：不合格则写明确 false 草稿，禁止 v1+qualified=true 冒充
        d = rea_transfer_leaf_dir(leaf)
        draft = {
            "schema_version": "bu.rea_handoff.v1",
            "explore_trace_ref": EXPLORE_TRACE_REL,
            "leaf_ref": dict(trace.get("leaf_ref") or {}),
            "phases": list(trace.get("phases") or []),
            "qualified": False,
            "nav_path_hints": [],
            "controls_semantic": [],
            "mutation_constraints": [],
            "notes": "not_qualified_for_reverse; gate reasons="
            + ",".join(gate.get("reasons") or []),
        }
        out = d / "handoff.json"
        out.write_text(
            json.dumps(strip_secrets(draft), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return out

    steps = [s for s in (trace.get("steps") or []) if isinstance(s, dict)]
    controls = [c for c in (trace.get("controls_found") or []) if isinstance(c, dict)]
    # qualified 必须跟随门禁真值；摸路未合格不得写 true
    handoff = {
        "schema_version": "bu.rea_handoff.v1",
        "explore_trace_ref": EXPLORE_TRACE_REL,
        "leaf_ref": dict(trace.get("leaf_ref") or {}),
        "phases": list(trace.get("phases") or []),
        "qualified": is_qualified,
        "nav_path_hints": _nav_hints(steps) if is_qualified else [],
        "controls_semantic": _controls_semantic(controls) if is_qualified else [],
        "mutation_constraints": _mutation_constraints(steps) if is_qualified else [],
        "steps_projection": strip_secrets(steps),
        "controls_projection": strip_secrets(controls),
        "notes": "behavior_guidance_v1"
        if is_qualified
        else "not_qualified_for_reverse; gate reasons="
        + ",".join(gate.get("reasons") or []),
    }
    d = rea_transfer_leaf_dir(leaf)
    out = d / "handoff.json"
    out.write_text(
        json.dumps(strip_secrets(handoff), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    readme = d / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# leaf rea_transfer\n\n本目录为叶级 REA 行为指引中转；REA 只读此处，勿直抠 workspace。\n",
            encoding="utf-8",
        )
    return out


def ensure_behavior_guidance(
    leaf_dir: str | Path,
    *,
    allow_fixture: bool = False,
) -> dict[str, Any]:
    """
    功能：开逆前确保 v1 合格指引存在。

    返回：{ok, behavior_guidance_ref, gate}。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    gate = qualify_leaf_l1(leaf, allow_fixture=allow_fixture)
    if not gate.get("qualified"):
        return {
            "ok": False,
            "behavior_guidance_ref": None,
            "gate": gate,
        }
    path = project_behavior_guidance(leaf, require_qualified=True, allow_fixture=allow_fixture)
    return {
        "ok": path is not None,
        "behavior_guidance_ref": HANDOFF_REL if path else None,
        "gate": gate,
    }
