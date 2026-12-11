# -*- coding: utf-8 -*-
"""
CI-G 夹具：清单驱动全量取证（T1–T5 精简）。
禁止硬编码真实项目叶路径。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.features.projects.closure import resolve_closure_mode
from app.features.resource_map.capture_plan import ensure_capture_plan
from app.features.resource_map.checklist import (
    build_checklist,
    is_full_fire_enabled,
    normalize_capture_mode,
    required_op_ids,
)
from app.features.resource_map.corroborate import corroborate_live_vs_prior
from app.features.resource_map.drain_capture_queue import allow_writes, drain_capture_queue
from app.features.resource_map.gap_ledger import build_gap_ledger


def test_t1_text_only_observe_not_constructible(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    r1.mkdir(parents=True)
    (r1 / "business_flow.json").write_text(
        json.dumps({"side_ops": [{"id": "SideA", "name": "侧栏A"}], "nodes": [], "edges": []}, ensure_ascii=False),
        encoding="utf-8",
    )
    ledger = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={"form_id": "F1"})
    side = next(o for o in ledger["ops"] if o.get("op_id") == "SideA")
    assert side.get("text_only") is True
    assert side.get("next_action") == "observe"
    ratio = (ledger.get("summary") or {}).get("clickable_constructible_ratio")
    assert ratio is not None and float(ratio) == 0.0


def test_t2_required_before_optional_in_drain(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "1")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    ledger = {
        "ops": [
            {
                "op_id": "OptFlood",
                "title": "目录洪水",
                "lane": "optional",
                "required": False,
                "next_action": "capture_scenario",
                "has_binding": False,
                "clickable": {"selector": "#x"},
            },
            {
                "op_id": "ReqA",
                "title": "必达",
                "lane": "required",
                "required": True,
                "next_action": "capture_scenario",
                "has_binding": False,
                "clickable": {"selector": "#y"},
            },
        ]
    }
    plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)
    calls: list[str] = []

    def run_one(op_id: str, _p: dict) -> dict:
        calls.append(op_id)
        return {"ok": True, "per_op": {"ok": True, "gold": 2, "bindings": 1}}

    drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2, capture_mode="full_capture")
    assert calls[0] == "ReqA"
    assert "OptFlood" in calls


def test_t3_full_closure_default_from_capture_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ARW_CLOSURE_DEFAULT", raising=False)
    assert normalize_capture_mode("full_capture") == "full_capture"
    assert resolve_closure_mode(capture_mode="full_capture") == "full"
    assert resolve_closure_mode(capture_mode="read_only") == "slice"


def test_t4_full_capture_allows_writes() -> None:
    assert allow_writes(capture_mode="full_capture") is True
    assert allow_writes(capture_mode="read_only") is False
    assert is_full_fire_enabled(capture_mode="read_only") is False
    assert is_full_fire_enabled(capture_mode="full_capture") is True


def test_t5_corroborate_no_har_no_binding(tmp_path: Path) -> None:
    out = corroborate_live_vs_prior(
        op_id="X",
        pack={"openapi": {"candidates": [{"path": "/nope", "method": "post"}]}},
        evidence_ref=None,
        har_path=None,
        scenario_dir=tmp_path / "missing",
    )
    assert out.get("ok") is False
    assert "corroboration_no_body" in (out.get("limitations") or [])


def test_checklist_required_from_flow(tmp_path: Path) -> None:
    r1 = tmp_path / "R1"
    r1.mkdir()
    (r1 / "business_flow.json").write_text(
        json.dumps(
            {
                "side_ops": [{"id": "Delete", "name": "删"}],
                "nodes": [{"id": "op:Save", "title": "保存"}],
                "edges": [{"from": "a", "to": "b"}],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    req = required_op_ids(r1, form_id="FID")
    assert "lookup" in req
    assert "Delete" in req
    assert "Save" in req
    assert "main_chain" in req
    cl = build_checklist(r1, form_id="FID", optional_op_ids=["View", "Delete"])
    assert cl["required_total"] >= 3
    assert "View" in cl["optional_ids"]
    assert "Delete" not in cl["optional_ids"]


def test_g1_drain_report_has_ops_for_blocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """G1：drain 返回 ops[]，供 reverse_jobs 拼 blocked_ops / corroboration_summary。"""
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "1")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    ledger = {
        "ops": [
            {
                "op_id": "ReqFail",
                "title": "必达失败",
                "lane": "required",
                "required": True,
                "next_action": "capture_scenario",
                "has_binding": False,
                "clickable": {"selector": "#a"},
            }
        ]
    }
    plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)

    def run_one(op_id: str, _p: dict) -> dict:
        return {"ok": False, "reason": "capture_failed", "per_op": {"ok": False, "reason": "capture_failed"}}

    rep = drain_capture_queue(
        leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2, capture_mode="full_capture", required_total=1
    )
    assert "ops" in rep and isinstance(rep["ops"], list)
    assert any(r.get("op_id") == "ReqFail" and r.get("status") == "failed" for r in rep["ops"])
    assert int(rep.get("failed") or 0) >= 1
    assert rep.get("capture_mode") == "full_capture"


def test_locate_before_click_upgrades_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """CI-D1：纯 text 经 locate 升为 selector 后可构造。"""
    from adapters.rea.locate_before_click import enrich_op_clickable_via_locate

    monkeypatch.setattr(
        "adapters.rea.locate_before_click.locate_text_on_page",
        lambda **_k: {"ok": True, "selector": "button.toolbar-save", "text": "保存", "role": "button", "name": "保存"},
    )
    op, rep = enrich_op_clickable_via_locate(
        {"op_id": "Save", "title": "保存", "clickable": {"text": "保存"}},
        cdp_endpoint="http://127.0.0.1:9222",
    )
    assert rep.get("ok") is True
    assert (op.get("clickable") or {}).get("selector") == "button.toolbar-save"


def test_infra_parses_rea_normalized_targets(monkeypatch: pytest.MonkeyPatch) -> None:
    """CI-C：REA list-browser-targets 的 normalized_result.targets 必须被 InfraGate 吃到。"""
    from adapters.rea import web_orchestrate as wo

    monkeypatch.setattr(wo, "load_rea_local", lambda: {"cdp_endpoint": "http://127.0.0.1:9222", "rea_bin": "/bin/rea"})
    monkeypatch.setattr(wo, "resolve_rea_bin", lambda _c=None: "/bin/rea")
    monkeypatch.setattr(wo, "cdp_reachable", lambda _e: True)
    monkeypatch.setattr(
        wo,
        "_run_rea",
        lambda *_a, **_k: {
            "ok": True,
            "parsed": {
                "normalized_result": {
                    "targets": [
                        {
                            "target_id": "TID1",
                            "type": "page",
                            "url": "http://example.test/app",
                            "title": "App",
                        }
                    ]
                }
            },
        },
    )
    out = wo.check_capture_infra(base_url="http://example.test/app")
    assert out.get("ok") is True
    assert out.get("target_id") == "TID1"
    assert out.get("cdp") == "http://127.0.0.1:9222"


def test_t1b_deferred_not_trip_max_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_CAPTURE_DRAIN", "1")
    monkeypatch.setenv("ARW_CAPTURE_DRAIN_MAX_FAILS", "2")
    monkeypatch.setenv("ARW_WEB_REA_ALLOW_WRITES", "1")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    ledger = {
        "ops": [
            {
                "op_id": f"R{i}",
                "title": f"R{i}",
                "lane": "required",
                "required": True,
                "next_action": "capture_scenario",
                "has_binding": False,
                "clickable": {"text": "x"},
            }
            for i in range(3)
        ]
    }
    plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)
    calls: list[str] = []

    def run_one(op_id: str, _p: dict) -> dict:
        calls.append(op_id)
        return {"ok": False, "reason": "locator_kind_unsupported", "per_op": {"ok": False, "reason": "locator_kind_unsupported"}}

    rep = drain_capture_queue(
        leaf_dir=leaf, plan=plan, run_one_op=run_one, gold_min=2, capture_mode="full_capture", required_total=3
    )
    assert rep.get("stopped_reason") != "max_consecutive_fails"
    assert rep.get("deferred", 0) >= 2
    assert len(calls) >= 2
