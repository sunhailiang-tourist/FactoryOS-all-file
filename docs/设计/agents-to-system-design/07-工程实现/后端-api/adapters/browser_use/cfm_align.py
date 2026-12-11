"""
CFM-Align：对齐 + 缺口清单 + 覆盖率（WP4）。

作用：真实层∪建议 ⋈ 观察；强制写缺口清单；扩展 prior_compare 摘要；不改 trace.success。
业务关联：FD-BU-CFM §7.7 · AC-CFM-08/09/14。
上游：Observe 之后。
下游：能力图/对齐结果.json · 缺口清单.json。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_io import (
    AI_SUGGESTIONS_NAME,
    CFM_REL,
    FUNCTION_MAP_NAME,
    GAP_SET_NAME,
    OBSERVED_MAP_NAME,
    PRIOR_MAP_NAME,
    atomic_write_json,
    ensure_cfm_dir,
    load_prior_map,
    read_json,
)
from adapters.browser_use.cfm_observe import build_observed_map
from adapters.browser_use.cfm_schemas import SCHEMA_FUNCTION_MAP, SCHEMA_GAP_SET
from adapters.browser_use.cfm_weak_actions import is_weak_action
from adapters.browser_use.config import cfm_gap_include_ai
from adapters.browser_use.paths import normalize_leaf_dir
from adapters.browser_use.prior_compare import write_prior_compare


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _norm_id(raw: str) -> str:
    s = str(raw or "").strip()
    if s.lower().startswith("op:"):
        s = s[3:]
    return s


def _step_hits_capability(step: dict[str, Any], cap: dict[str, Any]) -> bool:
    """稳定 id / display 命中；禁止仅靠 CRUD 粗类。"""
    cid = _norm_id(str(cap.get("capability_id") or ""))
    display = str(cap.get("display") or "").strip()
    intent = str(step.get("intent") or "")
    phase = str(step.get("phase") or "")
    blob = f"{intent} {phase}"
    if cid and (cid in intent or cid.lower() in intent.lower()):
        return True
    if display and len(display) >= 2 and display in intent:
        return True
    # op 别名：Save↔保存 等不在此做业务表；靠 display/id
    return False


def _verify_cap(
    cap: dict[str, Any],
    steps: list[dict[str, Any]],
) -> tuple[str, str]:
    """
    返回 (evidence, align_result_hint)。
    禁止：仅因 CRUD 粗类覆盖而 verified_ok。
    """
    weak_hit = False
    strong_ok = False
    attempted = False
    for s in steps:
        if not isinstance(s, dict):
            continue
        if not _step_hits_capability(s, cap):
            continue
        attempted = True
        raw_intent = str(s.get("intent") or "")
        if is_weak_action(raw_intent):
            weak_hit = True
            continue
        if s.get("ok") is True:
            strong_ok = True
    if strong_ok:
        return "verified_ok", "sync"
    if weak_hit:
        return "seen", "prior_only" if cap.get("origin") == "from_prior" else "suggest_only"
    if attempted:
        return "attempted", "prior_only" if cap.get("origin") == "from_prior" else "suggest_only"
    return "hypothesized", "prior_only" if cap.get("origin") == "from_prior" else "suggest_only"


def align_cfm(
    leaf_dir: str | Path,
    *,
    trace: dict[str, Any],
    prior_map: dict[str, Any] | None = None,
    ai_suggestions: dict[str, Any] | None = None,
    expect_intents: list[str] | None = None,
    expect_controls: list[str] | None = None,
    write: bool = True,
) -> dict[str, Any]:
    """
    功能：Align + 强制缺口清单 + 扩展 compare 摘要。

    不修改 trace 内容 / success。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    prior = prior_map or load_prior_map(leaf) or {"capabilities": [], "leaf_ref": {}}
    if ai_suggestions is None:
        ai_suggestions = read_json(leaf / "browser_use" / "v1" / CFM_REL / AI_SUGGESTIONS_NAME) or {
            "capabilities": []
        }

    observed = build_observed_map(trace, leaf_dir=leaf, write=write)
    steps = [s for s in (trace.get("steps") or []) if isinstance(s, dict)]

    fm_caps: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    real_den = 0
    real_num = 0
    for c in prior.get("capabilities") or []:
        if not isinstance(c, dict):
            continue
        node = dict(c)
        if node.get("scope") != "leaf_business":
            node["evidence"] = "absent"
            node["align_result"] = "prior_only"
            fm_caps.append(node)
            continue
        real_den += 1
        evidence, align_r = _verify_cap(node, steps)
        node["evidence"] = evidence
        node["align_result"] = "sync" if evidence == "verified_ok" else align_r
        if evidence == "verified_ok":
            real_num += 1
        else:
            gaps.append(
                {
                    "gap_id": f"gap:{node.get('capability_id')}",
                    "capability_id": node.get("capability_id"),
                    "display": node.get("display"),
                    "origin": "from_prior",
                    "priority": node.get("priority") or "optional",
                    "align_result": "prior_only",
                    "budget": {"max_steps": 40},
                    "stop_on": ["verified_ok", "verified_fail"],
                    "schedule_state": "open",
                }
            )
        fm_caps.append(node)

    ai_eligible = 0
    ai_hit = 0
    for c in ai_suggestions.get("capabilities") or []:
        if not isinstance(c, dict):
            continue
        node = dict(c)
        node["origin"] = "ai_suggested"
        evidence, align_r = _verify_cap(node, steps)
        # 建议层未验证不得超过 attempted
        if evidence == "verified_ok":
            ai_hit += 1
        elif evidence not in {"hypothesized", "seen", "attempted", "verified_fail"}:
            evidence = "hypothesized"
        node["evidence"] = evidence
        node["align_result"] = "sync" if evidence == "verified_ok" else "suggest_only"
        fm_caps.append(node)
        if evidence != "verified_ok":
            ai_eligible += 1
            if cfm_gap_include_ai():
                gaps.append(
                    {
                        "gap_id": f"gap:{node.get('capability_id')}",
                        "capability_id": node.get("capability_id"),
                        "display": node.get("display"),
                        "origin": "ai_suggested",
                        "priority": "optional",
                        "align_result": "suggest_only",
                        "budget": {"max_steps": 40},
                        "stop_on": ["verified_ok", "verified_fail"],
                        "schedule_state": "open",
                    }
                )

    # observed_only：控件名不在能力 display 集合
    known_disp = {str(c.get("display") or "") for c in fm_caps}
    known_ids = {_norm_id(str(c.get("capability_id") or "")) for c in fm_caps}
    observed_only = []
    for ctrl in observed.get("controls") or []:
        name = str(ctrl.get("name") or "").strip()
        if not name:
            continue
        if name in known_disp or name in known_ids:
            continue
        observed_only.append({"display": name, "evidence": "seen"})

    coverage_real = (real_num / real_den) if real_den else 0.0
    hit_ai = (ai_hit / ai_eligible) if ai_eligible else None

    # 排序 gaps：required 优先
    gaps.sort(key=lambda g: 0 if g.get("priority") == "required" else 1)

    function_map = {
        "schema_version": SCHEMA_FUNCTION_MAP,
        "leaf_ref": dict(prior.get("leaf_ref") or {}),
        "capabilities": fm_caps,
        "observed_only": observed_only,
        "coverage_real": coverage_real,
        "hit_ai": hit_ai,
        "conflicts": conflicts,
        "generated_at": _now(),
    }
    gap_set = {
        "schema_version": SCHEMA_GAP_SET,
        "gaps": gaps,
        "round": 0,
        "generated_at": _now(),
    }

    # prior_compare：保留旧逻辑，再 patch summary
    success_before = trace.get("success")
    compare_path = write_prior_compare(
        leaf,
        trace=trace,
        expect_intents=expect_intents,
        expect_controls=expect_controls,
    )
    # 不改 success
    if trace.get("success") != success_before:
        trace["success"] = success_before

    try:
        compare = json.loads(Path(compare_path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        compare = {}
    if isinstance(compare, dict):
        compare["summary"] = {
            "coverage_real": coverage_real,
            "ai_suggestion_count": len(ai_suggestions.get("capabilities") or []),
            "open_gaps": len(gaps),
            "cfm_ref": f"browser_use/v1/{CFM_REL}/",
        }
        cap_items = []
        for c in prior.get("capabilities") or []:
            if not isinstance(c, dict) or c.get("scope") != "leaf_business":
                continue
            fm = next(
                (x for x in fm_caps if x.get("capability_id") == c.get("capability_id")),
                None,
            )
            found = bool(fm and fm.get("evidence") == "verified_ok")
            cap_items.append(
                {
                    "kind": "capability",
                    "expect": c.get("capability_id"),
                    "found": found,
                    "verdict": "match" if found else "missing",
                    "origin": "from_prior",
                }
            )
        compare["capability_items"] = cap_items
        Path(compare_path).write_text(
            json.dumps(compare, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    if write:
        d = ensure_cfm_dir(leaf)
        atomic_write_json(d / OBSERVED_MAP_NAME, observed)
        atomic_write_json(d / FUNCTION_MAP_NAME, function_map)
        atomic_write_json(d / GAP_SET_NAME, gap_set)

    return {
        "function_map": function_map,
        "gap_set": gap_set,
        "observed_map": observed,
        "coverage_real": coverage_real,
        "open_gaps": len(gaps),
    }
