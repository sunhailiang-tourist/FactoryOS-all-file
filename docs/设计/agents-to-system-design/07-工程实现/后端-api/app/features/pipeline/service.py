"""
流水线 work_item 服务。

功能：创建/查询；推进 stage（带前置，跳步 CONFLICT）。
关联：架构 §8.2 PIPELINE_STAGE。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.features.targets.service import get_target
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect


def create_work_item(
    *,
    target_id: str,
    capability_id: str | None = None,
) -> dict[str, Any]:
    """创建 work_item；Target 授权有效则 0→1（架构：授权有效绑定）。"""
    from app.features.authorization.service import assert_authorization_valid
    from app.features.pipeline.stages import try_advance

    target = get_target(target_id)
    wid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO pipeline_work_items(id, target_id, capability_id, pipeline_stage, status)
            VALUES (?,?,?,?,?)
            """,
            (wid, target_id, capability_id, 0, "open"),
        )
        conn.commit()
    finally:
        conn.close()
    # 授权有效绑定 → stage 1
    assert_authorization_valid(target["authorization_id"])
    return try_advance(wid, 1)


def get_work_item(wid: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute(
            "SELECT * FROM pipeline_work_items WHERE id=?", (wid,)
        ).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"work_item 不存在: {wid}")
        d = dict(r)
        if d.get("blockers"):
            try:
                d["blockers"] = json.loads(d["blockers"])
            except json.JSONDecodeError:
                pass
        return d
    finally:
        conn.close()


def set_stage(wid: str, stage: int, *, expect_from: int | None = None) -> dict[str, Any]:
    """推进 stage；若 expect_from 不匹配 → CONFLICT（防跳步）。"""
    item = get_work_item(wid)
    cur = int(item["pipeline_stage"])
    if expect_from is not None and cur != expect_from:
        raise ArwError(
            "ARW_CONFLICT",
            f"跳步拒绝：当前 stage={cur}，期望从 {expect_from} 推进",
        )
    if stage < cur:
        raise ArwError("ARW_CONFLICT", "不允许回退 stage")
    if stage > cur + 1:
        raise ArwError("ARW_CONFLICT", "禁止跳步推进")
    conn = connect()
    try:
        conn.execute(
            "UPDATE pipeline_work_items SET pipeline_stage=? WHERE id=?",
            (stage, wid),
        )
        conn.commit()
    finally:
        conn.close()
    return get_work_item(wid)
