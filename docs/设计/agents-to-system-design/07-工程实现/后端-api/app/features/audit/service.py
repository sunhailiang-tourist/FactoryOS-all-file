"""
审计查询与导出。

功能：事件列表；导出包须脱敏标志，否则 DESENSITIZE_REQUIRED。
关联：API-MUST audit · GWT#10 · S7。
"""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import reports_dir


def list_events(limit: int = 100) -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM audit_events ORDER BY at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["payload"] = json.loads(d.pop("payload_json") or "{}")
            out.append(d)
        return out
    finally:
        conn.close()


def export_package(*, work_item_id: str, desensitize: bool) -> dict[str, Any]:
    if not desensitize:
        raise ArwError("ARW_DESENSITIZE_REQUIRED", "导出前必须 desensitize=true")
    conn = connect()
    try:
        events = conn.execute(
            "SELECT * FROM audit_events ORDER BY at ASC"
        ).fetchall()
        arts = conn.execute(
            "SELECT evidence_id, adapter, path, sha256 FROM evidence_artifacts WHERE work_item_id=?",
            (work_item_id,),
        ).fetchall()
    finally:
        conn.close()

    pkg = {
        "work_item_id": work_item_id,
        "desensitized": True,
        "events": [
            {
                "id": e["id"],
                "at": e["at"],
                "event_type": e["event_type"],
                "actor_id": e["actor_id"],
            }
            for e in events
        ],
        "evidence": [dict(a) for a in arts],
    }
    raw = json.dumps(pkg, ensure_ascii=False, sort_keys=True).encode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()
    out = reports_dir() / f"audit_{work_item_id}_{uuid.uuid4().hex[:8]}.json"
    out.write_text(raw.decode("utf-8"), encoding="utf-8")
    return {"package_ref": str(out), "sha256": sha}
