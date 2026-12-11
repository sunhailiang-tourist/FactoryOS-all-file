# -*- coding: utf-8 -*-
"""人手加爬取地址 · Tab 硬拦 · manual 保留。"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.platform.sqlite_meta import connect, init_schema

ACTOR = {"X-Actor-Id": "actor_biz"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")
    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "手加测", "手加测系统", "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return pid


def test_manual_add_hard_block_mismatch(env):
    pid = env
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{pid}/prior/inbox/manual",
            headers=ACTOR,
            json={"url": "https://github.com/acme/x", "channel": "official"},
        )
        # 硬拦：校验失败（HTTP 400 或业务 code 非 OK）
        assert r.status_code == 400 or r.json().get("code") != "ARW_OK"


def test_manual_add_ok_and_kept_on_search(env):
    pid = env
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{pid}/prior/inbox/manual",
            headers=ACTOR,
            json={"url": "https://github.com/acme/demo", "channel": "github"},
        )
        assert r.status_code == 200
        assert r.json()["code"] == "ARW_OK"
        cand = r.json()["data"]["candidate"]
        assert cand["source"] == "manual"
        assert cand["channel"] == "github"

        from app.features.projects import prior_inbox

        prior_inbox.replace_inbox(
            pid,
            candidates=[
                {
                    "id": "s1",
                    "title": "kingdee/sdk",
                    "url": "https://github.com/kingdee/sdk",
                    "domain": "github.com",
                    "kind": "sdk",
                    "tier": "secondary",
                    "channel": "github",
                    "summary": "search hit",
                }
            ],
            search_keyword="金蝶",
            actor_id="actor_biz",
        )
        listed = prior_inbox.list_inbox(pid)["candidates"]
        urls = {str(c.get("url")) for c in listed}
        assert "https://github.com/acme/demo" in urls
        manuals = [c for c in listed if c.get("source") == "manual"]
        assert len(manuals) >= 1
