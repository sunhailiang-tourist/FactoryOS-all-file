"""
三账号 Worker 池：门禁 / 快照 / stale / 写亲和 / 结案完整性 单测。
"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.browser_use.cfm_gap_pool import (
    classify_mutate,
    evaluate_pool_gates,
    pick_next_for_pool,
)
from adapters.browser_use.cfm_gap_run import (
    complete_batch_if_done,
    create_gap_batch,
    list_schedulable_gaps,
    load_gap_batch,
    load_gap_verdict,
    mark_batch_item_skipped,
    mark_gap_run_started,
    write_gap_list_verdict,
)
from adapters.browser_use.cfm_io import CFM_REL, GAP_BATCH_NAME, GAP_SET_NAME, GAP_VERDICT_NAME
from adapters.browser_use.cfm_quota_gate import is_quota_exhausted_text


def _write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def _seed_gaps(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    root = tmp_path / "browser_use" / "v1" / CFM_REL
    _write_json(
        root / GAP_SET_NAME,
        {
            "schema_version": "arw.cfm.gap_set.v1",
            "gaps": [
                {
                    "gap_id": "gap:BillQuery",
                    "capability_id": "BillQuery",
                    "display": "单据查询",
                    "priority": "optional",
                    "origin": "from_prior",
                    "schedule_state": "open",
                },
                {
                    "gap_id": "gap:Allocate",
                    "capability_id": "Allocate",
                    "display": "分配",
                    "priority": "optional",
                    "origin": "from_prior",
                    "schedule_state": "open",
                },
                {
                    "gap_id": "gap:lookup",
                    "capability_id": "lookup",
                    "display": "只读查询",
                    "priority": "required",
                    "origin": "from_prior",
                    "schedule_state": "open",
                },
            ],
        },
    )


def test_classify_mutate():
    assert classify_mutate("BillQuery") == "read"
    assert classify_mutate("Allocate") == "write"
    assert classify_mutate("WeirdCap", "保存单据") == "write"


def test_quota_exhausted_text():
    assert is_quota_exhausted_text("您已达到每周/每月使用上限 code 1310")
    assert not is_quota_exhausted_text("status_code: 429 rate limit retry")


def test_snapshot_stale_and_integrity(tmp_path: Path, monkeypatch):
    _seed_gaps(tmp_path, monkeypatch)
    # 先写一版假结案
    _write_json(
        tmp_path / "browser_use" / "v1" / CFM_REL / GAP_VERDICT_NAME,
        {"schema_version": "arw.cfm.gap_verdict.v1", "batch_id": "batch-old", "stale": False},
    )
    full = list_schedulable_gaps(tmp_path, truncate=False)
    assert len(full) == 3
    batch = create_gap_batch(
        tmp_path,
        project_id="p",
        node_id="n",
        mode="serial",
        candidates_full=full,
    )
    assert batch["enqueue_snapshot"]
    assert len(batch["enqueue_snapshot"]) == 3
    assert all("mutate_class" in i for i in batch["items"])
    stale = load_gap_verdict(tmp_path)
    assert stale and stale.get("stale") is True
    assert stale.get("superseded_by") == batch["batch_id"]

    # 未全终态不得 completed
    bad = write_gap_list_verdict(tmp_path, batch)
    assert bad.get("needs_repair") is True
    b2 = load_gap_batch(tmp_path)
    assert b2 and b2.get("status") == "needs_repair"

    # 全部跳过 → 可结案
    for it in batch["items"]:
        mark_batch_item_skipped(tmp_path, gap_id=it["gap_id"], reason="test")
    # 恢复 running 以便完整性门禁（needs_repair 也允许）
    b3 = load_gap_batch(tmp_path)
    assert b3
    b3["status"] = "running"
    _write_json(tmp_path / "browser_use" / "v1" / CFM_REL / GAP_BATCH_NAME, b3)
    verdict = complete_batch_if_done(tmp_path)
    assert verdict is not None
    assert verdict.get("stale") is False
    assert verdict.get("batch_id") == batch["batch_id"]


def test_write_affinity_pick(tmp_path: Path, monkeypatch):
    _seed_gaps(tmp_path, monkeypatch)
    batch = create_gap_batch(tmp_path, project_id="p", node_id="n", candidates_full=list_schedulable_gaps(tmp_path, truncate=False))
    # 标记一条 write running
    for it in batch["items"]:
        if it["mutate_class"] in {"write", "unknown"}:
            it["state"] = "running"
            break
    nxt = pick_next_for_pool(batch, write_affinity=True)
    assert nxt is not None
    assert nxt.get("mutate_class") == "read"


def test_pool_gate_default_off(monkeypatch):
    # .env 可能写 GAP_POOL=1；显式置 0 才测「关池」分支（delenv 会被 dotenv setdefault 灌回）
    monkeypatch.setenv("ARW_BU_CFM_GAP_POOL", "0")
    g = evaluate_pool_gates()
    assert g["ok"] is False
    assert "GAP_POOL=0" in g["reasons"]


def test_pool_gate_rejects_bad_json(monkeypatch):
    monkeypatch.setenv("ARW_BU_CFM_GAP_POOL", "1")
    monkeypatch.setenv("ARW_BU_CFM_GAP_POOL_ACCOUNT_OK", "1")
    monkeypatch.setenv("ARW_BU_CFM_GAP_POOL_QUOTA_PROBE", "0")
    monkeypatch.setenv("JINDIE_USERS_JSON", "not-json")
    monkeypatch.setenv("JINDIE_USERNAME", "u")
    monkeypatch.setenv("JINDIE_PASSWORD", "p")
    g = evaluate_pool_gates()
    assert g["ok"] is False
    assert any("JINDIE_USERS_JSON" in r or "有效槽" in r for r in g["reasons"])


def test_port_from_cdp_url():
    from adapters.browser_use.chrome_pool_launcher import port_from_cdp_url

    assert port_from_cdp_url("http://127.0.0.1:9223") == 9223
    assert port_from_cdp_url("http://127.0.0.1:9222/") == 9222


def test_ensure_pool_chromes_already_up(monkeypatch):
    from adapters.browser_use import chrome_pool_launcher as launch

    monkeypatch.setenv("ARW_BU_CFM_GAP_POOL_AUTO_CHROME", "1")
    monkeypatch.setattr(launch, "_cdp_ok", lambda _u: True)
    calls: list[str] = []

    def _boom(*_a, **_k):
        calls.append("popen")
        raise AssertionError("should not launch")

    monkeypatch.setattr(launch.subprocess, "Popen", _boom)
    notes = launch.ensure_pool_chromes(
        [{"cdp_url": "http://127.0.0.1:9222", "user_data_dir": "/tmp/x"}]
    )
    assert calls == []
    assert any("already_up" in n for n in notes)
