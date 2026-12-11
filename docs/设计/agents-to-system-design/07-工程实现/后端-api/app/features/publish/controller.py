"""publish / pool HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.publish import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(tags=["publish"])


class PublishBody(BaseModel):
    work_item_id: str
    version: str


@router.post("/api/v1/publish")
def publish(body: PublishBody, actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.publish(
                work_item_id=body.work_item_id,
                version=body.version,
                actor_id=actor["actor_id"],
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/pool")
def pool():
    return json_ok(service.list_pool())
