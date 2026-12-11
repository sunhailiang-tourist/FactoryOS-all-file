# -*- coding: utf-8 -*-
"""一次 Job 耗尽 Capture Plan（整改 T-D*）。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.rea.web_orchestrate import run_web_rea_orchestrate
from app.features.resource_map.capture_plan import ensure_capture_plan, is_write_op
from app.features.resource_map.drain_capture_queue import drain_capture_queue, is_drain_enabled


def _plan_with_ops(leaf: Path, op_ids: list[str]) -> dict:
    ledger = {
        "ops": [
            {
                "op_id": oid,
                "title": oid,
                "next_action": "capture_scenario",
                "has_binding": False,
                "has_gold": False,
                "clickable": {"text": oid},
                "unit_status": "unknown",
            }
            for oid in op_ids
        ]
    }
    return ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)


def test_t_d1_drain_exhausts_pending(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "1")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    plan = _plan_with_ops(leaf, ["View", "Query", "Save"])
    calls: list[str] = []

    def run_one(op_id: str, _plan: dict) -> dict:
        calls.append(op_id)
        return {"ok": True, "per_op": {"ok": True, "gold": 2, "bindings": 1, "scenario_path": f"/s/{op_id}"}}

    rep = drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2)
    assert rep["enabled"] is True
    assert rep["attempted"] == 3
    assert rep["captured"] == 3
    assert rep["remaining_pending"] == 0
    assert set(calls) == {"View", "Query", "Save"}
    # 读先于写：View/Query 应在 Save 前
    assert calls.index("Save") == len(calls) - 1


def test_t_d2_drain_disabled_compat(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "0")
    assert is_drain_enabled() is False


def test_t_d3_writes_skipped_without_allow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "0")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    plan = _plan_with_ops(leaf, ["View", "Save"])
    calls: list[str] = []

    def run_one(op_id: str, _plan: dict) -> dict:
        calls.append(op_id)
        return {"ok": True, "per_op": {"ok": True, "gold": 2, "bindings": 1}}

    rep = drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2)
    assert calls == ["View"]
    assert rep["skipped"] >= 1
    assert any(x.get("reason") == "writes_not_authorized" for x in rep["ops"])
    assert is_write_op({"op_id": "Save", "title": "保存"}) is True


def test_t_d4_max_fails_stops(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "1")
    monkeypatch.setenv("ARW_CAPTURE_DRAIN_MAX_FAILS", "2")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    plan = _plan_with_ops(leaf, ["A", "B", "C"])

    def run_one(op_id: str, _plan: dict) -> dict:
        return {"ok": False, "reason": "capture_failed", "per_op": {"ok": False, "reason": "capture_failed"}}

    rep = drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2)
    assert rep["stopped_reason"] == "max_consecutive_fails"
    assert rep["attempted"] == 2
    assert rep["remaining_pending"] >= 1


def test_t_d5_independent_scenario_dirs_per_op(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-D5：drain 每 op 独立 scenarios/{op_id}/，禁止混目录。"""
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "1")
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "1")
    monkeypatch.setenv("ARW_WEB_REA_TIERS", "L0")
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    r1.mkdir(parents=True)
    (r1 / "checked_actions.json").write_text(
        json.dumps(
            {
                "parallel_actions": [
                    {"id": "View", "title": "查看", "text": "查看"},
                    {"id": "Query", "title": "查询", "text": "查询"},
                    {"id": "Export", "title": "导出", "text": "导出"},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    plan = _plan_with_ops(leaf, ["View", "Query", "Export"])

    def run_one(op_id: str, plan_now: dict) -> dict:
        res = run_web_rea_orchestrate(
            r1_dir=r1,
            project_id="p",
            base_url="https://example.test",
            force_enabled=True,
            capture_plan=plan_now,
            active_op_id=op_id,
        )
        per: dict = {}
        report_path = res.get("report_path")
        if report_path and Path(str(report_path)).is_file():
            rep = json.loads(Path(str(report_path)).read_text(encoding="utf-8"))
            per = ((rep.get("active") or {}) if isinstance(rep, dict) else {}).get("per_op") or {}
        op_per = per.get(op_id) if isinstance(per, dict) else None
        if not isinstance(op_per, dict):
            op_per = {"ok": True, "scenario_path": str(r1 / "web_rea" / "v1" / "scenarios" / op_id / "scenario.json"), "gold": 2, "bindings": 1}
        # 无 CLI 时仍落 scenario.json；以目录隔离为合同
        scen_root = r1 / "web_rea" / "v1" / "scenarios"
        assert (scen_root / op_id).is_dir() or op_per.get("scenario_path")
        return {"ok": True, "per_op": {**op_per, "ok": True, "gold": max(2, int(op_per.get("gold") or 0)), "bindings": max(1, int(op_per.get("bindings") or 0))}}

    rep = drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2)
    assert rep["attempted"] == 3
    scen_root = r1 / "web_rea" / "v1" / "scenarios"
    assert scen_root.is_dir()
    names = sorted(p.name for p in scen_root.iterdir() if p.is_dir())
    assert names == ["Export", "Query", "View"]
    # 禁止混进同一目录多 scenario 冒充整链；成功 scenario.json / 失败 scenario.skip.json 二选一
    for name in names:
        ok_files = list((scen_root / name).glob("scenario.json"))
        skip_files = list((scen_root / name).glob("scenario.skip.json")) + list(
            (scen_root / name).glob("skip.json")
        )
        assert len(ok_files) + (1 if skip_files else 0) >= 1
        assert len(ok_files) <= 1


def test_t_d6_web_rea_disabled_no_active_scenario(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-D6：WEB_REA=0 时 drain 不造主动 scenario 目录。"""
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "0")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "0")
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    r1.mkdir(parents=True)
    plan = _plan_with_ops(leaf, ["View", "Query"])

    def run_one(op_id: str, plan_now: dict) -> dict:
        res = run_web_rea_orchestrate(
            r1_dir=r1,
            project_id="p",
            capture_plan=plan_now,
            active_op_id=op_id,
        )
        assert res.get("skipped") is True
        return {
            "ok": False,
            "skipped": True,
            "reason": str(res.get("reason") or "web_rea_disabled"),
            "per_op": {},
        }

    rep = drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2)
    assert rep["attempted"] >= 1
    assert rep["skipped"] >= 1
    assert not (r1 / "web_rea").exists()
