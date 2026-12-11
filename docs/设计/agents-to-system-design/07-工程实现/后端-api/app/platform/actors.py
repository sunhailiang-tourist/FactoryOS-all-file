"""
本地假用户（S0）。

作用：Must 身份与后续 SoD 的 actor_id 来源。
业务关联：产品 RACI / X-Actor-Id。
上游：lifespan seed。
下游：鉴权依赖（S1+）。
关联文档：产品规格 v0.2.1 · ADR-ARW-009
"""

from __future__ import annotations

import json

from app.platform.sqlite_meta import connect, init_schema

# S0 种子用户：业务专家 / IT / 审计 / 管理员
SEED_ACTORS: list[dict[str, object]] = [
    {
        "actor_id": "actor_biz",
        "display_name": "业务专家",
        "roles": ["biz"],
    },
    {
        "actor_id": "actor_it",
        "display_name": "IT逆向",
        "roles": ["it"],
    },
    {
        "actor_id": "actor_audit",
        "display_name": "审计",
        "roles": ["audit"],
    },
    {
        "actor_id": "actor_admin",
        "display_name": "管理员",
        "roles": ["admin", "it"],
    },
]


def seed_actors() -> None:
    """幂等写入种子 actors。"""
    init_schema()
    conn = connect()
    try:
        for a in SEED_ACTORS:
            conn.execute(
                """
                INSERT OR IGNORE INTO actors(actor_id, display_name, roles)
                VALUES (?, ?, ?)
                """,
                (
                    a["actor_id"],
                    a["display_name"],
                    json.dumps(a["roles"], ensure_ascii=False),
                ),
            )
        conn.commit()
    finally:
        conn.close()


def list_actors() -> list[dict[str, object]]:
    """列出全部 actors（roles 已解析为 list）。"""
    init_schema()
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT actor_id, display_name, roles FROM actors ORDER BY actor_id"
        ).fetchall()
        out: list[dict[str, object]] = []
        for r in rows:
            out.append(
                {
                    "actor_id": r["actor_id"],
                    "display_name": r["display_name"],
                    "roles": json.loads(r["roles"]),
                }
            )
        return out
    finally:
        conn.close()
