"""
请求依赖：X-Actor-Id。

作用：Must 本地身份；SoD 比对用同一 actor_id。
关联：API-MUST 写操作头 · ADR-ARW-009。
"""

from __future__ import annotations

from fastapi import Header, Request

from app.platform.actors import list_actors
from app.platform.errors import ArwError


def require_actor(x_actor_id: str | None = Header(default=None, alias="X-Actor-Id")) -> dict:
    """
    解析并校验本地假用户。

    缺省或未知 → ARW_UNAUTHORIZED。
    """
    if not x_actor_id:
        raise ArwError("ARW_UNAUTHORIZED", "缺少 X-Actor-Id")
    for a in list_actors():
        if a["actor_id"] == x_actor_id:
            return a  # type: ignore[return-value]
    raise ArwError("ARW_UNAUTHORIZED", f"未知 actor: {x_actor_id}")


def optional_actor(x_actor_id: str | None = Header(default=None, alias="X-Actor-Id")) -> dict | None:
    """只读列表可无身份；有则校验。"""
    if not x_actor_id:
        return None
    return require_actor(x_actor_id)


def idempotency_key(request: Request) -> str | None:
    return request.headers.get("Idempotency-Key")
