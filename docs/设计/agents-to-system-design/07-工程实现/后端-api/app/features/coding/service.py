"""
编码 Job 编排。

功能：校验 Gate/SoD → Cursor plan+implement → Meta jobs。
关联：API-MUST coding/jobs · agent-complete · S5。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from adapters.coding_cursor import complete as cursor_complete
from adapters.coding_cursor import implement as cursor_implement
from adapters.coding_cursor import plan as cursor_plan
from app.features.capabilities import service as caps
from app.features.gates.service import assert_can_encode
from app.features.pipeline import service as pipeline
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect


def start_coding(
    *,
    work_item_id: str,
    agent_id: str,
    actor_id: str,
    client_idem: str | None = None,
) -> dict[str, Any]:
    assert_can_encode(work_item_id=work_item_id, actor_id=actor_id)
    wi = pipeline.get_work_item(work_item_id)
    if not wi.get("capability_id"):
        raise ArwError("ARW_VALIDATION_ERROR", "work_item 未绑定 capability_id")
    cap_wrap = caps.get_capability(wi["capability_id"])
    capability = cap_wrap["capability"]

    if client_idem:
        conn = connect()
        try:
            hit = conn.execute(
                "SELECT job_id FROM idempotency_keys WHERE client_key=?",
                (client_idem,),
            ).fetchone()
            if hit:
                return get_job(hit["job_id"])
        finally:
            conn.close()

    job_id = str(uuid.uuid4())
    cursor_plan(
        job_id=job_id,
        capability=capability,
        evidence_summary="see evidence_artifacts for work_item",
    )
    agent_job = cursor_implement(job_id=job_id, capability=capability)

    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload, result_ref)
            VALUES (?,?,?,?,?,?,?)
            """,
            (
                job_id,
                "coding",
                work_item_id,
                "running",
                f"{job_id}:implement",
                json.dumps({"agent_id": agent_id}, ensure_ascii=False),
                agent_job.get("artifact_ref"),
            ),
        )
        if client_idem:
            conn.execute(
                "INSERT INTO idempotency_keys(client_key, job_id) VALUES (?,?)",
                (client_idem, job_id),
            )
        conn.commit()
    finally:
        conn.close()
    return get_job(job_id)


def agent_complete(
    *,
    job_id: str,
    test_exit_code: int,
    logs_ref: str | None,
) -> dict[str, Any]:
    meta = get_job(job_id)
    if meta["status"] == "succeeded":
        raise ArwError("ARW_CONFLICT", "Job 已成功")
    payload = json.loads(meta.get("payload") or "{}")
    # capability from work item
    wi = pipeline.get_work_item(meta["work_item_id"])
    cap = caps.get_capability(wi["capability_id"])["capability"]
    try:
        agent_job = cursor_complete(
            job_id=job_id,
            capability_id=cap["capability_id"],
            version=cap["version"],
            test_exit_code=test_exit_code,
            logs_ref=logs_ref,
        )
    except ArwError:
        conn = connect()
        try:
            conn.execute(
                "UPDATE jobs SET status='failed', error_code='ARW_AGENT_FAILED', updated_at=datetime('now') WHERE id=?",
                (job_id,),
            )
            conn.commit()
        finally:
            conn.close()
        raise

    conn = connect()
    try:
        conn.execute(
            """
            UPDATE jobs SET status='succeeded', result_ref=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (agent_job.get("artifact_ref"), job_id),
        )
        conn.commit()
    finally:
        conn.close()
    # 架构：coding 成功 → stage 5→6
    from app.features.pipeline.stages import try_advance

    try_advance(wi["id"], 6)
    return get_job(job_id)


def get_job(job_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"job 不存在: {job_id}")
        return dict(r)
    finally:
        conn.close()


def create_generic_job(
    *,
    type_: str,
    work_item_id: str,
    payload: dict,
    actor_id: str,
    client_idem: str | None,
) -> dict[str, Any]:
    """通用 jobs 入口；coding 类型走 Gate。"""
    if type_ == "coding":
        return start_coding(
            work_item_id=work_item_id,
            agent_id=payload.get("agent_id", "cursor"),
            actor_id=actor_id,
            client_idem=client_idem,
        )
    raise ArwError("ARW_VALIDATION_ERROR", f"暂不支持 job type={type_}")
