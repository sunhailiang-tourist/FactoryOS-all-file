"""coding / jobs HTTP。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.features.coding import service
from app.platform.deps import idempotency_key, require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_accepted, json_ok

router = APIRouter(tags=["coding"])


class CodingCreate(BaseModel):
    work_item_id: str
    agent_id: str = "cursor"


class JobCreate(BaseModel):
    type: str
    work_item_id: str
    payload: dict = {}


class CompleteBody(BaseModel):
    test_exit_code: int
    logs_ref: str | None = None


@router.post("/api/v1/coding/jobs")
def coding_jobs(body: CodingCreate, request: Request, actor: dict = Depends(require_actor)):
    try:
        data = service.start_coding(
            work_item_id=body.work_item_id,
            agent_id=body.agent_id,
            actor_id=actor["actor_id"],
            client_idem=idempotency_key(request),
        )
        return json_accepted(data)
    except ArwError as e:
        return from_arw(e)


@router.post("/api/v1/jobs")
def jobs_create(body: JobCreate, request: Request, actor: dict = Depends(require_actor)):
    try:
        data = service.create_generic_job(
            type_=body.type,
            work_item_id=body.work_item_id,
            payload=body.payload,
            actor_id=actor["actor_id"],
            client_idem=idempotency_key(request),
        )
        return json_accepted(data)
    except ArwError as e:
        return from_arw(e)


@router.get("/api/v1/jobs/{job_id}")
def jobs_get(job_id: str):
    try:
        return json_ok(service.get_job(job_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/api/v1/jobs/{job_id}/agent-complete")
def agent_complete(job_id: str, body: CompleteBody, _actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.agent_complete(
                job_id=job_id,
                test_exit_code=body.test_exit_code,
                logs_ref=body.logs_ref,
            )
        )
    except ArwError as e:
        return from_arw(e)
