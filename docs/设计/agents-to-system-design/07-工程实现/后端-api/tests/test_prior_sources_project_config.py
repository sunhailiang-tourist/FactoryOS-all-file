# -*- coding: utf-8 -*-
"""平台 sources 机制：官方 org / 门户 path 仅来自项目配置。"""
from __future__ import annotations

from pathlib import Path


def test_sources_official_orgs_empty_without_project_config():
    from app.features.projects.prior_paths import sources_official_orgs

    assert sources_official_orgs({}) == set()
    assert sources_official_orgs({"entries": []}) == set()


def test_sources_official_orgs_from_project_doc():
    from app.features.projects.prior_paths import sources_official_orgs

    doc = {
        "official_orgs": ["Acme", "vendor-x"],
        "entries": [{"channel": "github", "org": "extra-org"}],
    }
    assert sources_official_orgs(doc) == {"acme", "vendor-x", "extra-org"}


def test_portal_root_paths_platform_generic_only_by_default():
    from app.features.projects.prior_paths import sources_portal_root_paths
    from app.features.projects.prior_library import _is_portal_root_url

    assert sources_portal_root_paths({}) == {""}
    assert _is_portal_root_url("https://docs.example.com/") is True
    assert _is_portal_root_url("https://host.example/k3cloud/open") is False


def test_portal_root_paths_project_extends(tmp_path: Path):
    from app.features.projects.prior_paths import (
        load_sources_doc,
        sources_portal_root_paths,
    )
    from app.features.projects.prior_library import _is_portal_root_url, _prefer_docs_url

    meta = tmp_path / "meta"
    meta.mkdir()
    (meta / "sources.json").write_text(
        '{"portal_root_paths":["/product/open"],'
        '"entries":[{"host":"open.example.com","docs_url":"https://help.example.com/"}]}',
        encoding="utf-8",
    )
    # prior_root = tmp_path (meta/sources.json)
    doc = load_sources_doc(tmp_path)
    assert "/product/open" in sources_portal_root_paths(doc)
    assert _is_portal_root_url("https://open.example.com/product/open", tmp_path) is True
    assert (
        _prefer_docs_url(tmp_path, "https://open.example.com/product/open")
        == "https://help.example.com/"
    )


def test_platform_code_has_no_builtin_official_org_seed():
    """回归：平台不得再内置厂商 org 种子表。"""
    import app.features.projects.prior_agent_search as m

    assert not hasattr(m, "_KNOWN_OFFICIAL_ORGS")
