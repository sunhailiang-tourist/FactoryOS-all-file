"""
BrowserExplore HTTP。

作用：暴露 start/status/cancel/artifact + 叶级 gate/summary/leaves/brief-preview。
业务关联：平台级摸路 API · 逆前 L1 可观测。
上游：客户端 / 编排 / 资料库 Tab / 功能地图。
下游：service → adapters.browser_use。
关联文档：PLAT-BU-v1.0.2 · FD-BU-UPSTREAM-v1.0.2 §6.5。
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.features.browser_explore import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_accepted, json_ok

router = APIRouter(tags=["browser_explore"])


class ExploreStartBody(BaseModel):
    """ExploreSpec 入参（平台契约）。"""

    leaf_ref: dict[str, Any] = Field(default_factory=dict)
    target: dict[str, Any] = Field(default_factory=dict)
    policy: dict[str, Any] = Field(default_factory=dict)
    browser: dict[str, Any] = Field(default_factory=dict)
    llm: dict[str, Any] = Field(default_factory=dict)


@router.post("/api/v1/browser-explore/jobs")
def browse_explore_start(body: ExploreStartBody, _actor: dict = Depends(require_actor)):
    try:
        data = service.start_explore(body.model_dump())
        return json_accepted(data)
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/browser-explore/jobs/{job_id}")
def browse_explore_status(job_id: str, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.get_status(job_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/api/v1/browser-explore/jobs/{job_id}/cancel")
def browse_explore_cancel(job_id: str, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.cancel_job(job_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/browser-explore/jobs/{job_id}/artifact")
def browse_explore_artifact(job_id: str, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.get_artifact(job_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/gate")
def browse_explore_gate(
    project_id: str, node_id: str, _actor: dict = Depends(require_actor)
):
    """逆前 / 工作台合格 L1 探测（与生产门禁同谓词）。"""
    try:
        return json_ok(service.gate_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/summary")
def browse_explore_summary(
    project_id: str, node_id: str, _actor: dict = Depends(require_actor)
):
    """资料库 Tab / 工作台只读摘要。"""
    try:
        return json_ok(service.summary_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/brief-preview")
def browse_explore_brief_preview(
    project_id: str, node_id: str, _actor: dict = Depends(require_actor)
):
    """白名单 Brief 预览（无密钥）。"""
    try:
        return json_ok(service.brief_preview_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/jobs")
def browse_explore_start_for_node(
    project_id: str, node_id: str, _actor: dict = Depends(require_actor)
):
    """工作台：锁单叶启动摸路。"""
    try:
        return json_accepted(service.start_explore_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/projects/{project_id}/browser-explore/leaves")
def browse_explore_leaves(project_id: str, _actor: dict = Depends(require_actor)):
    """叶级观察索引（合格态摘要）。"""
    try:
        return json_ok(service.list_leaves_index(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/cfm/compile")
def browse_explore_cfm_compile(
    project_id: str, node_id: str, _actor: dict = Depends(require_actor)
):
    """编译能力图（真实层 + 可选 AI 建议）。"""
    try:
        return json_ok(service.compile_cfm_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/cfm")
def browse_explore_cfm_get(
    project_id: str, node_id: str, _actor: dict = Depends(require_actor)
):
    """读能力图摘要与缺口清单。"""
    try:
        return json_ok(service.get_cfm_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.post(
    "/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/cfm/gaps/run-batch"
)
def browse_explore_cfm_gaps_run_batch(
    project_id: str,
    node_id: str,
    _actor: dict = Depends(require_actor),
):
    """一键补跑开放缺口（串行批次；单项失败跳过不拦；全终态写清单结案）。"""
    try:
        return json_accepted(service.run_cfm_gaps_batch_for_node(project_id, node_id))
    except ArwError as e:
        return from_arw(e)


@router.post(
    "/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/cfm/gaps/{gap_id}/run"
)
def browse_explore_cfm_gap_run(
    project_id: str,
    node_id: str,
    gap_id: str,
    _actor: dict = Depends(require_actor),
):
    """单条缺口补跑（兼容；主路径用 run-batch）。"""
    try:
        return json_accepted(service.run_cfm_gap_for_node(project_id, node_id, gap_id))
    except ArwError as e:
        return from_arw(e)
