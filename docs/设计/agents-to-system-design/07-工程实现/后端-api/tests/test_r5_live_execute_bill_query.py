"""
R5 真 live：FieldKeys 从黄金 fieldKeys 决议；live 无 CDP → live_session_unavailable；
fixture 注入模拟 EQ 行可对齐（不连金蝶）。
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from app.features.projects.reverse_jobs import (
    GOLD_SAMPLES_MIN,
    advance_reverse_job,
    run_r5_code_and_live_verify,
)
from app.platform.sqlite_meta import connect, init_schema
from app.platform.workspace import reverse_evidence_dir


def _seed(*, samples: list[dict], field_keys_adj: list[str] | None) -> str:
    init_schema()
    pid = str(uuid.uuid4())
    mid = str(uuid.uuid4())
    nid = str(uuid.uuid4())
    jid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "R5真live", "金蝶云星空-演示", "ready"),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, NULL, 'module', '公共资料', '/bd', 'draft', 'draft', NULL)
            """,
            (mid, pid),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, ?, 'function', '业务员列表', '/bd/op', 'draft', 'standby', 'lookup_bd_operator')
            """,
            (nid, pid, mid),
        )
        evidence = reverse_evidence_dir(
            project_name="金蝶云星空-演示",
            module_name="公共资料",
            function_name="业务员列表",
            job_id=jid,
        )
        (evidence / "gold").mkdir(parents=True, exist_ok=True)
        (evidence / "gold" / "compare.json").write_text(
            json.dumps(
                {"ok": True, "observed_field_keys": ["FNumber,FName"]},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        (evidence / "gold" / "samples.json").write_text(
            json.dumps({"samples": samples, "source": "pytest_r5_live"}, ensure_ascii=False),
            encoding="utf-8",
        )
        payload = {
            "project_id": pid,
            "node_id": nid,
            "phase": "r2_adjudicated",
            "evidence_dir": str(evidence),
            "adjudication": {
                "form_id": "BD_OPERATOR",
                "field_keys": field_keys_adj if field_keys_adj is not None else [],
                "authoritative": True,
                "banned_sources": [],
            },
        }
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES(?, 'leaf_reverse', NULL, 'needs_human', ?, ?)
            """,
            (jid, f"r5-live-{jid}", json.dumps(payload, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    return jid


def test_r5_resolves_field_keys_from_sample_and_aligns_offline(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    samples = [
        {"raw": ["A001", "张三"], "fieldKeys": "FNumber,FName", "source": "har_response"},
        {"raw": ["A002", "李四"], "fieldKeys": "FNumber,FName", "source": "har_response"},
    ]
    jid = _seed(samples=samples, field_keys_adj=[])
    advance_reverse_job(job_id=jid, actor_id="actor_biz")
    out = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["result"]["phase"] == "r5_code_verified"
    live = out["result"]["live_verify"]
    assert live["mode"] == "local_db_contract"
    assert live["field_keys"] == ["FNumber", "FName"]
    assert live["ok"] is True
    assert live.get("init_ok") is True
    cap = Path(out["result"]["capability_path"])
    code = cap / "R5" / "代码包"
    reg = json.loads((code / "register.json").read_text(encoding="utf-8"))
    assert reg["invoke"]["callable"] == "run"
    assert reg["field_keys"] == ["FNumber", "FName"]
    # 无 fixture 亦可独立跑
    import os
    import subprocess
    import sys

    env = os.environ.copy()
    env["ARW_EQ_MODE"] = "local_db"
    env.pop("ARW_EQ_FIXTURE_JSON", None)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "from index import run; import json; print(json.dumps(run({'limit':10})))",
        ],
        cwd=str(code),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    standalone = json.loads(proc.stdout)
    assert standalone.get("ok") is True
    assert standalone.get("mode") == "local_db"
    assert len(standalone.get("rows") or []) >= GOLD_SAMPLES_MIN


def test_r5_live_blocks_without_cdp_session(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "live")
    samples = [
        {"raw": ["A001", "张三"], "fieldKeys": "FNumber,FName"},
        {"raw": ["A002", "李四"], "fieldKeys": "FNumber,FName"},
    ]
    jid = _seed(samples=samples, field_keys_adj=["FNumber", "FName"])
    advance_reverse_job(job_id=jid, actor_id="actor_biz")

    def _no_cdp(**kwargs):
        return {"ok": False, "reason": "live_session_unavailable", "rows": []}

    monkeypatch.setattr(
        "app.features.projects.reverse_jobs.execute_bill_query_via_cdp_sync",
        _no_cdp,
    )
    out = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    assert out["result"]["phase"] == "r5_blocked"
    blockers = list(out["result"].get("blockers") or [])
    assert "live_session_unavailable" in blockers
    live = out["result"]["live_verify"]
    assert live["mode"] == "live_execute_bill_query"
    assert live["ok"] is False
