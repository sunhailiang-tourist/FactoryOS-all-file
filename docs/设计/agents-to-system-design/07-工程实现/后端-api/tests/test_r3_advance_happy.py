"""
R3 黄金闸幸福/失败路径：对照文件 + 样例条数 → advance 相位。

不连金蝶。samples 只作门禁计数夹具（R3 现行只数条），不是产品黄金验收。
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from app.features.projects.reverse_jobs import GOLD_SAMPLES_MIN, advance_reverse_job
from app.platform.sqlite_meta import connect, init_schema
from app.platform.workspace import reverse_evidence_dir


def _seed_job(
    *,
    ws: Path,
    compare_ok: bool,
    sample_count: int,
    authoritative: bool = True,
) -> tuple[str, Path]:
    init_schema()
    pid = str(uuid.uuid4())
    mid = str(uuid.uuid4())
    nid = str(uuid.uuid4())
    jid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "R3闸项目", "金蝶云星空-演示", "ready"),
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
            json.dumps({"ok": compare_ok, "reason": "" if compare_ok else "field_keys_mismatch"}, ensure_ascii=False),
            encoding="utf-8",
        )
        (evidence / "gold" / "samples.json").write_text(
            json.dumps(
                {
                    "samples": [{"fixture_row": i, "note": "gate-count-only"} for i in range(sample_count)],
                    "source": "pytest_r3_gate_fixture",
                },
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
                "authoritative": authoritative,
                "banned_sources": [],
            },
        }
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES(?, 'leaf_reverse', NULL, 'needs_human', ?, ?)
            """,
            (jid, f"r3-gate-{jid}", json.dumps(payload, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    return jid, evidence


def test_advance_writes_r4_when_compare_ok_and_samples_meet_min(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    jid, evidence = _seed_job(ws=tmp_path, compare_ok=True, sample_count=GOLD_SAMPLES_MIN)
    out = advance_reverse_job(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["status"] != "succeeded"
    result = out["result"]
    assert result["phase"] == "r4_capability_draft"
    assert result["blockers"] == ["awaiting_r5_code_and_live_verify"]
    cap = Path(result["capability_path"])
    assert cap.is_dir()
    assert (cap / "R4" / "capability.draft.json").is_file()
    draft = json.loads((cap / "R4" / "capability.draft.json").read_text(encoding="utf-8"))
    assert draft["form_id"] == "SAL_SaleOrder"
    assert draft["gold_sample_count"] == GOLD_SAMPLES_MIN
    assert draft["code_package"] == "R5/代码包/"
    verify = json.loads((cap / "R3" / "verify.json").read_text(encoding="utf-8"))
    assert verify["ok"] is True
    assert verify["sample_count"] == GOLD_SAMPLES_MIN
    assert evidence.name == "R1"


def test_advance_blocks_when_compare_not_ok(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    jid, _evidence = _seed_job(ws=tmp_path, compare_ok=False, sample_count=GOLD_SAMPLES_MIN)
    out = advance_reverse_job(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["result"]["phase"] == "strategy_not_ready"
    assert "capability_path" not in out["result"]


def test_advance_soft_writes_r4_when_samples_below_min(tmp_path, monkeypatch):
    """D3：默认 soft · usable<MIN 仍写 R4 + seed_incomplete。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    monkeypatch.delenv("ARW_GOLD_ALIGN_POLICY", raising=False)
    jid, evidence = _seed_job(ws=tmp_path, compare_ok=True, sample_count=GOLD_SAMPLES_MIN - 1)
    out = advance_reverse_job(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["result"]["phase"] == "r4_capability_draft"
    assert "seed_incomplete" in list(out["result"].get("blockers") or [])
    verify = json.loads((evidence.parent / "R3" / "verify.json").read_text(encoding="utf-8"))
    assert verify["ok"] is False
    assert verify.get("seed_incomplete") is True


def test_advance_strict_blocks_when_samples_below_min(tmp_path, monkeypatch):
    """D4：strict 回滚 · usable<MIN → r3_gold_blocked。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_DISCOVER_MODE", "fixture")
    monkeypatch.setenv("ARW_GOLD_ALIGN_POLICY", "strict")
    jid, evidence = _seed_job(ws=tmp_path, compare_ok=True, sample_count=GOLD_SAMPLES_MIN - 1)
    out = advance_reverse_job(job_id=jid, actor_id="actor_biz")
    assert out["status"] == "needs_human"
    assert out["result"]["phase"] == "r3_gold_blocked"
    assert "capability_path" not in out["result"]
    verify = json.loads((evidence.parent / "R3" / "verify.json").read_text(encoding="utf-8"))
    assert verify["ok"] is False
