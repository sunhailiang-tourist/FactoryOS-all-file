# -*- coding: utf-8 -*-
"""Web-REA plan 驱动 + §13 强 scenario 合同单测（FD T-B* / T-E*）。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.rea.har_inventory import build_har_inventory
from adapters.rea.scenario_contract import (
    build_strong_web_scenario,
    validate_strong_web_scenario,
)
from adapters.rea.web_orchestrate import run_web_rea_orchestrate


def test_t_e1_strong_scenario_requires_body_and_limits() -> None:
    scen, reasons = build_strong_web_scenario(
        base_url="https://example.test",
        op={"op_id": "View", "selector": "button.view"},
        cdp_endpoint="http://127.0.0.1:9222",
        cdp_reachable=False,
        executable_path="/usr/bin/chromium",
    )
    assert scen is not None
    assert scen["capture"]["network"]["response_body"] is True
    assert int(scen["capture"]["limits"]["max_network_body_bytes"]) >= 262144
    assert validate_strong_web_scenario(scen) == [] or all(
        r in {"cdp_unreachable_fallback_launch", "body_limits_legacy"} for r in validate_strong_web_scenario(scen)
    )
    # validate should pass hard fields
    hard = [r for r in validate_strong_web_scenario(scen) if r in {"missing_response_body", "no_selector", "scenario_schema_mismatch"}]
    assert hard == []
    assert "cdp_unreachable_fallback_launch" in reasons or scen["browser"]["mode"] == "launch"
    assert scen["actions"][1]["locator"]["kind"] == "css"


def test_t_e1c_connect_needs_target_id() -> None:
    scen, reasons = build_strong_web_scenario(
        base_url="https://example.test",
        op={"op_id": "View", "selector": "button.view"},
        cdp_endpoint="http://127.0.0.1:9222",
        cdp_reachable=True,
        target_id="T1",
    )
    assert scen is not None
    assert scen["browser"]["mode"] == "connect"
    assert scen["browser"]["target_id"] == "T1"
    scen2, reasons2 = build_strong_web_scenario(
        base_url="https://example.test",
        op={"op_id": "View", "selector": "button.view"},
        cdp_endpoint="http://127.0.0.1:9222",
        cdp_reachable=True,
        target_id=None,
        executable_path="/usr/bin/chromium",
    )
    assert scen2 is not None
    assert scen2["browser"]["mode"] == "launch"
    assert "cdp_no_target_fallback_launch" in reasons2


def test_t_e1_missing_clickable() -> None:
    scen, reasons = build_strong_web_scenario(
        base_url="https://example.test",
        op={"op_id": "X"},
        cdp_endpoint="http://127.0.0.1:9222",
        cdp_reachable=False,
    )
    assert scen is None
    assert "no_selector" in reasons


def test_t_b1_plan_driven_only_one_op_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "1")
    monkeypatch.setenv("ARW_WEB_REA_TIERS", "L0")
    r1 = tmp_path / "R1"
    r1.mkdir()
    (r1 / "checked_actions.json").write_text(
        json.dumps(
            {
                "parallel_actions": [
                    {"id": "View", "title": "查看", "selector": "button.view"},
                    {"id": "Save", "title": "保存", "selector": "button.save"},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    plan = {
        "schema": "arw.resource_map.capture_plan.v1",
        "queue": [
            {"seq": 1, "op_id": "View", "status": "running"},
            {"seq": 2, "op_id": "Save", "status": "pending"},
        ],
        "active_seq": 1,
        "path": str(tmp_path / "plan.json"),
    }
    result = run_web_rea_orchestrate(
        r1_dir=r1,
        project_id="p",
        base_url="https://example.test",
        force_enabled=True,
        capture_plan=plan,
        active_op_id="View",
    )
    assert result.get("skipped") is False
    report = json.loads(Path(result["report_path"]).read_text(encoding="utf-8"))
    assert report.get("active_op_id") == "View"
    scen_root = r1 / "web_rea" / "v1" / "scenarios"
    # 无 rea CLI 时仍会写 scenario.json；只应有 View 目录
    dirs = [p.name for p in scen_root.iterdir()] if scen_root.is_dir() else []
    assert "Save" not in dirs
    assert report.get("active", {}).get("per_op", {}).get("View") is not None or report.get("reasons")


def test_t_b8_disabled_no_plan_side_effect(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "0")
    r1 = tmp_path / "R1"
    r1.mkdir()
    plan = {"queue": [{"op_id": "View", "status": "pending"}], "active_seq": None}
    result = run_web_rea_orchestrate(
        r1_dir=r1,
        project_id="p",
        capture_plan=plan,
        active_op_id="View",
    )
    assert result["skipped"] is True
    assert not (r1 / "web_rea").exists()


def test_t_e2_har_inventory(tmp_path: Path) -> None:
    har = tmp_path / "x.har"
    har.write_text(
        json.dumps(
            {
                "log": {
                    "entries": [
                        {
                            "request": {
                                "method": "GET",
                                "url": "https://api.example/orders/123",
                            },
                            "response": {"status": 200, "content": {"mimeType": "application/json"}},
                        },
                        {
                            "request": {
                                "method": "GET",
                                "url": "https://api.example/orders/456",
                            },
                            "response": {"status": 200, "content": {"mimeType": "application/json"}},
                        },
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    inv = build_har_inventory([har], op_id="View")
    assert inv["schema"] == "arw.web_rea.har_inventory.v1"
    assert any("limitations" in inv for _ in [1])
    assert inv["limitations"]
    ops = inv["operations"]
    assert len(ops) == 1
    assert ops[0]["path_template"] == "/orders/{id}"
    assert ops[0]["count"] == 2


def test_t_e3b_agentenv_skips_without_body(tmp_path: Path) -> None:
    from adapters.rea.agentenv_bridge import try_build_agentenv

    out = try_build_agentenv(
        rea_bin="/bin/false",
        capture_evidence_or_har=tmp_path / "missing.har",
        out_dir=tmp_path / "env",
        has_response_body=False,
    )
    assert out["skipped"] is True
    assert out["reason"] == "missing_response_body"
