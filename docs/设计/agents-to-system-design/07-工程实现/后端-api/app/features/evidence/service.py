"""
证据 Job 服务。

功能：创建异步语义 Job（S2 同步执行 Adapter 便于可靠验收）；写 artifacts。
关联：API-MUST evidence/jobs · GWT#5。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from adapters.rea import collect_behavior
from adapters.schemacrawler import collect_structure
from app.features.pipeline import service as pipeline
from app.features.targets.service import get_target
from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect

_ADAPTERS = {"schemacrawler", "rea"}


def create_evidence_job(
    *,
    target_id: str,
    adapter: str,
    work_item_id: str,
    actor_id: str,
    har_path: str | None = None,
) -> dict[str, Any]:
    if adapter not in _ADAPTERS:
        raise ArwError("ARW_VALIDATION_ERROR", f"adapter 须为 {_ADAPTERS}")
    get_target(target_id)
    wi = pipeline.get_work_item(work_item_id)
    if wi["target_id"] != target_id:
        raise ArwError("ARW_CONFLICT", "work_item 与 target 不匹配")

    job_id = str(uuid.uuid4())
    evidence_id = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES (?,?,?,?,?,?)
            """,
            (
                job_id,
                f"evidence:{adapter}",
                work_item_id,
                "running",
                f"{job_id}:evidence",
                json.dumps(
                    {"target_id": target_id, "adapter": adapter, "evidence_id": evidence_id},
                    ensure_ascii=False,
                ),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        if adapter == "schemacrawler":
            summary = collect_structure(evidence_id)
        else:
            summary = collect_behavior(evidence_id, har_path=har_path)
        status = "succeeded"
        err = None
    except ArwError as exc:
        summary = {"error": exc.message, "code": exc.code}
        status = "failed"
        err = exc.code
        _finish_job(job_id, status, None, err)
        _store_artifact(
            evidence_id, work_item_id, adapter, summary.get("path") or "", None, summary, job_id, status
        )
        raise

    _store_artifact(
        evidence_id,
        work_item_id,
        adapter,
        summary["path"],
        summary.get("sha256"),
        summary,
        job_id,
        status,
    )
    _finish_job(job_id, status, summary["path"], None)
    # 架构：evidence 成功 → stage 2→3（须已 probe 到 2）
    from app.features.pipeline.stages import try_advance

    try:
        try_advance(work_item_id, 3)
    except ArwError:
        # 未到 stage2 时不静默升阶段；由调用方先 probe
        pass

    append_event(
        "evidence.job",
        {"job_id": job_id, "adapter": adapter, "evidence_id": evidence_id, "status": status},
        actor_id=actor_id,
    )
    return get_evidence_job(job_id)


def _finish_job(job_id: str, status: str, result_ref: str | None, error_code: str | None) -> None:
    conn = connect()
    try:
        conn.execute(
            """
            UPDATE jobs SET status=?, result_ref=?, error_code=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (status, result_ref, error_code, job_id),
        )
        conn.commit()
    finally:
        conn.close()


def _store_artifact(
    evidence_id: str,
    work_item_id: str,
    adapter: str,
    path: str,
    sha256: str | None,
    summary: dict,
    job_id: str,
    status: str,
) -> None:
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO evidence_artifacts(
              evidence_id, work_item_id, adapter, path, sha256, summary_json, job_id, status
            ) VALUES (?,?,?,?,?,?,?,?)
            """,
            (
                evidence_id,
                work_item_id,
                adapter,
                path,
                sha256,
                json.dumps(summary, ensure_ascii=False),
                job_id,
                status,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_evidence_job(job_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        j = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not j:
            raise ArwError("ARW_NOT_FOUND", f"evidence job 不存在: {job_id}")
        job = dict(j)
        art = conn.execute(
            "SELECT * FROM evidence_artifacts WHERE job_id=?", (job_id,)
        ).fetchone()
        summary = None
        if art:
            summary = json.loads(art["summary_json"] or "{}")
        return {"job": job, "summary": summary}
    finally:
        conn.close()
