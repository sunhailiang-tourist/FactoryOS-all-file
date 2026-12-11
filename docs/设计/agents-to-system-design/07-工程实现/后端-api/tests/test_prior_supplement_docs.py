# -*- coding: utf-8 -*-
"""补充资料旁路：上传/列表/预览/隔离（不进 library_index）。"""
from __future__ import annotations

import uuid

import pytest


@pytest.fixture()
def supplement_env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from app.platform.sqlite_meta import connect, init_schema

    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "补充测", "补充测系统", "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return {"pid": pid}


def test_supplement_docs_upload_list_get_isolated(supplement_env):
    from app.features.projects import prior_rule_docs, prior_supplement_docs
    from app.features.projects.prior_paths import prior_root_for_label, resolve_system_label
    from app.platform.workspace import SUPPLEMENT_DOCS_DIRNAME, SYSTEM_RULES_DIRNAME, capability_project_dir

    pid = supplement_env["pid"]
    up = prior_supplement_docs.upload_supplement_doc(
        pid,
        filename="补充说明.md",
        content="# 补充\n\n仅旁路。\n".encode("utf-8"),
        actor_id="tester",
    )
    assert up.get("ok") is True
    assert up.get("dir") == "补充资料"

    listed = prior_supplement_docs.list_supplement_docs(pid)
    names = [x["name"] for x in listed.get("items") or []]
    assert "补充说明.md" in names

    body = prior_supplement_docs.get_supplement_doc_content(pid, name="补充说明.md")
    assert body.get("previewable") is True
    assert "仅旁路" in (body.get("body") or "")

    label = resolve_system_label(pid)
    proj = capability_project_dir(project_name=label)
    assert (proj / SUPPLEMENT_DOCS_DIRNAME / "补充说明.md").is_file()
    assert not (proj / SYSTEM_RULES_DIRNAME / "补充说明.md").exists()

    # 不进先验 library_index
    root = prior_root_for_label(label, create=False)
    idx = root / "meta" / "library_index.json"
    if idx.is_file():
        text = idx.read_text(encoding="utf-8")
        assert "补充说明.md" not in text

    # 规则文档列表不受影响
    rules = prior_rule_docs.list_rule_docs(pid)
    rule_names = [x["name"] for x in rules.get("items") or []]
    assert "补充说明.md" not in rule_names


def test_supplement_binary_not_previewable(supplement_env):
    from app.features.projects import prior_supplement_docs

    pid = supplement_env["pid"]
    prior_supplement_docs.upload_supplement_doc(
        pid,
        filename="pack.zip",
        content=b"PK\x03\x04binary",
        actor_id="tester",
    )
    body = prior_supplement_docs.get_supplement_doc_content(pid, name="pack.zip")
    assert body.get("previewable") is False
