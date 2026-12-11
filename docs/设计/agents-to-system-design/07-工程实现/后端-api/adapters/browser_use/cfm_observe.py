"""
CFM-Observe：explore_trace → 观察.json（WP4）。

作用：投影 steps/controls/crud 覆盖，供 Align。
业务关联：FD-BU-CFM §7.6。
上游：摸路 completed。
下游：能力图/观察.json。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_io import OBSERVED_MAP_NAME, atomic_write_json, ensure_cfm_dir
from adapters.browser_use.cfm_schemas import SCHEMA_OBSERVED_MAP
from adapters.browser_use.paths import normalize_leaf_dir
from adapters.browser_use.qualify import resolve_step_crud_intent


def build_observed_map(
    trace: dict[str, Any],
    *,
    leaf_dir: str | Path | None = None,
    write: bool = False,
) -> dict[str, Any]:
    """
    功能：自 explore_trace 构建 ObservedMap。
    """
    steps = trace.get("steps") if isinstance(trace.get("steps"), list) else []
    events = []
    crud = {"read": False, "create": False, "update": False, "delete": False}
    for i, s in enumerate(steps):
        if not isinstance(s, dict):
            continue
        norm = resolve_step_crud_intent(s)
        events.append(
            {
                "step_index": i,
                "intent_raw": s.get("intent"),
                "intent_norm": norm,
                "phase": s.get("phase"),
                "ok": bool(s.get("ok") is True),
            }
        )
        if s.get("ok") is True and norm in crud:
            crud[norm] = True
    controls = []
    for c in trace.get("controls_found") or []:
        if isinstance(c, dict) and c.get("name"):
            controls.append({"name": str(c["name"])})
    doc = {
        "schema_version": SCHEMA_OBSERVED_MAP,
        "job_id": trace.get("job_id"),
        "events": events,
        "controls": controls,
        "crud_coverage": crud,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    if write and leaf_dir is not None:
        d = ensure_cfm_dir(normalize_leaf_dir(leaf_dir))
        atomic_write_json(d / OBSERVED_MAP_NAME, doc)
    return doc
