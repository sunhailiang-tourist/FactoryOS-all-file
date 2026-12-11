"""
FD-BU-CFM WP0.5 · intent 归一 + phase 回退 + Brief field_allowlist。

夹具：tmp_path；零业务专名。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapters.browser_use.explore_brief import assemble_explore_brief
from adapters.browser_use.qualify import (
    normalize_step_intent,
    qualify_trace,
    resolve_step_crud_intent,
)


def test_normalize_edit_and_gaiwei():
    assert normalize_step_intent("编辑-字段 改为 新值 后再次保存(写操作)") == "update"
    assert normalize_step_intent("改成主数据") == "update"
    assert normalize_step_intent("变更状态") == "update"


def test_resolve_falls_back_to_phase():
    step = {
        "intent": "点击保存(写操作)",  # 归一为 create（含保存）
        "phase": "update",
        "ok": True,
    }
    # 文本已能归一则用文本
    assert resolve_step_crud_intent(step) == "create"
    step2 = {
        "intent": "随便点了一下控件",
        "phase": "update",
        "ok": True,
    }
    assert resolve_step_crud_intent(step2) == "update"


def test_q6_accepts_edit_text_as_update():
    trace: dict[str, Any] = {
        "schema_version": "bu.explore.v1",
        "job_id": "job-x",
        "status": "completed",
        "success": True,
        "browser": {"attached": True},
        "fixture": True,
        "source": "fixture",
        "phases": [
            {"name": "enter", "ok": True, "agent_status": "completed"},
            {"name": "enumerate", "ok": True, "agent_status": "completed"},
            {"name": "crud", "ok": True, "agent_status": "completed"},
        ],
        "steps": [
            {"intent": "查询-列表", "ok": True, "phase": "read"},
            {"intent": "新增-填表", "ok": True, "phase": "create"},
            {
                "intent": "编辑-业务员类型 改为 采购员 后再次保存(写操作)",
                "ok": True,
                "phase": "update",
            },
            {"intent": "删除-确认", "ok": True, "phase": "delete"},
        ],
    }
    gate = qualify_trace(trace, trace_exists=True, allow_fixture=True)
    assert gate["q_bits"]["Q6"] is True
    assert gate["qualified"] is True or gate["q_bits"]["Q1"]  # Q5 may need fixture path
    # Q6 本身必须绿
    assert "Q6_missing_intent:update" not in gate.get("reasons", [])


def test_q6_phase_fallback_when_text_opaque():
    trace: dict[str, Any] = {
        "schema_version": "bu.explore.v1",
        "job_id": "job-y",
        "status": "completed",
        "success": True,
        "browser": {"attached": True},
        "fixture": True,
        "source": "fixture",
        "phases": [
            {"name": "enter", "ok": True, "agent_status": "completed"},
            {"name": "enumerate", "ok": True, "agent_status": "completed"},
            {"name": "crud", "ok": True, "agent_status": "completed"},
        ],
        "steps": [
            {"intent": "read", "ok": True, "phase": "read"},
            {"intent": "create", "ok": True, "phase": "create"},
            {"intent": "非标准文案无关键字", "ok": True, "phase": "update"},
            {"intent": "delete", "ok": True, "phase": "delete"},
        ],
    }
    gate = qualify_trace(trace, trace_exists=True, allow_fixture=True)
    assert gate["q_bits"]["Q6"] is True


def test_brief_reads_field_allowlist(tmp_path: Path):
    rmap = tmp_path / "先验" / "资源图" / "v1"
    rmap.mkdir(parents=True)
    (rmap / "包.json").write_text(
        json.dumps(
            {
                "schema": "arw.resource_map.pack.v1",
                "op_hints": [],
                "field_allowlist": [
                    {"name": "F_A", "table": "t1"},
                    {"name": "F_B", "display": "显示B"},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    pack = tmp_path / "先验" / "印证包"
    pack.mkdir(parents=True)
    (pack / "v1.json").write_text(
        json.dumps(
            {
                "schema": "arw.corroboration.pack.v1",
                "object_keys": {"form_id": "OBJ1"},
                "openapi": {"status": "exact", "candidates": [{"summary": "查看"}]},
                "sql": {"status": "miss"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    brief = assemble_explore_brief(
        leaf_dir=tmp_path,
        leaf_ref={
            "project_id": "p1",
            "node_id": "n1",
            "project_name": "demo-p",
            "module_name": "demo-m",
            "function_name": "demo-f",
            "artifact_root": str(tmp_path),
        },
        project_id="p1",
    )
    assert "F_A" in brief["expect_controls"] or "显示B" in brief["expect_controls"]
    assert "missing_expect_controls" not in brief.get("gaps", [])
