# -*- coding: utf-8 -*-
"""Gap Ledger / Capture Plan / gold_from_capture 单测（FD T-A*）。"""
from __future__ import annotations

import json
from pathlib import Path

from app.features.resource_map.capture_plan import (
    ensure_capture_plan,
    mark_op_status,
    select_active_op,
)
from app.features.resource_map.gap_ledger import build_gap_ledger
from app.features.resource_map.gold_from_capture import extract_gold_samples_from_capture


def test_t_a1_s0_catalog_miss_no_fabricated_ops(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    ledger = build_gap_ledger(
        leaf_dir=leaf,
        r1_dir=None,
        pack={"coverage": {"state": "S0", "miss": ["openapi"]}, "op_hints": []},
        object_keys={"form_id": "BD_OPERATOR"},
        coverage={"state": "S0", "miss": ["openapi"]},
    )
    assert ledger["summary"]["catalog_miss"] is True
    assert ledger["ops"] == []
    from app.platform.workspace import LEAF_GAP_LEDGER_FILENAME, leaf_resource_map_v1_dir

    assert (leaf_resource_map_v1_dir(leaf) / LEAF_GAP_LEDGER_FILENAME).is_file()


def test_t_a2_queue_one_running_read_before_write(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    ledger = {
        "ops": [
            {
                "op_id": "Save",
                "title": "保存",
                "next_action": "capture_scenario",
                "has_binding": False,
                "has_gold": False,
                "clickable": {"text": "保存", "selector": None, "role": None},
                "unit_status": "unknown",
            },
            {
                "op_id": "View",
                "title": "查看",
                "next_action": "capture_scenario",
                "has_binding": False,
                "has_gold": False,
                "clickable": {"text": "查看", "selector": None, "role": None},
                "unit_status": "unknown",
            },
        ]
    }
    plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)
    pending = [q for q in plan["queue"] if q["status"] == "pending"]
    assert pending[0]["op_id"] == "View"
    a = select_active_op(plan)
    assert a and a["op_id"] == "View"
    plan = mark_op_status(plan, op_id="View", status="running", leaf_dir=leaf)
    plan = mark_op_status(plan, op_id="Save", status="running", leaf_dir=leaf)
    running = [q for q in plan["queue"] if q["status"] == "running"]
    assert len(running) == 1
    assert running[0]["op_id"] == "Save"


def test_t_a3_resume_keeps_captured(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    ledger = {
        "ops": [
            {
                "op_id": "View",
                "title": "查看",
                "next_action": "capture_scenario",
                "has_binding": False,
                "has_gold": False,
                "clickable": {"text": "查看"},
                "unit_status": "unknown",
            }
        ]
    }
    plan1 = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)
    plan1 = mark_op_status(
        plan1,
        op_id="View",
        status="captured",
        har_path="/tmp/x.har",
        leaf_dir=leaf,
    )
    ledger["ops"].append(
        {
            "op_id": "Save",
            "title": "保存",
            "next_action": "capture_scenario",
            "has_binding": False,
            "has_gold": False,
            "clickable": {"text": "保存"},
            "unit_status": "unknown",
        }
    )
    plan2 = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=False)
    by = {q["op_id"]: q for q in plan2["queue"]}
    assert by["View"]["status"] == "captured"
    assert by["View"]["har_path"] == "/tmp/x.har"
    assert by["Save"]["status"] == "pending"


def test_t_a9_gold_from_har_no_fabricate(tmp_path: Path) -> None:
    har = tmp_path / "a.har"
    rows = [{"FName": "a"}, {"FName": "b"}]
    har.write_text(
        json.dumps(
            {
                "log": {
                    "entries": [
                        {
                            "request": {"method": "POST", "url": "https://x/api"},
                            "response": {
                                "status": 200,
                                "content": {"text": json.dumps(rows)},
                            },
                        }
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    samples = extract_gold_samples_from_capture(har_path=har, scenario_result=None, min_samples=2)
    assert len(samples) >= 2
    empty = tmp_path / "empty.har"
    empty.write_text(
        json.dumps({"log": {"entries": [{"request": {}, "response": {"content": {"text": ""}}}]}}),
        encoding="utf-8",
    )
    assert extract_gold_samples_from_capture(har_path=empty, scenario_result=None, min_samples=2) == []
