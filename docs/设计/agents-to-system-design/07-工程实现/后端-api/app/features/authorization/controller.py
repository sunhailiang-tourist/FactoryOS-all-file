"""
authorization HTTP 路由（仅校验/委托，无业务规则）。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.features.authorization import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/authorizations", tags=["authorization"])


class AuthzCreate(BaseModel):
    type: str = Field(description="授权类型，如 written_ro")
    evidence_url: str = Field(description="授权证据链接或路径")
    valid_until: str = Field(description="ISO8601 有效期")


@router.post("")
def create_authz(body: AuthzCreate, actor: dict = Depends(require_actor)):
    try:
        row = service.create_authorization(
            type_=body.type,
            evidence_url=body.evidence_url,
            valid_until=body.valid_until,
            created_by=actor["actor_id"],
        )
        return json_ok(row)
    except ArwError as e:
        return from_arw(e)


@router.get("")
def list_authz():
    try:
        return json_ok(service.list_authorizations())
    except ArwError as e:
        return from_arw(e)
