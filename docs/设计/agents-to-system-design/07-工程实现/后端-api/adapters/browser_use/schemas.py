"""
ExploreSpec / ExploreTrace 契约校验。

作用：平台输入输出 schema；Agent 子集与 Trace 外壳分离。
业务关联：D3 可机读轨迹。
上游：Port · PhaseRunner。
下游：TraceWriter · 测试。
关联文档：PLAT-BU-v1.0.2 §4。
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AgentStepSubset(BaseModel):
    """Agent output_model_schema 子集：单步。"""

    step_id: str = ""
    phase: str = "other"
    action: str = "other"
    intent: str = "other"
    locator: dict[str, Any] = Field(default_factory=dict)
    ok: bool = False
    url_after: str = ""
    note: str = ""


class AgentControlSubset(BaseModel):
    name: str = ""
    role: str = ""
    locator: dict[str, Any] = Field(default_factory=dict)


class AgentExploreSubset(BaseModel):
    """Agent 结构化产出（子集，非完整 ExploreTrace）。"""

    controls_found: list[AgentControlSubset] = Field(default_factory=list)
    steps: list[AgentStepSubset] = Field(default_factory=list)
    page_title: str = ""
    page_url: str = ""


def validate_explore_trace(doc: dict[str, Any]) -> list[str]:
    """
    功能：校验 ExploreTrace 最小必填。

    返回：错误列表；空=通过。
    """
    errs: list[str] = []
    if not isinstance(doc, dict):
        return ["trace_not_object"]
    if doc.get("schema_version") != "bu.explore.v1":
        errs.append("schema_version")
    if not doc.get("job_id"):
        errs.append("job_id")
    status = doc.get("status")
    if status not in {"completed", "failed", "infra_unavailable", "cancelled", "running"}:
        errs.append("status")
    if "steps" in doc and not isinstance(doc.get("steps"), list):
        errs.append("steps")
    if "controls_found" in doc and not isinstance(doc.get("controls_found"), list):
        errs.append("controls_found")
    # completed 时强制 phases（FD-BU-UPSTREAM Q2）
    if status == "completed":
        phases = doc.get("phases")
        if not isinstance(phases, list) or len(phases) == 0:
            errs.append("phases_required_when_completed")
    if status == "completed" and doc.get("success") is False:
        # 允许落盘，但调用方不得标业务全成功（AC-BU-08）
        pass
    return errs


def business_full_success(trace: dict[str, Any]) -> bool:
    """
    功能：是否可标业务全成功。

    规则：status=completed 且 success is not False（官方：缺 verdict 不读作成功时用 is not False 偏旧；
    本平台更严：success 必须为 True）。
    """
    if trace.get("status") != "completed":
        return False
    return trace.get("success") is True
