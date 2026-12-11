# -*- coding: utf-8 -*-
"""Agent 搜索 · 生产硬表删除验收（B7/G5）· 非官方空仓过滤。"""
from __future__ import annotations


def test_drop_nonofficial_trivial_github_repo():
    from app.features.projects.prior_agent_search import (
        _is_trivial_vcs_repo,
        classify_candidate,
    )

    assert _is_trivial_vcs_repo(
        {"repo_size_kb": 12, "repo_language": None, "repo_meta_seen": True}
    )
    assert _is_trivial_vcs_repo({"repo_size_kb": 80, "repo_language": "Markdown"})
    assert not _is_trivial_vcs_repo({"repo_size_kb": 80, "repo_language": "JavaScript"})

    dropped = classify_candidate(
        {
            "title": "someone/notes-only",
            "url": "https://github.com/someone/notes-only",
            "domain": "github.com",
            "channel": "github",
            "kind": "sdk",
            "summary": "just a readme",
            "repo_size_kb": 20,
            "repo_language": "",
            "repo_meta_seen": True,
        },
        org_allowlist={"kingdee"},
    )
    assert dropped is None

    kept_official = classify_candidate(
        {
            "title": "kingdee/tiny-doc",
            "url": "https://github.com/kingdee/tiny-doc",
            "domain": "github.com",
            "channel": "github",
            "kind": "sdk",
            "summary": "official tiny",
            "repo_size_kb": 5,
            "repo_language": None,
            "repo_meta_seen": True,
        },
        org_allowlist={"kingdee"},
    )
    assert kept_official is not None
    assert kept_official["tier"] in {"core", "secondary"}

    kept_code = classify_candidate(
        {
            "title": "someone/k3cloud-demo",
            "url": "https://github.com/someone/k3cloud-demo",
            "domain": "github.com",
            "channel": "github",
            "kind": "sdk",
            "summary": "demo with js",
            "repo_size_kb": 90,
            "repo_language": "JavaScript",
            "repo_meta_seen": True,
        },
        org_allowlist={"kingdee"},
    )
    assert kept_code is not None
    assert kept_code["tier"] == "aux"


def test_doc_hub_only_from_sources_docs_url():
    from app.features.projects.prior_agent_search import _doc_hub_candidates

    # 关键词含厂商名也不得注入硬编码枢纽
    empty = _doc_hub_candidates("金蝶云星空", [])
    assert empty == []

    sources = [
        {
            "id": "s1",
            "channel": "official",
            "host": "docs.example.com",
            "docs_url": "https://docs.example.com/api",
        }
    ]
    out = _doc_hub_candidates("任意关键词", sources)
    assert len(out) == 1
    assert out[0]["url"] == "https://docs.example.com/api"
    assert "openapi.open.kingdee.com" not in str(out)


def test_official_probe_no_keyword_hardcode():
    from app.features.projects.prior_agent_search import _official_probe

    # 无 sources 时关键词不得冒出固定产品站
    assert _official_probe("金蝶云星空", []) == []
    assert _official_probe("用友", []) == []

    sources = [
        {
            "id": "o1",
            "channel": "official",
            "host": "open.example.com",
            "base_url": "https://open.example.com/",
        }
    ]
    out = _official_probe("金蝶", sources)
    assert len(out) == 1
    assert out[0]["domain"] == "open.example.com"
    urls = {str(c.get("url") or "") for c in out}
    assert "https://open.kingdee.com/" not in urls
