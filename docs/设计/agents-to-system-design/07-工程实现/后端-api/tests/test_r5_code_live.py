"""
R5：R4 之后契约桥 + 代码包 + 叶黄金字段核验。

不连金蝶。fixture 样例可带 fixture_row 占位；声明 field_keys 时输出合同须对齐。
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


def _seed_r4(*, sample_count: int, field_keys: list[str] | None = None) -> tuple[str, Path]:
    init_schema()
    pid = str(uuid.uuid4())
    mid = str(uuid.uuid4())
    nid = str(uuid.uuid4())
    jid = str(uuid.uuid4())
    keys = field_keys if field_keys is not None else ["FBillNo"]
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "R5闸项目", "金蝶云星空-演示", "ready"),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, NULL, 'module', '销售管理', '/sales', 'draft', 'draft', NULL)
            """,
            (mid, pid),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, ?, 'function', '销售订单成交价回查', '/sales/deal', 'draft', 'standby', 'lookup_deal_price')
            """,
            (nid, pid, mid),
        )
        evidence = reverse_evidence_dir(
            project_name="金蝶云星空-演示",
            module_name="销售管理",
            function_name="销售订单成交价回查",
            job_id=jid,
        )
        (evidence / "gold").mkdir(parents=True, exist_ok=True)
        (evidence / "gold" / "compare.json").write_text(
            json.dumps({"ok": True, "reason": ""}, ensure_ascii=False),
            encoding="utf-8",
        )
        samples = []
        for i in range(sample_count):
            row = {"fixture_row": i, "note": "r5-fixture"}
            for k in keys:
                row[k] = f"v{i}-{k}"
            samples.append(row)
        (evidence / "gold" / "samples.json").write_text(
            json.dumps({"samples": samples, "source": "pytest_r5"}, ensure_ascii=False),
            encoding="utf-8",
        )
        payload = {
            "project_id": pid,
            "node_id": nid,
            "phase": "r2_adjudicated",
            "evidence_dir": str(evidence),
            "adjudication": {
                "form_id": "SAL_SaleOrder",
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
            (jid, f"r5-gate-{jid}", json.dumps(payload, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    return jid, evidence


def test_r5_writes_code_package_and_verifies_fields(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    monkeypatch.delenv("ARW_GOLD_ALIGN_POLICY", raising=False)
    jid, evidence = _seed_r4(sample_count=GOLD_SAMPLES_MIN)
    adv = advance_reverse_job(job_id=jid, actor_id="actor_biz")
    assert adv["result"]["phase"] == "r4_capability_draft"
    out = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["status"] != "succeeded"
    result = out["result"]
    assert result["phase"] == "r5_code_verified"
    assert result["blockers"] == ["awaiting_r6_publish_or_agent"]
    cap = Path(result["capability_path"])
    assert (cap / "R5" / "capability.bridge.json").is_file()
    code = cap / "R5" / "代码包"
    assert (code / "lookup.py").is_file()
    assert (code / "index.py").is_file()
    assert (code / "register.json").is_file()
    assert (code / "requirements.txt").is_file()
    assert (code / "readme.md").is_file()
    assert (code / "controller" / "query_controller.py").is_file()
    assert (code / "service" / "bill_query_service.py").is_file()
    assert (code / "model" / "query_models.py").is_file()
    assert (code / "db" / "业务" / "execute_bill_query.py").is_file()
    assert (code / "db" / "部署" / "runtime_config.py").is_file()
    bridge = json.loads((cap / "R5" / "capability.bridge.json").read_text(encoding="utf-8"))
    assert bridge["code_root"] == "R5/代码包/"
    assert bridge["pool_mirror"] is False
    assert bridge["capability_id"]
    assert bridge["field_keys"] == ["FBillNo"]
    live = json.loads((cap / "R5" / "live_verify.json").read_text(encoding="utf-8"))
    assert live["ok"] is True
    assert live["sample_count"] == GOLD_SAMPLES_MIN
    assert live["mode"] == "local_db_contract"
    assert live.get("init_ok") is True
    assert live.get("gold_align") == "hard_pass"
    assert live.get("gold_policy") == "soft"
    assert "真 live" not in str(result.get("message") or "")
    assert int(live.get("biz_seed_count") or 0) >= GOLD_SAMPLES_MIN
    assert "live_execute_bill_query_not_wired" not in list(live.get("reasons") or [])
    assert isinstance(live.get("agent_corroboration"), dict)
    assert live["agent_corroboration"].get("blocks_execution") is False
    assert (code / "scripts" / "init_all.py").is_file()
    assert (code / "sql" / "001_schema.sql").is_file()
    assert (code / "data" / "capability.sqlite").is_file()
    reg = json.loads((code / "register.json").read_text(encoding="utf-8"))
    assert reg["status"] == "package_ready"
    assert reg["init"]["python"] == "scripts/init_all.py"


def test_r5_blocks_without_r4(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    jid, _ = _seed_r4(sample_count=GOLD_SAMPLES_MIN)
    # 未 advance：仍为 r2
    from app.platform.errors import ArwError

    try:
        run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
        raise AssertionError("expected ArwError")
    except ArwError as e:
        assert e.code == "ARW_BAD_REQUEST"


def test_r5_blocks_when_sample_missing_field_keys(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    init_schema()
    pid = str(uuid.uuid4())
    mid = str(uuid.uuid4())
    nid = str(uuid.uuid4())
    jid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "R5缺字段", "金蝶云星空-演示", "ready"),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, NULL, 'module', '销售管理', '/sales', 'draft', 'draft', NULL)
            """,
            (mid, pid),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, parent_id, kind, name, path, status, lifecycle, verb)
            VALUES(?, ?, ?, 'function', '成交价', '/sales/deal', 'draft', 'standby', 'lookup_deal_price')
            """,
            (nid, pid, mid),
        )
        evidence = reverse_evidence_dir(
            project_name="金蝶云星空-演示",
            module_name="销售管理",
            function_name="成交价",
            job_id=jid,
        )
        (evidence / "gold").mkdir(parents=True, exist_ok=True)
        (evidence / "gold" / "compare.json").write_text(
            json.dumps({"ok": True}, ensure_ascii=False), encoding="utf-8"
        )
        # 无 fixture_row、亦无 FBillNo → 字段级应失败
        (evidence / "gold" / "samples.json").write_text(
            json.dumps(
                {"samples": [{"other": 1}, {"other": 2}], "source": "pytest_r5_miss"},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        payload = {
            "project_id": pid,
            "node_id": nid,
            "phase": "r2_adjudicated",
            "evidence_dir": str(evidence),
            "adjudication": {
                "form_id": "SAL_SaleOrder",
                "field_keys": ["FBillNo"],
                "authoritative": True,
                "banned_sources": [],
            },
        }
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES(?, 'leaf_reverse', NULL, 'needs_human', ?, ?)
            """,
            (jid, f"r5-miss-{jid}", json.dumps(payload, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    # soft 先过 R3（usable=0 仍写 R4）；R5 用 strict 验证脏/不可归一仍 blocked
    monkeypatch.setenv("ARW_GOLD_ALIGN_POLICY", "soft")
    advance_reverse_job(job_id=jid, actor_id="actor_biz")
    monkeypatch.setenv("ARW_GOLD_ALIGN_POLICY", "strict")
    out = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["result"]["phase"] == "r5_blocked"
    blockers = list(out["result"].get("blockers") or [])
    assert "awaiting_r5_code_and_live_verify" not in blockers
    # strict：样例无声明字段 / 不可归一 → 对齐失败
    assert any(
        ("field_keys_missing" in str(b))
        or ("gold_row_unnormalizable" in str(b))
        or ("aligned_gold" in str(b))
        or ("gold_not_in_eq" in str(b))
        or ("gold_align" in str(b))
        for b in blockers
    )


def test_r5_soft_pass_with_dirty_rows(tmp_path, monkeypatch):
    """C-T1：soft + 脏行 + 足够真行 → verified + soft_pass。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    monkeypatch.delenv("ARW_GOLD_ALIGN_POLICY", raising=False)
    jid, evidence = _seed_r4(sample_count=GOLD_SAMPLES_MIN, field_keys=["FNumber", "FName"])
    # 追加脏 raw dict
    gold_path = evidence / "gold" / "samples.json"
    doc = json.loads(gold_path.read_text(encoding="utf-8"))
    samples = list(doc.get("samples") or [])
    # 改写为 raw 列表 + 脏行
    samples = [
        {"raw": ["A001", "岗1"], "fieldKeys": "FNumber,FName"},
        {"raw": ["A002", "岗2"], "fieldKeys": "FNumber,FName"},
        {"raw": {"Service.aspx": True, "store": {}}, "fieldKeys": "FNumber,FName"},
    ]
    gold_path.write_text(
        json.dumps({"samples": samples, "source": "pytest_soft"}, ensure_ascii=False),
        encoding="utf-8",
    )
    advance_reverse_job(job_id=jid, actor_id="actor_biz")
    out = run_r5_code_and_live_verify(job_id=jid, actor_id="actor_biz")
    assert out["result"]["phase"] == "r5_code_verified"
    live = out["result"]["live_verify"]
    assert live["ok"] is True
    assert live["gold_align"] == "soft_pass"
    assert 2 in list(live.get("skipped_unnormalizable") or [])
    assert "真 live" not in str(out["result"].get("message") or "")
