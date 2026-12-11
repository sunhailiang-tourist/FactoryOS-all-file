"""
FD-BU-UPSTREAM v1.0.2 · AC-UP 离线验收。

覆盖：Q1–Q6 门禁、Brief 脱敏、prior_compare、handoff v1、kick 默认关、
      reverse 无合格不建 Job、gate API。
夹具纪律：零厂商专名硬编码；叶盘用 tmp_path。
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from adapters.browser_use.behavior_guidance import (
    ensure_behavior_guidance,
    project_behavior_guidance,
)
from adapters.browser_use.config import kick_after_reverse_enabled, reverse_requires_l1
from adapters.browser_use.explore_brief import assemble_explore_brief, strip_secrets
from adapters.browser_use.prior_compare import write_prior_compare
from adapters.browser_use.qualify import qualify_leaf_l1, qualify_trace


def _phase(name: str, *, ok: bool = True) -> dict[str, Any]:
    return {"name": name, "ok": ok, "agent_status": "completed" if ok else "failed"}


def _step(intent: str, *, ok: bool = True, phase: str = "crud") -> dict[str, Any]:
    return {
        "step_id": f"s-{intent}",
        "phase": phase,
        "action": intent,
        "intent": intent,
        "ok": ok,
        "note": f"{intent} ok" if ok else f"{intent} fail",
    }


def _qualified_trace(*, job_id: str = "job-fixture-1") -> dict[str, Any]:
    return {
        "schema_version": "bu.explore.v1",
        "job_id": job_id,
        "status": "completed",
        "success": True,
        "leaf_ref": {"node_id": "n1", "function_name": "demo-fn"},
        "browser": {"attached": True, "cdp_url": "http://127.0.0.1:9222"},
        "phases": [_phase("enter"), _phase("enumerate"), _phase("crud")],
        "steps": [
            _step("enter", phase="enter"),
            _step("read"),
            _step("create"),
            _step("update"),
            _step("delete"),
        ],
        "controls_found": [
            {"name": "保存", "role": "button", "locator": {"role": "button", "name": "保存"}},
            {"name": "删除", "role": "button", "locator": {"text": "删除"}},
        ],
    }


def test_reverse_requires_l1_default_on(monkeypatch):
    # 解封后才谈 L1 硬门禁默认开；封存时强制关
    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.delenv("ARW_BU_REVERSE_REQUIRES_L1", raising=False)
    assert reverse_requires_l1() is True
    monkeypatch.setenv("ARW_BU_REVERSE_REQUIRES_L1", "0")
    assert reverse_requires_l1() is False
    monkeypatch.setenv("ARW_BU_SEALED", "1")
    monkeypatch.setenv("ARW_BU_REVERSE_REQUIRES_L1", "1")
    assert reverse_requires_l1() is False


def test_kick_after_reverse_default_off(monkeypatch):
    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.delenv("ARW_BU_KICK_AFTER_REVERSE", raising=False)
    assert kick_after_reverse_enabled() is False
    monkeypatch.setenv("ARW_BU_KICK_AFTER_REVERSE", "1")
    assert kick_after_reverse_enabled() is True
    monkeypatch.setenv("ARW_BU_SEALED", "1")
    assert kick_after_reverse_enabled() is False


def test_q1_missing_trace(tmp_path: Path):
    gate = qualify_leaf_l1(tmp_path, allow_fixture=True)
    assert gate["qualified"] is False
    assert gate["q_bits"]["Q1"] is False
    assert "Q1_missing_explore_trace" in gate["reasons"]
    assert gate["redirect"] == "browser_explore_workbench"


def test_ac_up_07_completed_without_phases_fails_q2():
    trace = _qualified_trace()
    del trace["phases"]
    gate = qualify_trace(trace, trace_exists=True, allow_fixture=True)
    assert gate["qualified"] is False
    assert gate["q_bits"]["Q2"] is False


def test_ac_up_07_missing_delete_intent_fails_q6():
    trace = _qualified_trace()
    trace["steps"] = [s for s in trace["steps"] if s["intent"] != "delete"]
    gate = qualify_trace(trace, trace_exists=True, allow_fixture=True)
    assert gate["qualified"] is False
    assert gate["q_bits"]["Q6"] is False
    assert any("Q6_missing_intent:delete" in r for r in gate["reasons"])


def test_q6_accepts_chinese_agent_intent_labels():
    """真机 Agent 常写「写-create：…」「读-按名称查询」；归一后须过 Q6。"""
    from adapters.browser_use.qualify import humanize_gate_reason

    trace = _qualified_trace()
    trace["steps"] = [
        _step("enter", phase="enter"),
        {**_step("read"), "intent": "读-按名称查询"},
        {**_step("create"), "intent": "写-create：打开新建表单"},
        {**_step("update"), "intent": "写-update：切换字段并持久化"},
        {**_step("delete"), "intent": "写-delete：选中行"},
    ]
    gate = qualify_trace(trace, trace_exists=True, allow_fixture=True)
    assert gate["qualified"] is True
    assert gate["q_bits"]["Q6"] is True
    assert humanize_gate_reason("Q6_missing_intent:delete") == "缺少成功的「删除」操作"


def test_q5_rejects_fixture_in_production(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_GATE_ALLOW_FIXTURE", raising=False)
    leaf = tmp_path / "leaf"
    v1 = leaf / "browser_use" / "v1"
    v1.mkdir(parents=True)
    trace = _qualified_trace()
    trace["fixture"] = True
    (v1 / "explore_trace.json").write_text(
        json.dumps(trace, ensure_ascii=False), encoding="utf-8"
    )
    gate = qualify_leaf_l1(leaf, allow_fixture=False)
    assert gate["qualified"] is False
    assert gate["q_bits"]["Q5"] is False


def test_qualified_with_allow_fixture_and_job_meta(tmp_path: Path, monkeypatch):
    import adapters.browser_use.qualify as qualify_mod

    jobs = tmp_path / "jobs"
    jobs.mkdir()
    monkeypatch.setattr(qualify_mod, "jobs_dir", lambda: jobs)
    job_id = "job-real-1"
    (jobs / f"{job_id}.json").write_text(
        json.dumps({"job_id": job_id, "status": "completed"}, ensure_ascii=False),
        encoding="utf-8",
    )
    leaf = tmp_path / "leaf"
    v1 = leaf / "browser_use" / "v1"
    v1.mkdir(parents=True)
    (v1 / "explore_trace.json").write_text(
        json.dumps(_qualified_trace(job_id=job_id), ensure_ascii=False),
        encoding="utf-8",
    )
    gate = qualify_leaf_l1(leaf, allow_fixture=False)
    assert gate["qualified"] is True
    assert all(gate["q_bits"].values())


def test_strip_secrets_removes_password_and_api_key():
    raw = {
        "target": {"credentials": {"username": "u", "password": "secret"}},
        "llm": {"api_key": "sk-x", "model": "m"},
        "nested": [{"token": "t", "ok": True}],
    }
    clean = strip_secrets(raw)
    assert "password" not in clean["target"]["credentials"]
    assert "api_key" not in clean["llm"]
    assert clean["llm"]["model"] == "m"
    assert "token" not in clean["nested"][0]


def test_brief_whitelist_no_secrets(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ARW_BROWSER_EXPLORE_START_URL", "https://example.test/login")
    monkeypatch.setenv("ARW_WEB_PASSWORD", "should-not-appear")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    brief = assemble_explore_brief(
        leaf_dir=leaf,
        leaf_ref={
            "project_id": "p1",
            "node_id": "n1",
            "project_name": "sys",
            "module_name": "mod",
            "function_name": "fn",
        },
        project_id="p1",
    )
    blob = json.dumps(brief, ensure_ascii=False)
    assert "should-not-appear" not in blob
    assert "password" not in blob.lower() or "credentials_ref" in brief
    assert brief["schema_version"] == "bu.explore_brief.v1"
    assert brief["leaf_ref"]["node_id"] == "n1"
    assert "gaps" in brief


def test_prior_compare_skipped_without_expect(tmp_path: Path):
    leaf = tmp_path / "leaf"
    (leaf / "browser_use" / "v1").mkdir(parents=True)
    path = write_prior_compare(leaf, trace=_qualified_trace(), expect_intents=[], expect_controls=[])
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["status"] == "skipped"
    assert doc["skipped_reason"]
    assert doc["conflicts"] == []


def test_prior_compare_conflict_names_expect(tmp_path: Path):
    leaf = tmp_path / "leaf"
    (leaf / "browser_use" / "v1").mkdir(parents=True)
    path = write_prior_compare(
        leaf,
        trace=_qualified_trace(),
        expect_intents=["read", "archive"],
        expect_controls=["不存在的控件"],
    )
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["status"] in {"partial", "conflict"}
    assert doc["conflicts"]
    for c in doc["conflicts"]:
        assert "expect" in c
        assert "detail" in c


def test_handoff_v1_fields_and_qualified(tmp_path: Path, monkeypatch):
    import adapters.browser_use.qualify as qualify_mod

    jobs = tmp_path / "jobs"
    jobs.mkdir()
    monkeypatch.setattr(qualify_mod, "jobs_dir", lambda: jobs)
    job_id = "job-hand-1"
    (jobs / f"{job_id}.json").write_text(
        json.dumps({"job_id": job_id}, ensure_ascii=False), encoding="utf-8"
    )
    leaf = tmp_path / "leaf"
    v1 = leaf / "browser_use" / "v1"
    v1.mkdir(parents=True)
    (v1 / "explore_trace.json").write_text(
        json.dumps(_qualified_trace(job_id=job_id), ensure_ascii=False),
        encoding="utf-8",
    )
    out = project_behavior_guidance(leaf, require_qualified=True, allow_fixture=False)
    assert out is not None
    handoff = json.loads(out.read_text(encoding="utf-8"))
    assert handoff["schema_version"] == "bu.rea_handoff.v1"
    assert handoff["qualified"] is True
    assert isinstance(handoff["nav_path_hints"], list)
    assert isinstance(handoff["mutation_constraints"], list)
    assert isinstance(handoff["controls_semantic"], list)
    ensured = ensure_behavior_guidance(leaf, allow_fixture=False)
    assert ensured["ok"] is True
    assert ensured["behavior_guidance_ref"]


def test_create_and_run_leaf_reverse_blocks_without_l1(monkeypatch, tmp_path: Path):
    """AC-UP-01：无合格 L1 不 INSERT leaf_reverse。"""
    from app.features.projects import reverse_jobs
    from app.platform.errors import ArwError

    monkeypatch.setenv("ARW_BU_SEALED", "0")
    monkeypatch.setenv("ARW_BU_REVERSE_REQUIRES_L1", "1")
    # 指向空叶盘
    empty = tmp_path / "empty-leaf"
    empty.mkdir()

    def _fake_names(**_kwargs):
        return {
            "root": "项目组",
            "project_name": "sys",
            "module_name": "mod",
            "function_name": "fn",
        }

    monkeypatch.setattr(reverse_jobs, "_capability_path_names", _fake_names)
    monkeypatch.setattr(
        reverse_jobs,
        "capability_function_dir",
        lambda **_k: empty,
    )

    inserted: list[str] = []

    class _FakeConn:
        def execute(self, sql, params=None):
            if "INSERT INTO jobs" in str(sql):
                inserted.append("yes")
            return self

        def commit(self):
            return None

        def close(self):
            return None

        def fetchone(self):
            return None

    monkeypatch.setattr(reverse_jobs, "connect", lambda: _FakeConn())

    with pytest.raises(ArwError) as ei:
        reverse_jobs.create_and_run_leaf_reverse(
            project_id="p-test",
            node={"id": "n1", "name": "fn", "verb": "lookup", "kind": "function"},
            actor_id="actor_it",
            async_mode=False,
        )
    assert ei.value.code == "ARW_BU_L1_NOT_QUALIFIED"
    assert ei.value.data.get("redirect") == "browser_explore_workbench"
    assert inserted == []


def test_gate_api_endpoint(monkeypatch, tmp_path: Path):
    """AC-UP-09：gate API 可读合格与否。"""
    from fastapi.testclient import TestClient

    from app.features.browser_explore import service as be_svc
    from app.main import app

    leaf = tmp_path / "leaf"
    leaf.mkdir()

    monkeypatch.setattr(
        be_svc,
        "resolve_node_leaf",
        lambda project_id, node_id: (
            {"id": node_id, "name": "fn", "kind": "function"},
            leaf,
            {
                "project_name": "sys",
                "module_name": "mod",
                "function_name": "fn",
            },
        ),
    )

    with TestClient(app) as client:
        r = client.get(
            "/api/v1/projects/p1/nodes/n1/browser-explore/gate",
            headers={"X-Actor-Id": "actor_it"},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == "ARW_OK"
    assert body["data"]["qualified"] is False
    assert body["data"]["redirect"] == "browser_explore_workbench"
