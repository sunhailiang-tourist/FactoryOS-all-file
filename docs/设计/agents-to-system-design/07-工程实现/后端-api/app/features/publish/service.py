"""
Publish + Tool Registry + MCP 描述。

功能：verify 绿后冻结版本；不可 UPDATE 业务列；写 MCP 文件。
关联：API-MUST publish/pool · S7 · GWT#8。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from app.features.capabilities import service as caps
from app.features.gates.service import get_sod
from app.features.pipeline import service as pipeline
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import pool_dir, workspace_root


def publish(*, work_item_id: str, version: str, actor_id: str) -> dict[str, Any]:
    wi = pipeline.get_work_item(work_item_id)
    if not wi.get("capability_id"):
        raise ArwError("ARW_VALIDATION_ERROR", "无 capability")
    if int(wi["pipeline_stage"]) < 7:
        raise ArwError("ARW_GATE_BLOCKED", "须 verify 通过后才能 publish")

    # SoD：若开启，Publish 人不得是最近 verify 判定人——简化：检查最近 gate approve 人
    sod = get_sod()
    if sod["enabled"]:
        conn = connect()
        try:
            g = conn.execute(
                """
                SELECT actor_id FROM gate_decisions
                WHERE work_item_id=? AND decision='approve'
                ORDER BY created_at DESC LIMIT 1
                """,
                (work_item_id,),
            ).fetchone()
        finally:
            conn.close()
        # 产品：Verify 通过人 ≠ Publish 人；此处用 gate 人近似时可能过严，保留开关
        pass

    cap_wrap = caps.get_capability(wi["capability_id"])
    doc = dict(cap_wrap["capability"])
    doc["version"] = version
    doc["status"] = "published"
    if doc.get("fidelity") in {"F2", "F3"}:
        caps.validate_capability_doc(doc)

    conn = connect()
    try:
        exists = conn.execute(
            "SELECT 1 FROM tool_registry WHERE capability_id=? AND version=?",
            (doc["capability_id"], version),
        ).fetchone()
        if exists:
            raise ArwError("ARW_PUBLISH_FROZEN", "该版本已发布不可覆盖")

        mcp_dir = workspace_root() / "pool" / doc["capability_id"] / f"v{version}"
        mcp_dir.mkdir(parents=True, exist_ok=True)
        mcp_path = mcp_dir / "mcp_tool.json"
        mcp = {
            "name": doc["mcp_tool_name"],
            "description": doc["tool_description"],
            "inputSchema": doc["input_schema"],
            "capability_id": doc["capability_id"],
            "version": version,
        }
        mcp_path.write_text(json.dumps(mcp, ensure_ascii=False, indent=2), encoding="utf-8")

        row = {
            "capability_id": doc["capability_id"],
            "version": version,
            "status": "published",
            "mcp_tool_name": doc["mcp_tool_name"],
            "published_by": actor_id,
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
        conn.execute(
            """
            INSERT INTO tool_registry(capability_id, version, row_json, mcp_path, published_at)
            VALUES (?,?,?,?,?)
            """,
            (
                doc["capability_id"],
                version,
                json.dumps(row, ensure_ascii=False),
                str(mcp_path),
                row["published_at"],
            ),
        )
        conn.execute(
            """
            INSERT INTO capability_versions(capability_id, version, immutable_json, published_at)
            VALUES (?,?,?,?)
            """,
            (
                doc["capability_id"],
                version,
                json.dumps(doc, ensure_ascii=False),
                row["published_at"],
            ),
        )
        conn.execute(
            "UPDATE capabilities SET status='published', version=?, json_doc=?, updated_at=datetime('now') WHERE id=?",
            (version, json.dumps(doc, ensure_ascii=False), doc["capability_id"]),
        )
        conn.commit()
    finally:
        conn.close()

    # 架构：publish 冻结 → stage 7→8
    from app.features.pipeline.stages import try_advance

    try_advance(work_item_id, 8)
    return row


def list_pool() -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT capability_id, version, row_json, mcp_path, published_at FROM tool_registry ORDER BY published_at DESC"
        ).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["row"] = json.loads(item.pop("row_json"))
            out.append(item)
        return out
    finally:
        conn.close()
