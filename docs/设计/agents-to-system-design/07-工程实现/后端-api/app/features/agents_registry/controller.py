"""agents registry HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.agents_registry import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


class AgentBody(BaseModel):
    agent_id: str | None = None
    kind: str
    status: str = "active"
    allowlist: list | None = None
    meta: dict | None = None


@router.post("")
def create(body: AgentBody, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.upsert_agent(
                agent_id=body.agent_id,
                kind=body.kind,
                status=body.status,
                allowlist=body.allowlist,
                meta=body.meta,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("")
def list_all():
    return json_ok(service.list_agents())


@router.get("/{agent_id}")
def get_one(agent_id: str):
    try:
        return json_ok(service.get_agent(agent_id))
    except ArwError as e:
        return from_arw(e)


@router.patch("/{agent_id}")
def patch(agent_id: str, body: AgentBody, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.upsert_agent(
                agent_id=agent_id,
                kind=body.kind,
                status=body.status,
                allowlist=body.allowlist,
                meta=body.meta,
            )
        )
    except ArwError as e:
        return from_arw(e)
