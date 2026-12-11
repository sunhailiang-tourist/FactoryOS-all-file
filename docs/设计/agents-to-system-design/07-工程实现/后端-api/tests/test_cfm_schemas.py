"""
FD-BU-CFM WP0 · schema / 弱动作 / IO / 开关。

夹具：tmp_path；零业务专名。
"""

from __future__ import annotations

import pytest

from adapters.browser_use import cfm_io
from adapters.browser_use.cfm_schemas import (
    FORBIDDEN_REF_KEYS,
    enrichment_errors,
    explore_reference_forbidden_keys,
    validate_capability_node,
)
from adapters.browser_use.cfm_weak_actions import is_weak_action
from adapters.browser_use.config import (
    cfm_enabled,
    cfm_enrich_enabled,
    cfm_gap_autorun,
    cfm_mkdir_allowed,
    cfm_write_on_summary,
)


def test_cfm_switches_defaults(monkeypatch):
    for k in (
        "ARW_BU_CFM_ENABLED",
        "ARW_BU_CFM_ENRICH_ENABLED",
        "ARW_BU_CFM_GAP_AUTORUN",
        "ARW_BU_CFM_WRITE_ON_SUMMARY",
        "ARW_BU_CFM_ALLOW_MKDIR",
    ):
        monkeypatch.delenv(k, raising=False)
    assert cfm_enabled() is True
    assert cfm_enrich_enabled() is True
    assert cfm_gap_autorun() is False
    assert cfm_write_on_summary() is False
    assert cfm_mkdir_allowed() is True


def test_enrichment_requires_quote():
    node = {
        "capability_id": "c1",
        "origin": "ai_suggested",
        "display": "demo",
        "role_in_flow": "hint_only",
        "scope": "leaf_business",
        "priority": "optional",
        "enrichment": {
            "gap_reason": "missing",
            "rationale": "doc says",
            "confidence": "high",
            "based_on": [{"rel_path": "README.md", "quote_span": "", "channel": "doc"}],
        },
    }
    assert "enrichment_based_on_no_quote" in enrichment_errors(node)
    node["enrichment"]["based_on"][0]["quote_span"] = "应有提交"
    assert enrichment_errors(node) == []
    assert validate_capability_node(node, require_enrichment=True) == []


def test_explore_reference_forbids_playbook_keys():
    bad = {"real_capabilities": [], "click_sequence": [{"x": 1}]}
    assert "click_sequence" in explore_reference_forbidden_keys(bad)
    assert "click_sequence" in FORBIDDEN_REF_KEYS


def test_weak_action_detect():
    assert is_weak_action("打开菜单并浏览") is True
    assert is_weak_action("点击保存(写操作)") is False


def test_cfm_mkdir_denied_when_explicitly_off(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_BU_CFM_ALLOW_MKDIR", "0")
    with pytest.raises(cfm_io.CfmMkdirDenied):
        cfm_io.ensure_cfm_dir(tmp_path)


def test_cfm_atomic_write_chinese_dir(tmp_path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    d = cfm_io.ensure_cfm_dir(tmp_path)
    assert d.name == "能力图"
    path = d / cfm_io.PRIOR_MAP_NAME
    cfm_io.atomic_write_json(
        path,
        {"schema_version": "arw.cfm.prior_map.v1", "password": "secret", "ok": True},
    )
    doc = cfm_io.read_json(path)
    assert doc is not None
    assert doc.get("ok") is True
    assert "password" not in doc
    assert path.name == "真实层.json"
