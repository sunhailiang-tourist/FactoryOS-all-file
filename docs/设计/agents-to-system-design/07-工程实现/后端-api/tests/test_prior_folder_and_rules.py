# -*- coding: utf-8 -*-
"""folder_for_channel 映射 · 规则文档目录读写。"""
from __future__ import annotations

import uuid

import pytest


def test_folder_for_channel_openapi_and_github():
    from app.features.projects.prior_fetch_plan import folder_for_channel

    assert folder_for_channel("openapi") == "OpenAPI"
    assert folder_for_channel("github") == "GitHub"
    assert folder_for_channel("official") == "官网"
    # tier 不改夹：GitHub/OpenAPI 与 Tab 1:1；仅 channel=aux 进辅助资料
    assert folder_for_channel("github", tier="aux") == "GitHub"
    assert folder_for_channel("openapi", tier="aux") == "OpenAPI"
    assert folder_for_channel("aux", tier="aux") == "辅助资料"


@pytest.fixture()
def rule_env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from app.platform.sqlite_meta import connect, init_schema

    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "规则测", "规则测系统", "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return {"pid": pid}


def test_rule_docs_upload_list_get(rule_env):
    from app.features.projects import prior_rule_docs

    pid = rule_env["pid"]
    up = prior_rule_docs.upload_rule_doc(
        pid,
        filename="验收规则.md",
        content="# 规则\n\n必须先预览。\n".encode("utf-8"),
        actor_id="tester",
    )
    assert up.get("ok") is True
    listed = prior_rule_docs.list_rule_docs(pid)
    names = [x["name"] for x in listed.get("items") or []]
    assert "验收规则.md" in names
    body = prior_rule_docs.get_rule_doc_content(pid, name="验收规则.md")
    assert body.get("previewable") is True
    assert "必须先预览" in (body.get("body") or "")
