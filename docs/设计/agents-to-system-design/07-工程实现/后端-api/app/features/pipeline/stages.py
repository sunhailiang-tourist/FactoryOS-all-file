"""
流水线阶段推进（架构 §8.2 真源）。

0 授权有效绑定 → 1
1 Target probe OK → 2
2 evidence 成功 → 3
3 capability 提交审核 → 4
4 Gate approve → 5
5 coding 成功 → 6
6 verify 绿 → 7
7 publish 冻结 → 8

禁止跳步；由业务动作调用 try_advance，禁止测里手推作为主路径。
"""

from __future__ import annotations

from app.features.pipeline.service import get_work_item, set_stage
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect

# 架构动作说明（文档对齐，供日志/审计）
STAGE_ACTIONS = {
    1: "authorization_bound",
    2: "target_probe_ok",
    3: "evidence_succeeded",
    4: "capability_submitted_review",
    5: "gate_approved",
    6: "coding_succeeded",
    7: "verify_passed",
    8: "publish_frozen",
}


def try_advance(work_item_id: str, to_stage: int) -> dict:
    """
    仅当当前 stage == to_stage-1 时推进；否则忽略（幂等）或已更高则忽略。

    跳步（当前 < to_stage-1）→ ARW_CONFLICT。
    """
    wi = get_work_item(work_item_id)
    cur = int(wi["pipeline_stage"])
    if cur >= to_stage:
        return wi
    if cur == to_stage - 1:
        return set_stage(work_item_id, to_stage, expect_from=cur)
    raise ArwError(
        "ARW_CONFLICT",
        f"阶段未到：当前={cur}，不能直接到 {to_stage}（动作={STAGE_ACTIONS.get(to_stage)}）",
    )


def advance_targets_work_items(target_id: str, to_stage: int) -> int:
    """将该 Target 下所有 open work_item 尝试推进到 to_stage；返回成功条数。"""
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT id, pipeline_stage FROM pipeline_work_items
            WHERE target_id=? AND status='open'
            """,
            (target_id,),
        ).fetchall()
    finally:
        conn.close()
    n = 0
    for r in rows:
        cur = int(r["pipeline_stage"])
        if cur == to_stage - 1:
            try_advance(r["id"], to_stage)
            n += 1
    return n


def advance_capability_work_items(capability_id: str, to_stage: int) -> int:
    """将该 capability 绑定的 open work_item 尝试推进。"""
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT id, pipeline_stage FROM pipeline_work_items
            WHERE capability_id=? AND status='open'
            """,
            (capability_id,),
        ).fetchall()
    finally:
        conn.close()
    n = 0
    for r in rows:
        if int(r["pipeline_stage"]) == to_stage - 1:
            try_advance(r["id"], to_stage)
            n += 1
    return n
