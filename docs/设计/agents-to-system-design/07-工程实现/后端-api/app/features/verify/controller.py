"""verify HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.verify import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_accepted, json_ok

router = APIRouter(prefix="/api/v1/verify", tags=["verify"])


class VerifyCreate(BaseModel):
    work_item_id: str
    suite_id: str = "sales.lookup_deal_price"


@router.post("/runs")
def create_run(body: VerifyCreate, _actor: dict = Depends(require_actor)):
    try:
        data = service.run_verify(work_item_id=body.work_item_id, suite_id=body.suite_id)
        return json_accepted(data)
    except ArwError as e:
        return from_arw(e)


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    try:
        return json_ok(service.get_run(run_id))
    except ArwError as e:
        return from_arw(e)
