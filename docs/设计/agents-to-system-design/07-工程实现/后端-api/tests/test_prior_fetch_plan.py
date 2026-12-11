# -*- coding: utf-8 -*-
"""
Resolve-then-Fetch 合同单测（四渠道 URL 形态全表 · 禁业务抽检）。
"""
from __future__ import annotations

from unittest.mock import patch


def test_github_repo_resolves_to_raw_http():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    with patch(
        "app.features.projects.prior_fetch_plan._github_readme_download_url",
        return_value="https://raw.githubusercontent.com/OAI/OpenAPI-Specification/main/README.md",
    ):
        plan = resolve_fetch_plan(
            url="https://github.com/OAI/OpenAPI-Specification",
            channel="github",
        )
    assert plan.ok is True
    assert plan.fetch_mode == "raw_http"
    assert plan.needs_browser is False
    assert "raw.githubusercontent.com" in plan.resolved_url
    assert plan.channel == "github"


def test_github_blob_to_raw():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    plan = resolve_fetch_plan(
        url="https://github.com/OAI/OpenAPI-Specification/blob/main/README.md",
        channel="github",
    )
    assert plan.ok
    assert plan.fetch_mode == "raw_http"
    assert plan.resolved_url.endswith("/main/README.md")
    assert "raw.githubusercontent.com" in plan.resolved_url


def test_official_pending_rejected():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    plan = resolve_fetch_plan(
        url="https://open.kingdee.com/",
        channel="official",
        official_pending=True,
    )
    assert plan.ok is False
    assert plan.error == "official_pending"
    assert plan.fetch_mode == "rejected"


def test_noise_rejected():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    plan = resolve_fetch_plan(
        url="https://example.com/x",
        channel="github",
        kind="noise",
    )
    assert plan.ok is False
    assert plan.error == "noise_forbidden"


def test_official_uses_browser_bm25_when_keyword():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    plan = resolve_fetch_plan(
        url="https://open.kingdee.com/",
        channel="official",
        official_pending=False,
        search_keyword="金蝶云星空",
    )
    assert plan.ok
    assert plan.fetch_mode == "browser_md"
    assert plan.crawler_profile == "bm25"
    assert plan.needs_browser is True


def test_openapi_prefers_spec_raw():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    with patch(
        "app.features.projects.prior_fetch_plan._github_find_openapi_raw",
        return_value="https://raw.githubusercontent.com/OAI/OpenAPI-Specification/main/schemas/v3.1/schema.yaml",
    ):
        plan = resolve_fetch_plan(
            url="https://github.com/OAI/OpenAPI-Specification",
            channel="openapi",
        )
    assert plan.ok
    assert plan.channel == "openapi"
    assert plan.fetch_mode == "raw_http"
    assert plan.resolved_url.endswith("schema.yaml")


def test_gitee_repo_raw_guess():
    from app.features.projects.prior_fetch_plan import resolve_fetch_plan

    plan = resolve_fetch_plan(
        url="https://gitee.com/foo/bar",
        channel="gitee",
    )
    assert plan.ok
    assert plan.fetch_mode == "raw_http"
    assert "/raw/master/README.md" in plan.resolved_url


def test_domain_model_hint():
    from app.features.projects.prior_fetch_plan import suggest_kind_from_text

    assert suggest_kind_from_text("金蝶 对象模型 说明") == "domain_model"
    assert suggest_kind_from_text("random sdk") is None


def test_folder_for_channel_matches_ui_tabs():
    from app.features.projects.prior_fetch_plan import folder_for_channel

    assert folder_for_channel("github") == "GitHub"
    assert folder_for_channel("openapi") == "OpenAPI"
    assert folder_for_channel("official") == "官网"
    assert folder_for_channel("forum") == "社区"
    assert folder_for_channel("github", tier="aux") == "GitHub"
    assert folder_for_channel("aux") == "辅助资料"


def test_dedupe_cross_channel_prefers_openapi():
    from app.features.projects.prior_agent_search import _dedupe_cross_channel

    out = _dedupe_cross_channel(
        [
            {
                "url": "https://github.com/OAI/OpenAPI-Specification",
                "channel": "github",
                "tier": "secondary",
            },
            {
                "url": "https://github.com/OAI/OpenAPI-Specification/",
                "channel": "openapi",
                "tier": "core",
            },
        ]
    )
    assert len(out) == 1
    assert out[0]["channel"] == "openapi"
