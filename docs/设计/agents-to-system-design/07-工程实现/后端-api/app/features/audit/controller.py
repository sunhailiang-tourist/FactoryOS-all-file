"""audit HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.audit import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


class ExportBody(BaseModel):
    work_item_id: str
    desensitize: bool = False


@router.get("/events")
def events():
    return json_ok(service.list_events())


@router.post("/export")
def export(body: ExportBody, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.export_package(
                work_item_id=body.work_item_id, desensitize=body.desensitize
            )
        )
    except ArwError as e:
        return from_arw(e)
