"""
Target 服务。

功能：绑定授权创建 Target；probe 委托 db_readonly。
关联：API-MUST · GWT#4 · SMART M3。
"""

from __future__ import annotations

import uuid
from typing import Any

from adapters.db_readonly import ReadOnlyViolation, probe_readonly
from app.features.authorization.service import assert_authorization_valid
from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect

_ALLOWED_ENV = {"sandbox", "prod_ro"}


def create_target(
    *,
    env: str,
    dsn_ref: str,
    authorization_id: str,
    label: str,
    actor_id: str,
) -> dict[str, Any]:
    if env not in _ALLOWED_ENV:
        raise ArwError("ARW_VALIDATION_ERROR", "env 须为 sandbox|prod_ro")
    if not dsn_ref or not label:
        raise ArwError("ARW_VALIDATION_ERROR", "dsn_ref/label 必填")
    assert_authorization_valid(authorization_id)
    tid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO targets(id, env, secret_ref, authorization_id, label)
            VALUES (?,?,?,?,?)
            """,
            (tid, env, dsn_ref, authorization_id, label),
        )
        conn.commit()
    finally:
        conn.close()
    row = get_target(tid)
    append_event("target.created", row, actor_id=actor_id)
    return row


def get_target(tid: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM targets WHERE id=?", (tid,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"target 不存在: {tid}")
        return dict(r)
    finally:
        conn.close()


def list_targets() -> list[dict[str, Any]]:
    conn = connect()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM targets ORDER BY created_at DESC")]
    finally:
        conn.close()


def probe_target(tid: str, actor_id: str) -> dict[str, Any]:
    """
    探测：先校验授权，再只读 ping；写语句拦截映射 ARW_READONLY_VIOLATION。
    """
    target = get_target(tid)
    assert_authorization_valid(target["authorization_id"])
    try:
        result = probe_readonly()
    except ReadOnlyViolation as exc:
        raise ArwError("ARW_READONLY_VIOLATION", str(exc)) from exc
    except Exception as exc:
        raise ArwError("ARW_TARGET_UNREACHABLE", f"目标不可达: {exc}") from exc
    # 架构：probe OK → stage 1→2
    from app.features.pipeline.stages import advance_targets_work_items

    advanced = advance_targets_work_items(tid, 2)
    result = {**result, "work_items_advanced_to_2": advanced}
    append_event("target.probe", {"target_id": tid, **result}, actor_id=actor_id)
    return result
