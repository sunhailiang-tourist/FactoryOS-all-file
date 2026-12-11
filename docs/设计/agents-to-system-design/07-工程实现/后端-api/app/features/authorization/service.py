"""
授权备案服务。

功能：登记/列出逆向授权；校验未过期。
上游：controller。下游：targets（创建时校验 authorization_id）。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect


def _parse_until(s: str) -> datetime:
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s)
    except ValueError as exc:
        raise ArwError("ARW_VALIDATION_ERROR", f"valid_until 非法: {s}") from exc


def create_authorization(
    *,
    type_: str,
    evidence_url: str,
    valid_until: str,
    created_by: str,
) -> dict[str, Any]:
    if not type_ or not evidence_url or not valid_until:
        raise ArwError("ARW_VALIDATION_ERROR", "type/evidence_url/valid_until 必填")
    _parse_until(valid_until)
    aid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO authorizations(id, type, evidence_url, valid_until, created_by)
            VALUES (?,?,?,?,?)
            """,
            (aid, type_, evidence_url, valid_until, created_by),
        )
        conn.commit()
    finally:
        conn.close()
    row = get_authorization(aid)
    append_event("authorization.created", row, actor_id=created_by)
    return row


def get_authorization(aid: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM authorizations WHERE id=?", (aid,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"authorization 不存在: {aid}")
        return dict(r)
    finally:
        conn.close()


def list_authorizations() -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM authorizations ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def assert_authorization_valid(aid: str) -> dict[str, Any]:
    """有效且未过期；否则 ARW_AUTHZ_MISSING。"""
    try:
        row = get_authorization(aid)
    except ArwError as exc:
        if exc.code == "ARW_NOT_FOUND":
            raise ArwError("ARW_AUTHZ_MISSING", f"缺少合法授权: {aid}") from exc
        raise
    until = _parse_until(row["valid_until"])
    now = datetime.now(timezone.utc)
    if until.tzinfo is None:
        until = until.replace(tzinfo=timezone.utc)
    if until < now:
        raise ArwError("ARW_AUTHZ_MISSING", "授权已过期")
    return row
