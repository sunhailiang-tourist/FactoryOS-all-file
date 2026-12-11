"""capabilities HTTP。"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.features.capabilities import service
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/capabilities", tags=["capabilities"])


@router.get("/templates")
def templates():
    return json_ok({"templates": service.list_templates()})


@router.get("/templates/{name}")
def template(name: str):
    try:
        return json_ok(service.get_template(name))
    except ArwError as e:
        return from_arw(e)


@router.post("")
def create(body: dict[str, Any], actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.create_capability(body, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.get("")
def list_all():
    return json_ok(service.list_capabilities())


@router.get("/{capability_id}")
def get_one(capability_id: str):
    try:
        return json_ok(service.get_capability(capability_id))
    except ArwError as e:
        return from_arw(e)


@router.patch("/{capability_id}")
def patch(capability_id: str, body: dict[str, Any], actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.patch_capability(capability_id, body, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)
