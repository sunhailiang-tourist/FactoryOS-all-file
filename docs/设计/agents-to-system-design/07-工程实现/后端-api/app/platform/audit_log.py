"""
审计事件追加（append-only）。

作用：关键动作留痕，供 audit export。
关联：架构 audit_events · GWT#10。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.platform.sqlite_meta import connect


def append_event(event_type: str, payload: dict[str, Any], actor_id: str | None = None) -> str:
    eid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO audit_events(id, actor_id, event_type, payload_json) VALUES (?,?,?,?)",
            (eid, actor_id, event_type, json.dumps(payload, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    return eid
