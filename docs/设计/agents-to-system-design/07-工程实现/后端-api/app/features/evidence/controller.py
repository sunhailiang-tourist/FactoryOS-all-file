"""evidence HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.evidence import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_accepted, json_ok

router = APIRouter(prefix="/api/v1/evidence", tags=["evidence"])


class EvidenceJobCreate(BaseModel):
    target_id: str
    adapter: str
    work_item_id: str
    har_path: str | None = None


@router.post("/jobs")
def create_job(body: EvidenceJobCreate, actor: dict = Depends(require_actor)):
    try:
        data = service.create_evidence_job(
            target_id=body.target_id,
            adapter=body.adapter,
            work_item_id=body.work_item_id,
            actor_id=actor["actor_id"],
            har_path=body.har_path,
        )
        return json_accepted(data)
    except ArwError as e:
        return from_arw(e)


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    try:
        return json_ok(service.get_evidence_job(job_id))
    except ArwError as e:
        return from_arw(e)
