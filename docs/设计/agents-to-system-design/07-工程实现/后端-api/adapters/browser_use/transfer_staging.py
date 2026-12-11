"""
REA 中转位投影入口。

作用：兼容旧 stage_handoff 调用名；委托 behavior_guidance 写 v1。
业务关联：摸路完成后中转位。
上游：phase_runner · TraceWriter 之后。
下游：rea_transfer/handoff.json。
关联文档：FD-BU-UPSTREAM §8 · PLAT-BU §1.4。
"""

from __future__ import annotations

from pathlib import Path

from adapters.browser_use.behavior_guidance import project_behavior_guidance


def stage_handoff(leaf_dir: Path, *, explore_trace_rel: str = "browser_use/v1/explore_trace.json") -> Path:
    """
    功能：写 handoff（v1 行为指引；不合格则 qualified=false 草稿）。

    返回：handoff.json 路径。
    """
    _ = explore_trace_rel
    path = project_behavior_guidance(leaf_dir, require_qualified=False, allow_fixture=False)
    if path is None:
        # 无 trace 时仍建目录占位
        from adapters.browser_use.config import rea_transfer_leaf_dir
        import json

        d = rea_transfer_leaf_dir(leaf_dir)
        out = d / "handoff.json"
        out.write_text(
            json.dumps(
                {
                    "schema_version": "bu.rea_handoff.v1",
                    "explore_trace_ref": "browser_use/v1/explore_trace.json",
                    "leaf_ref": {},
                    "phases": [],
                    "qualified": False,
                    "nav_path_hints": [],
                    "controls_semantic": [],
                    "mutation_constraints": [],
                    "notes": "no_explore_trace",
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return out
    return path
