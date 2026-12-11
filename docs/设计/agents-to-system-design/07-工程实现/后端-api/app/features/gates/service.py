"""
Gate / HITL / SoD。

功能：decide 强制 snapshot；SoD 开时 Gate 人 ≠ 编码人。
关联：API-MUST HITL · 产品 RACI · S4 DoD · SMART M5。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.features.capabilities import service as caps
from app.features.pipeline import service as pipeline
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect


def get_sod() -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT enabled, rules_json FROM sod_config WHERE id=1").fetchone()
        return {
            "enabled": bool(r["enabled"]),
            "rules": json.loads(r["rules_json"]),
        }
    finally:
        conn.close()


def set_sod(*, enabled: bool, rules: dict | None, actor: dict) -> dict[str, Any]:
    if "admin" not in actor.get("roles", []):
        raise ArwError("ARW_FORBIDDEN", "仅 admin 可改 SoD")
    rules = rules or get_sod()["rules"]
    conn = connect()
    try:
        conn.execute(
            "UPDATE sod_config SET enabled=?, rules_json=? WHERE id=1",
            (1 if enabled else 0, json.dumps(rules, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    return get_sod()


def decide(
    *,
    gate_id: str,
    work_item_id: str,
    decision: str,
    comment: str,
    seen_evidence_ids: list[str],
    seen_risk_class: str,
    actor_id: str,
) -> dict[str, Any]:
    if decision not in {"approve", "reject"}:
        raise ArwError("ARW_VALIDATION_ERROR", "decision 须为 approve|reject")
    if not comment or not seen_evidence_ids or not seen_risk_class:
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "comment / seen_evidence_ids / seen_risk_class 必填",
        )
    wi = pipeline.get_work_item(work_item_id)
    snapshot = {
        "gate_id": gate_id,
        "work_item_id": work_item_id,
        "pipeline_stage": wi["pipeline_stage"],
        "intended_action": "advance_after_capability_review",
        "evidence_summary": seen_evidence_ids,
        "risk_class": seen_risk_class,
        "consequence": "批准后允许触发编码；拒绝则 capability 回 draft",
        "comment": comment,
    }
    gid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO gate_decisions(
              id, work_item_id, gate_type, actor_id, decision, comment, snapshot_json
            ) VALUES (?,?,?,?,?,?,?)
            """,
            (
                gid,
                work_item_id,
                gate_id,
                actor_id,
                decision,
                comment,
                json.dumps(snapshot, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    if wi.get("capability_id"):
        if decision == "approve":
            if int(wi["pipeline_stage"]) != 4:
                raise ArwError(
                    "ARW_GATE_BLOCKED",
                    f"Gate 须在 stage=4（已提交审核），当前={wi['pipeline_stage']}",
                )
            caps.set_status(wi["capability_id"], "verified")
            # 架构：Gate approve → stage 4→5
            from app.features.pipeline.stages import try_advance

            try_advance(work_item_id, 5)
        else:
            caps.set_status(wi["capability_id"], "draft")

    return {
        "id": gid,
        "decision": decision,
        "snapshot": snapshot,
        "actor_id": actor_id,
    }


def assert_can_encode(*, work_item_id: str, actor_id: str) -> None:
    """编码前：须已 Gate approve；SoD 开则 Gate 人 ≠ 当前人。"""
    wi = pipeline.get_work_item(work_item_id)
    conn = connect()
    try:
        gate = conn.execute(
            """
            SELECT * FROM gate_decisions
            WHERE work_item_id=? AND decision='approve'
            ORDER BY created_at DESC LIMIT 1
            """,
            (work_item_id,),
        ).fetchone()
    finally:
        conn.close()
    if not gate:
        raise ArwError("ARW_GATE_BLOCKED", "未通过 Gate，禁止编码")
    sod = get_sod()
    if sod["enabled"] and gate["actor_id"] == actor_id:
        raise ArwError("ARW_SOD_VIOLATION", "SoD：Gate 通过人不得触发编码")
    # 架构：Gate 后为 stage 5，方可编码
    if int(wi["pipeline_stage"]) < 5:
        raise ArwError("ARW_GATE_BLOCKED", "pipeline_stage 未到可编码阶段（须 Gate 后 stage≥5）")
