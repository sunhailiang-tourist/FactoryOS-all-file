# -*- coding: utf-8 -*-
"""
先验 E2/E6/E3 单测（批准闸 · 真搜夹具 · 结构化）。

门禁：不破坏 reverse 主链；关搜旗零 inbox 写入；noise/无 tier 丢弃。
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.features.projects.prior_paths import (
    CANDIDATES_REL,
    TABLES_DIRNAME,
    index_path,
    prior_root_for_label,
)
from app.main import app
from app.platform.sqlite_meta import connect, init_schema

ACTOR = {"X-Actor-Id": "actor_biz"}
LABEL = "先验E2E6测"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    for k in (
        "ARW_PRIOR_ENABLED",
        "ARW_PRIOR_LIBRARY",
        "ARW_PRIOR_AGENT_SEARCH",
        "ARW_PRIOR_SEARCH_FIXTURE",
        "ARW_PRIOR_R1_CONSUME",
        "ARW_PRIOR_CT_INJECT",
    ):
        monkeypatch.delenv(k, raising=False)
    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "E2E6", LABEL, "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return {"pid": pid}


def _on_library(monkeypatch):
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")


def _on_search(monkeypatch):
    _on_library(monkeypatch)
    monkeypatch.setenv("ARW_PRIOR_AGENT_SEARCH", "1")
    monkeypatch.setenv("ARW_PRIOR_SEARCH_FIXTURE", "1")


def test_search_flag_off_no_inbox(env, monkeypatch):
    _on_library(monkeypatch)
    pid = env["pid"]
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{pid}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶云星空"},
        )
        assert r.status_code == 200
        assert r.json()["data"]["enabled"] is False
    root = prior_root_for_label(LABEL, create=False)
    # 关搜不得因 search 写入候选（可能因 library ensure 有空文件）
    if (root / CANDIDATES_REL).is_file():
        data = json.loads((root / CANDIDATES_REL).read_text(encoding="utf-8"))
        assert data == [] or data == []


def test_fixture_search_tiers_and_drop_noise(env, monkeypatch):
    _on_search(monkeypatch)
    pid = env["pid"]
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{pid}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶云星空"},
        )
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["ok"] is True
        assert data["accepted"] >= 3
        assert data["dropped"] >= 1  # noise
        tiers = {c["tier"] for c in data["candidates"]}
        assert "core" in tiers and "secondary" in tiers
        assert all(c.get("kind") != "noise" for c in data["candidates"])
        inbox = client.get(f"/api/v1/projects/{pid}/prior/inbox")
        assert inbox.json()["data"]["enabled"] is True


def test_approve_writes_library(env, monkeypatch):
    _on_search(monkeypatch)
    pid = env["pid"]
    with TestClient(app) as client:
        s = client.post(
            f"/api/v1/projects/{pid}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶"},
        )
        cid = s.json()["data"]["candidates"][0]["id"]
        a = client.post(
            f"/api/v1/projects/{pid}/prior/inbox/{cid}/approve",
            headers=ACTOR,
        )
        assert a.status_code == 200
        body = a.json()["data"]
        assert body["ok"] is True
        assert body.get("doc")
        lib = client.get(f"/api/v1/projects/{pid}/prior/library")
        assert any(d.get("id") == body["doc"]["id"] for d in lib.json()["data"]["docs"])


def test_reject_no_library_doc(env, monkeypatch):
    _on_search(monkeypatch)
    pid = env["pid"]
    with TestClient(app) as client:
        s = client.post(
            f"/api/v1/projects/{pid}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶"},
        )
        cid = s.json()["data"]["candidates"][-1]["id"]
        r = client.post(
            f"/api/v1/projects/{pid}/prior/inbox/{cid}/reject",
            headers=ACTOR,
            json={"reason": "不相关"},
        )
        assert r.status_code == 200
        assert r.json()["data"]["candidate"]["status"] == "rejected"
        root = prior_root_for_label(LABEL, create=False)
        index = json.loads(index_path(root).read_text(encoding="utf-8"))
        assert index.get("docs") == []


def test_structure_dry_run_and_apply(env, monkeypatch):
    _on_library(monkeypatch)
    pid = env["pid"]
    content = "# API\nExecuteBillQuery openapi auth required\n必须鉴权\n".encode("utf-8")
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("api.md", content, "text/markdown")},
            data={"folder": "开放API", "tier": "core"},
        )
        assert up.status_code == 200
        dry = client.post(
            f"/api/v1/projects/{pid}/prior/structure/dry-run",
            headers=ACTOR,
        )
        assert dry.status_code == 200
        diff = dry.json()["data"]["diff"]
        assert sum(len(v) for v in diff.values()) >= 1
        ap = client.post(
            f"/api/v1/projects/{pid}/prior/structure/apply",
            headers=ACTOR,
        )
        assert ap.status_code == 200
    root = prior_root_for_label(LABEL, create=False)
    api_rows = json.loads(
        (root / TABLES_DIRNAME / "api_catalog.json").read_text(encoding="utf-8")
    )
    assert isinstance(api_rows, list) and len(api_rows) >= 1


def test_r1_consume_default_off_soft(monkeypatch, tmp_path):
    """E4：旗 off → skipped，不抛。"""
    monkeypatch.delenv("ARW_PRIOR_ENABLED", raising=False)
    monkeypatch.delenv("ARW_PRIOR_R1_CONSUME", raising=False)
    from app.features.projects.prior_consume import soft_read_hypotheses_for_r1

    arts: dict = {}
    out = soft_read_hypotheses_for_r1(
        project_id="nope",
        leaf_dir=tmp_path,
        artifacts=arts,
    )
    assert out.get("skipped") is True


def test_r1_consume_bad_json_soft_fail(monkeypatch, tmp_path):
    """E4：坏 JSON 须 soft_fail，禁止 raise。"""
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_R1_CONSUME", "1")
    from app.features.projects.prior_consume import soft_read_hypotheses_for_r1

    from app.platform.workspace import LEAF_HYPOTHESES_FILENAME, leaf_prior_dir

    prior = leaf_prior_dir(tmp_path)
    prior.mkdir(parents=True)
    (prior / LEAF_HYPOTHESES_FILENAME).write_text("{not-json", encoding="utf-8")
    arts: dict = {}
    out = soft_read_hypotheses_for_r1(
        project_id="any",
        leaf_dir=tmp_path,
        artifacts=arts,
    )
    assert out.get("soft_fail") is True
    assert arts.get("prior_error")
