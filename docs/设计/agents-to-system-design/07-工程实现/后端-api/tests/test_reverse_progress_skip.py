"""逆向进度：跳过未执行步骤必须标 skipped，不得假绿 done。"""

from __future__ import annotations

import json
import uuid

from app.features.projects.reverse_jobs import _progress_init, bump_reverse_progress
from app.platform.sqlite_meta import connect


def test_bump_marks_unvisited_steps_skipped_not_done():
    jid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES(?, 'project.node.reverse', NULL, 'running', ?, '{}')
            """,
            (jid, f"test-{jid}"),
        )
        conn.commit()
    finally:
        conn.close()

    try:
        _progress_init(jid, project_id="p", node_id="n", verb="lookup_bd_operator")
        bump_reverse_progress(jid, "flow", message="整理业务流参考")
        bump_reverse_progress(jid, "schema", message="结构摘要")
        # 旧逻辑会把未跑的 capture 标成 done；现必须 skipped
        bump_reverse_progress(jid, "bind", message="查找/绑定本 FormId 录包")

        conn = connect()
        try:
            row = conn.execute("SELECT payload FROM jobs WHERE id=?", (jid,)).fetchone()
            steps = json.loads(row["payload"])["progress"]
        finally:
            conn.close()
        by = {s["id"]: s["status"] for s in steps}
        assert by["queued"] == "done"
        assert by["flow"] == "done"
        assert by["schema"] == "done"
        assert by["capture"] == "skipped"
        assert by["bind"] == "running"
    finally:
        conn = connect()
        try:
            conn.execute("DELETE FROM jobs WHERE id=?", (jid,))
            conn.commit()
        finally:
            conn.close()
