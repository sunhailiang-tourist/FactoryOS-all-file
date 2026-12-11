"""targets HTTP 路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.features.targets import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/targets", tags=["targets"])


class TargetCreate(BaseModel):
    env: str = Field(description="sandbox|prod_ro")
    dsn_ref: str = Field(description="连接引用，如 env:default；不明文写密码")
    authorization_id: str
    label: str = "default"


@router.post("")
def create_target(body: TargetCreate, actor: dict = Depends(require_actor)):
    try:
        row = service.create_target(
            env=body.env,
            dsn_ref=body.dsn_ref,
            authorization_id=body.authorization_id,
            label=body.label,
            actor_id=actor["actor_id"],
        )
        return json_ok(row)
    except ArwError as e:
        return from_arw(e)


@router.get("")
def list_targets():
    try:
        return json_ok(service.list_targets())
    except ArwError as e:
        return from_arw(e)


@router.post("/{target_id}/probe")
def probe(target_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.probe_target(target_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)
