"""
ExploreTrace 组装与落盘。

作用：合并外壳 + Agent 子集，原子写 explore_trace.json。
业务关联：D3 契约轨迹。
上游：PhaseRunner。
下游：叶盘 browser_use/v1/ · TransferStaging。
关联文档：PLAT-BU-v1.0.2 §5 M4。
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from adapters.browser_use.config import SCHEMA_VERSION, artifact_v1_dir
from adapters.browser_use.schemas import validate_explore_trace


def assemble_trace(
    *,
    job_id: str,
    leaf_ref: dict[str, Any],
    status: str,
    error_code: str | None,
    browser: dict[str, Any],
    phases: list[dict[str, Any]],
    controls_found: list[dict[str, Any]],
    steps: list[dict[str, Any]],
    workspace_ref: str | None,
    metrics: dict[str, Any] | None = None,
    success: bool | None = None,
    note: str = "",
) -> dict[str, Any]:
    """
    功能：组装平台 ExploreTrace 信封。

    业务含义：不依赖模型一次吐出完整信封。
    """
    return {
        "schema_version": SCHEMA_VERSION,
        "job_id": job_id,
        "leaf_ref": leaf_ref,
        "status": status,
        "error_code": error_code,
        "success": success,
        "browser": browser,
        "phases": phases,
        "controls_found": controls_found,
        "steps": steps,
        "workspace_ref": workspace_ref,
        "metrics": metrics
        or {
            "steps_total": len(steps),
            "mutations": sum(1 for s in steps if s.get("intent") in {"create", "update", "delete"}),
            "cost_usd": None,
        },
        "note": note,
    }


def write_trace(leaf_dir: Path, trace: dict[str, Any]) -> Path:
    """
    功能：校验并原子写入 explore_trace.json。

    失败：仍写入但附 validation_errors（不吞）。
    """
    root = artifact_v1_dir(leaf_dir)
    path = root / "explore_trace.json"
    errs = validate_explore_trace(trace)
    if errs:
        trace = dict(trace)
        trace["validation_errors"] = errs
    payload = json.dumps(trace, ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(prefix="explore_trace_", suffix=".json", dir=str(root))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
        Path(tmp).replace(path)
    finally:
        if Path(tmp).exists():
            try:
                Path(tmp).unlink()
            except OSError:
                pass
    return path
