# -*- coding: utf-8 -*-
"""
WP-B：align_gold_to_eq soft/strict 单测。

作用：验证脏行进 skipped_*、soft 不进否决 reasons；strict 保持旧行为。
业务关联：FD-GOLD-SOFT §4。
"""

from __future__ import annotations

from app.features.projects.r5_code_package import align_gold_to_eq, resolve_gold_align_policy


def test_resolve_policy_default_soft(monkeypatch):
    monkeypatch.delenv("ARW_GOLD_ALIGN_POLICY", raising=False)
    assert resolve_gold_align_policy() == "soft"
    monkeypatch.setenv("ARW_GOLD_ALIGN_POLICY", "STRICT")
    assert resolve_gold_align_policy() == "strict"
    monkeypatch.setenv("ARW_GOLD_ALIGN_POLICY", "weird")
    assert resolve_gold_align_policy() == "soft"


def test_soft_skips_unnormalizable_not_in_reasons():
    samples = [
        {"raw": ["A1", "n1"], "fieldKeys": "FNumber,FName"},
        {"raw": {"store": 1}, "fieldKeys": "FNumber,FName"},
        {"raw": ["A2", "n2"], "fieldKeys": "FNumber,FName"},
    ]
    eq = [{"FNumber": "A1", "FName": "n1"}, {"FNumber": "A2", "FName": "n2"}]
    out = align_gold_to_eq(
        samples=samples,
        field_keys=["FNumber", "FName"],
        eq_rows=eq,
        required_min=2,
        policy="soft",
    )
    assert out["ok"] is True
    assert out["usable_sample_count"] == 2
    assert out["skipped_indices"] == [1]
    assert any("unnormalizable[1]" in r for r in out["skipped_reasons"])
    assert not any("unnormalizable" in r for r in out["reasons"])
    assert out["missing_indices"] == []


def test_strict_puts_unnormalizable_in_reasons():
    samples = [
        {"raw": ["A1", "n1"], "fieldKeys": "FNumber,FName"},
        {"raw": {"store": 1}, "fieldKeys": "FNumber,FName"},
    ]
    eq = [{"FNumber": "A1", "FName": "n1"}]
    out = align_gold_to_eq(
        samples=samples,
        field_keys=["FNumber", "FName"],
        eq_rows=eq,
        required_min=2,
        policy="strict",
    )
    assert out["ok"] is False
    assert out["skipped_indices"] == [1]
    assert any("unnormalizable[1]" in r for r in out["reasons"])
    assert any("aligned_gold<" in r for r in out["reasons"])


def test_soft_usable_one_ok_no_aligned_min_reason():
    samples = [{"raw": ["A1", "n1"], "fieldKeys": "FNumber,FName"}]
    eq = [{"FNumber": "A1", "FName": "n1"}]
    out = align_gold_to_eq(
        samples=samples,
        field_keys=["FNumber", "FName"],
        eq_rows=eq,
        required_min=2,
        policy="soft",
    )
    assert out["ok"] is True
    assert out["usable_sample_count"] == 1
    assert not any("aligned_gold<" in r for r in out["reasons"])


def test_soft_missing_in_eq_still_hard():
    samples = [{"raw": ["A1", "n1"], "fieldKeys": "FNumber,FName"}]
    eq = [{"FNumber": "Z9", "FName": "other"}]
    out = align_gold_to_eq(
        samples=samples,
        field_keys=["FNumber", "FName"],
        eq_rows=eq,
        required_min=2,
        policy="soft",
    )
    assert out["ok"] is False
    assert out["missing_indices"] == [0]
    assert any("gold_not_in_eq" in r for r in out["reasons"])


def test_strict_dirty_reasons_even_if_skipped_tracked():
    """B-T6：strict+脏 ⇒ reasons 含 unnormalizable 且 skipped 非空。"""
    samples = [{"raw": {"ui": True}, "fieldKeys": "FNumber,FName"}]
    out = align_gold_to_eq(
        samples=samples,
        field_keys=["FNumber", "FName"],
        eq_rows=[],
        required_min=2,
        policy="strict",
    )
    assert out["skipped_indices"] == [0]
    assert any("unnormalizable" in r for r in out["reasons"])
