# -*- coding: utf-8 -*-
"""场景 CLI 出站合同闸单测（平台通用 · 无项目耦合）。"""
from __future__ import annotations

from pathlib import Path

from adapters.rea.scenario_cli_wire import (
    CLI_TOP_LEVEL_ALLOW,
    is_contract_failure_reason,
    sanitize_scenario_for_cli,
)
from adapters.rea.scenario_contract import build_strong_web_scenario
from app.features.resource_map.capture_plan import ensure_capture_plan
from app.features.resource_map.pack import atomic_write_json, out_dir_for_leaf


def _base_ok_scenario() -> dict:
    return {
        "browser": {
            "mode": "launch",
            "executable_path": "/usr/bin/chromium",
            "headless": True,
        },
        "start_url": {"url": "https://example.test/app", "query": []},
        "actions": [
            {
                "step_id": "g",
                "action": "goto",
                "destination": {"url": "https://example.test/app", "query": []},
                "wait_until": "load",
            },
            {
                "step_id": "c",
                "action": "click",
                "locator": {"kind": "css", "selector": "button.save"},
                "timeout_ms": 5000,
            },
        ],
        "capture": {
            "events": ["network"],
            "network": {"request_body": True, "response_body": True, "header_values": False},
            "limits": {"max_network_body_bytes": 262144},
        },
        # 禁字段：必须被剥离
        "name": "should-strip",
        "baseURL": "https://example.test/app",
        "steps": [{"action": "click", "text": "x"}],
        "secrets_env": {"usernameEnv": "U"},
        "prior_hints": {"openapi_candidates_summary": []},
    }


def test_t_wire_1_strips_forbidden_top_level() -> None:
    wire, issues = sanitize_scenario_for_cli(_base_ok_scenario())
    assert issues == []
    assert wire is not None
    assert set(wire.keys()) <= CLI_TOP_LEVEL_ALLOW
    assert "name" not in wire and "prior_hints" not in wire and "steps" not in wire


def test_t_wire_2_rejects_text_locator() -> None:
    scen = _base_ok_scenario()
    scen["actions"][1]["locator"] = {"kind": "text", "text": "Save"}
    wire, issues = sanitize_scenario_for_cli(scen)
    assert wire is None
    assert any("locator_kind_unsupported" in x for x in issues)


def test_t_wire_3_launch_requires_executable_path() -> None:
    scen = _base_ok_scenario()
    scen["browser"] = {"mode": "launch"}
    wire, issues = sanitize_scenario_for_cli(scen)
    assert wire is None
    assert "missing_executable_path" in issues


def test_t_wire_4_build_does_not_embed_prior_hints_or_text() -> None:
    scen, reasons = build_strong_web_scenario(
        base_url="https://example.test/form",
        op={"op_id": "Save", "title": "Save", "text": "Save"},
        cdp_endpoint="http://127.0.0.1:9222",
        cdp_reachable=False,
        executable_path="/usr/bin/chromium",
    )
    assert scen is None
    assert "locator_kind_unsupported" in reasons

    scen2, reasons2 = build_strong_web_scenario(
        base_url="https://example.test/form",
        op={"op_id": "Save", "selector": "button.save"},
        cdp_endpoint="http://127.0.0.1:9222",
        cdp_reachable=False,
        executable_path="/usr/bin/chromium",
    )
    assert scen2 is not None
    assert "prior_hints" not in scen2
    assert "name" not in scen2 and "baseURL" not in scen2 and "steps" not in scen2
    wire, issues = sanitize_scenario_for_cli(scen2)
    assert wire is not None and issues == []


def test_t_plan_1_requeues_contract_failed(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    out = out_dir_for_leaf(leaf)
    out.mkdir(parents=True)
    atomic_write_json(
        out / "捕获计划.json",
        {
            "schema": "arw.resource_map.capture_plan.v1",
            "queue": [
                {
                    "seq": 1,
                    "op_id": "OpA",
                    "title": "OpA",
                    "status": "failed",
                    "reason": "invalid_request",
                    "binding_ok": False,
                    "gold_ok": False,
                },
                {
                    "seq": 2,
                    "op_id": "OpB",
                    "title": "OpB",
                    "status": "failed",
                    "reason": "capture_failed",
                    "binding_ok": False,
                    "gold_ok": False,
                },
            ],
        },
    )
    ledger = {
        "ops": [
            {"op_id": "OpA", "title": "OpA", "next_action": "capture_scenario", "has_binding": False},
            {"op_id": "OpB", "title": "OpB", "next_action": "capture_scenario", "has_binding": False},
        ]
    }
    plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=False)
    by = {q["op_id"]: q for q in plan["queue"]}
    assert by["OpA"]["status"] == "pending"
    assert by["OpA"]["reason"] == "requeued_contract_failure"
    assert by["OpB"]["status"] == "failed"
    assert by["OpB"]["reason"] == "capture_failed"


def test_contract_failure_reason_helper() -> None:
    assert is_contract_failure_reason("invalid_request")
    assert is_contract_failure_reason("exit:1 invalid_input")
    assert not is_contract_failure_reason("capture_failed")
    assert not is_contract_failure_reason("")
