"""pipeline / work-items HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.pipeline import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/work-items", tags=["pipeline"])


class WorkItemCreate(BaseModel):
    target_id: str
    capability_id: str | None = None


@router.post("")
def create_wi(body: WorkItemCreate, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.create_work_item(
                target_id=body.target_id, capability_id=body.capability_id
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{work_item_id}")
def get_wi(work_item_id: str):
    try:
        return json_ok(service.get_work_item(work_item_id))
    except ArwError as e:
        return from_arw(e)
