"""
方案 B + 一步到位：advance 挂 units；R5 全遍历；硬门禁；绑定后全绿。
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


def _seed_with_parallel(*, sample_count: int, with_bindings: bool = False) -> tuple[str, Path]:
    init_schema()
    pid = str(uuid.uuid4())
    mid = str(uuid.uuid4())
    nid = str(uuid.uuid4())
    jid = str(uuid.uuid4())
    keys = ["FNumber", "FName"]
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "单元闸项目", "金蝶云星空", "ready"),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, NULL, 'module', '公共资料', '/base', 'draft', 'draft', NULL)
            """,
            (mid, pid),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, ?, 'function', '业务员列表', '/base/op', 'draft', 'standby', 'lookup_bd_operator')
            """,
            (nid, pid, mid),
        )
        evidence = reverse_evidence_dir(
            project_name="金蝶云星空",
            module_name="公共资料",
            function_name="业务员列表",
            job_id=jid,
        )
        (evidence / "gold").mkdir(parents=True, exist_ok=True)
        (evidence / "gold" / "compare.json").write_text(
            json.dumps({"ok": True, "reason": ""}, ensure_ascii=False),
            encoding="utf-8",
        )
        samples = []
        for i in range(sample_count):
            samples.append({"FNumber": f"N{i}", "FName": f"名{i}", "fixture_row": i})
        (evidence / "gold" / "samples.json").write_text(
            json.dumps({"samples": samples, "source": "pytest_units"}, ensure_ascii=False),
            encoding="utf-8",
        )
        parallel = [
            {"id": "Save", "title": "保存"},
            {"id": "ExportData", "title": "引出"},
            {"id": "Export", "title": "导出"},
            {"id": "c93da0cd-f2f2-4721-b665-0eec3a4d0734", "title": "新增分录单据体"},
            {"id": "0b090a33-c2e4-4be8-a19e-74f206608cae", "title": "删除分录单据体"},
            {"id": "DeleteSubEntry", "title": "删除子单据体分录"},
            {"id": "NewSubEntry", "title": "新增子单据体分录"},
            {"id": "Delete", "title": "删除(空操作)"},
            {"id": "BatchAddGroup", "title": "批量添加业务组（空操作）"},
        ]
        (evidence / "checked_actions.json").write_text(
            json.dumps(
                {
                    "injectable": False,
                    "status": "not_applicable",
                    "verify": {
                        "last_result": "pass",
                        "reasons": ["no_bill_lifecycle"],
                        "confirmed_by": "human",
                    },
                    "parallel_actions": parallel,
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        if with_bindings:
            bindings = []
            for p in parallel:
                if "空操作" in p["title"]:
                    continue
                bindings.append(
                    {
                        "op_id": p["id"],
                        "gold_samples": 1,
                        "api_binding": {
                            "mode": "local_replay",
                            "method": "POST",
                            "path": f"/k3cloud/mock/{p['id']}",
                            "recorded_response": {"ok": True, "op": p["id"]},
                        },
                    }
                )
            (evidence / "unit_bindings.json").write_text(
                json.dumps({"version": 1, "bindings": bindings}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        payload = {
            "project_id": pid,
            "node_id": nid,
            "phase": "r2_adjudicated",
            "evidence_dir": str(evidence),
            "adjudication": {
                "form_id": "BD_OPERATOR",
                "field_keys": keys,
                "authoritative": True,
                "banned_sources": [],
            },
        }
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES(?, 'leaf_reverse', NULL, 'needs_human', ?, ?)
            """,
            (jid, f"units-gate-{jid}", json.dumps(payload, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    return jid, evidence


def test_r5_hard_gate_blocks_when_units_missing_binding(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    jid, evidence = _seed_with_parallel(sample_count=GOLD_SAMPLES_MIN, with_bindings=False)
    adv = advance_reverse_job(job_id=jid, actor_id="actor_biz")
    assert adv["result"]["phase"] == "r4_capability_draft"
    draft = json.loads(
        (Path(adv["result"]["capability_path"]) / "R4" / "capability.draft.json").read_text(
            encoding="utf-8"
        )
    )
    assert draft.get("units_summary", {}).get("total") == 10
    form_ops = [u for u in draft["units"] if u.get("kind") == "form_operation"]
    assert len(form_ops) == 9
    noop = [u for u in form_ops if u.get("noop_allowed")]
    assert len(noop) == 2

    # FD-CORR H8：默认 slice；显式 full 才整叶 blocked 死刑（旧 T 断言迁到 full）
    out_slice = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    assert out_slice["status"] == "needs_human"
    assert out_slice["result"].get("closure_mode") == "slice"
    # 默认 slice：lookup/noop 已绿时不得因写类 blocked 整叶 r5_blocked
    assert out_slice["result"]["phase"] == "r5_code_verified"
    assert out_slice["result"].get("closure_backlog") is not None

    out = run_r5_code_and_live_verify(
        job_id=jid, actor_id="actor_biz", closure_mode="full"
    )
    assert out["status"] == "needs_human"
    result = out["result"]
    assert result["phase"] == "r5_blocked"
    assert result.get("closure_mode") == "full"
    summary = result.get("units_summary") or {}
    assert summary.get("total") == 10
    assert summary.get("ready") == 3  # lookup + 2 noop
    assert summary.get("blocked") == 7
    blockers = result.get("blockers") or []
    assert any(str(b).startswith("units_not_all_verified:") for b in blockers)
    assert not any(str(b).startswith("units_silent_drop:") for b in blockers)

    cap = Path(result["capability_path"])
    for u in form_ops:
        rel = str(u.get("package_rel") or "")
        assert (cap / rel / "register.json").is_file(), rel
        assert (cap / rel / "status.json").is_file(), rel


def test_r5_all_units_verified_with_bindings(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    jid, _evidence = _seed_with_parallel(sample_count=GOLD_SAMPLES_MIN, with_bindings=True)
    advance_reverse_job(job_id=jid, actor_id="actor_biz")
    out = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    result = out["result"]
    assert result["phase"] == "r5_code_verified"
    summary = result.get("units_summary") or {}
    assert summary.get("total") == 10
    assert summary.get("ready") == 10
    assert summary.get("blocked") == 0
    assert "awaiting_r6_publish_or_agent" in (result.get("blockers") or [])

    cap = Path(result["capability_path"])
    # 非 noop 须有 execute.py
    save_dir = cap / "R5" / "units" / "Save"
    assert (save_dir / "execute.py").is_file()
    assert (save_dir / "manifest.json").is_file()
