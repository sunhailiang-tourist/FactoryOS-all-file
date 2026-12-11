# -*- coding: utf-8 -*-
"""未入库预览磁盘缓存。"""
from __future__ import annotations

import uuid

import pytest


@pytest.fixture()
def preview_cache_env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    from app.platform.sqlite_meta import connect, init_schema

    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "缓存测", "预览缓存测系统", "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return {"pid": pid}


def test_preview_cache_roundtrip(preview_cache_env):
    from app.features.projects import prior_preview_cache

    pid = preview_cache_env["pid"]
    url = "https://github.com/acme/demo"
    payload = {
        "enabled": True,
        "ok": True,
        "channel": "github",
        "fetch_mode": "github_bundle",
        "preview": {"body_excerpt": "hello cache"},
    }
    prior_preview_cache.save_preview_cache(
        pid, url=url, channel="github", payload=payload
    )
    hit = prior_preview_cache.load_preview_cache(pid, url=url, channel="github")
    assert hit is not None
    assert hit.get("from_cache") is True
    assert hit["preview"]["body_excerpt"] == "hello cache"


def test_preview_cache_portal_alias_hit(preview_cache_env):
    """官网：缓存按 docs_url 存时，用门户原链 + alias 仍能回填。"""
    from app.features.projects import prior_preview_cache

    pid = preview_cache_env["pid"]
    portal = "https://open.example.com/"
    docs = "https://help.example.com/"
    payload = {
        "enabled": True,
        "ok": True,
        "channel": "official",
        "fetch_mode": "browser_md",
        "source_url": docs,
        "resolved_url": docs,
        "preview": {"body_excerpt": "official docs body"},
    }
    # 模拟历史：只按改写后 URL 落盘
    prior_preview_cache.save_preview_cache(
        pid, url=docs, channel="official", payload=payload
    )
    miss = prior_preview_cache.load_preview_cache(
        pid, url=portal, channel="official"
    )
    assert miss is None
    hit = prior_preview_cache.load_preview_cache(
        pid, url=portal, channel="official", alias_urls=[docs]
    )
    assert hit is not None
    assert hit["preview"]["body_excerpt"] == "official docs body"

    # 新写入：请求 URL + alias 双键
    prior_preview_cache.save_preview_cache(
        pid,
        url=portal,
        channel="official",
        payload=payload,
        alias_urls=[docs],
    )
    assert (
        prior_preview_cache.load_preview_cache(
            pid, url=portal, channel="official"
        )
        is not None
    )


def test_github_try_load_cached_bundle(tmp_path):
    import json
    import sys
    from pathlib import Path

    crawler = Path(__file__).resolve().parents[2] / "爬虫"
    sys.path.insert(0, str(crawler))
    from arw_github.fetch_bundle import try_load_cached_bundle

    dest = tmp_path / "acme__demo"
    dest.mkdir()
    (dest / "_repo.zip").write_bytes(b"PK\x03\x04")
    (dest / "_meta.json").write_text(
        json.dumps(
            {
                "ok": True,
                "owner": "acme",
                "repo": "demo",
                "bundle_mode": "full",
                "markdown_summary": "# demo",
                "zipball": {"present": True, "bytes": 4},
            }
        ),
        encoding="utf-8",
    )
    hit = try_load_cached_bundle(
        "https://github.com/acme/demo", cache_root=tmp_path
    )
    assert hit is not None
    assert hit.get("from_cache") is True
    assert hit.get("ok") is True
