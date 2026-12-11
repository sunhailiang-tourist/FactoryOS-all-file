"""
Coding Agent 登记。

关联：API-MUST /agents · CODING_AGENT_REGISTRY。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect


def upsert_agent(
    *,
    agent_id: str | None,
    kind: str,
    status: str = "active",
    allowlist: list | None = None,
    meta: dict | None = None,
) -> dict[str, Any]:
    if not kind:
        raise ArwError("ARW_VALIDATION_ERROR", "kind 必填")
    aid = agent_id or str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO agent_registry(agent_id, kind, status, allowlist_json, meta_json)
            VALUES (?,?,?,?,?)
            ON CONFLICT(agent_id) DO UPDATE SET
              kind=excluded.kind,
              status=excluded.status,
              allowlist_json=excluded.allowlist_json,
              meta_json=excluded.meta_json
            """,
            (
                aid,
                kind,
                status,
                json.dumps(allowlist or [], ensure_ascii=False),
                json.dumps(meta or {}, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return get_agent(aid)


def get_agent(agent_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute(
            "SELECT * FROM agent_registry WHERE agent_id=?", (agent_id,)
        ).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"agent 不存在: {agent_id}")
        d = dict(r)
        d["allowlist"] = json.loads(d.pop("allowlist_json") or "[]")
        d["meta"] = json.loads(d.pop("meta_json") or "{}")
        return d
    finally:
        conn.close()


def list_agents() -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute("SELECT agent_id, kind, status FROM agent_registry").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def seed_cursor() -> None:
    upsert_agent(agent_id="cursor", kind="cursor", status="active", meta={"mode": "A"})
