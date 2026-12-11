"""gates + sod / 本地 REA / GitHub settings HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from adapters.github import (
    clear_github_token,
    load_github_public,
    probe_github_token,
    save_github_local,
)
from adapters.rea import probe_rea_local, save_rea_local
from adapters.rea.local_config import ensure_rea_local_autodiscover
from app.features.gates import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(tags=["gates"])


class DecideBody(BaseModel):
    work_item_id: str
    decision: str
    comment: str
    seen_evidence_ids: list[str] = Field(min_length=1)
    seen_risk_class: str


class SodPatch(BaseModel):
    enabled: bool
    rules: dict | None = None


@router.post("/api/v1/gates/{gate_id}/decide")
def decide(gate_id: str, body: DecideBody, actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.decide(
                gate_id=gate_id,
                work_item_id=body.work_item_id,
                decision=body.decision,
                comment=body.comment,
                seen_evidence_ids=body.seen_evidence_ids,
                seen_risk_class=body.seen_risk_class,
                actor_id=actor["actor_id"],
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/settings/sod")
def get_sod():
    return json_ok(service.get_sod())


@router.patch("/api/v1/settings/sod")
def patch_sod(body: SodPatch, actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.set_sod(enabled=body.enabled, rules=body.rules, actor=actor)
        )
    except ArwError as e:
        return from_arw(e)


class ReaLocalBody(BaseModel):
    """本地 REA 配置。不含项目 Web 账密。"""

    rea_bin: str = ""
    chrome_executable: str = ""
    cdp_endpoint: str = ""
    scenario_enabled: bool = True
    prefer_connect: bool = True
    user_selector: str = ""
    password_selector: str = ""
    login_button_selector: str = ""


@router.get("/api/v1/settings/rea")
def get_rea_local():
    """读本地 REA 配置；空字段自动发现并回填。"""
    cfg = ensure_rea_local_autodiscover(persist=True)
    public = {k: cfg[k] for k in (
        "rea_bin",
        "chrome_executable",
        "cdp_endpoint",
        "scenario_enabled",
        "prefer_connect",
        "user_selector",
        "password_selector",
        "login_button_selector",
    )}
    return json_ok({
        **public,
        "discover_notes": list(cfg.get("_discover_notes") or []),
        "install_hint": str(cfg.get("_install_hint") or ""),
        "cdp_reachable": bool(cfg.get("_cdp_reachable")),
    })


@router.put("/api/v1/settings/rea")
def put_rea_local(body: ReaLocalBody, actor: dict = Depends(require_actor)):
    """保存本地 REA 配置；配置优先于 PATH。"""
    saved = save_rea_local(body.model_dump())
    return json_ok(saved)


@router.post("/api/v1/settings/rea/probe")
def post_rea_probe(actor: dict = Depends(require_actor)):
    """自动发现 + 检测 rea/Chrome/CDP。"""
    return json_ok(probe_rea_local())


class GithubLocalBody(BaseModel):
    """GitHub Token 配置。token 空=保留原值；clear_token=true 清空。"""

    token: str | None = None
    note: str | None = None
    clear_token: bool = False


@router.get("/api/v1/settings/github")
def get_github_local():
    """读 GitHub 配置（脱敏）。"""
    return json_ok(load_github_public())


@router.put("/api/v1/settings/github")
def put_github_local(body: GithubLocalBody, actor: dict = Depends(require_actor)):
    """保存 GitHub Token（工作区级，供查找/爬取）。"""
    _ = actor
    return json_ok(save_github_local(body.model_dump()))


@router.delete("/api/v1/settings/github")
def delete_github_local(actor: dict = Depends(require_actor)):
    """清空工作区 GitHub Token。"""
    _ = actor
    return json_ok(clear_github_token())


@router.post("/api/v1/settings/github/probe")
def post_github_probe(actor: dict = Depends(require_actor)):
    """探测当前 Token / 匿名 rate limit。"""
    _ = actor
    return json_ok(probe_github_token())
