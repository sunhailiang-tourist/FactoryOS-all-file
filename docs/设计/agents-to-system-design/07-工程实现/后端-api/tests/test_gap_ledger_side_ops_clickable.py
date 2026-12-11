# -*- coding: utf-8 -*-
"""Gap Ledger B0/B1/B3 单测（FD-CORR T-CORR-B*）。"""
from __future__ import annotations

import json
from pathlib import Path

from app.features.resource_map.capture_plan import ensure_capture_plan
from app.features.resource_map.gap_ledger import build_gap_ledger


def _write_units(r1: Path, titles: list[str]) -> None:
    units = [
        {
            "unit_id": f"u.{t}",
            "op_id": t,
            "title": t,
            "status": "unknown",
        }
        for t in titles
    ]
    (r1 / "capability_units.json").write_text(
        json.dumps({"units": units, "summary": {"total": len(units)}}, ensure_ascii=False),
        encoding="utf-8",
    )


def test_t_corr_b0_units_then_ledger_total(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    leaf.mkdir()
    r1.mkdir()
    _write_units(r1, ["View", "Save"])
    ledger = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={"form_id": "X"})
    assert int((ledger.get("summary") or {}).get("total") or 0) >= 1
    assert len(ledger.get("ops") or []) >= 1


def test_t_corr_b1_side_ops_union(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    leaf.mkdir()
    r1.mkdir()
    (r1 / "business_flow_reference.json").write_text(
        json.dumps(
            {
                "side_ops": [
                    {"op_id": "Export", "title": "导出", "text": "导出"},
                    {"name": "Save", "title": "保存"},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    ledger = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={})
    ids = {str(o.get("op_id")) for o in (ledger.get("ops") or [])}
    assert "Export" in ids or any("Export" in i for i in ids)
    assert len(ledger.get("ops") or []) >= 1


def test_t_corr_b1a_alias_dedupe(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    leaf.mkdir()
    r1.mkdir()
    _write_units(r1, ["Save"])
    (r1 / "business_flow.json").write_text(
        json.dumps({"side_ops": [{"op_id": "u.Save", "title": "保存", "name": "Save"}]}, ensure_ascii=False),
        encoding="utf-8",
    )
    ledger = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={})
    save_ops = [
        o
        for o in (ledger.get("ops") or [])
        if "save" in str(o.get("op_id") or "").lower()
        or "save" in str(o.get("title") or "").lower()
    ]
    assert len(save_ops) <= 2  # 别名合并后不得膨胀为双 pending 源
    plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)
    pending_save = [
        q
        for q in (plan.get("queue") or [])
        if q.get("status") == "pending"
        and "save" in str(q.get("op_id") or "").lower()
    ]
    assert len(pending_save) <= 1


def test_t_corr_b3_title_to_clickable_text(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    leaf.mkdir()
    r1.mkdir()
    (r1 / "capability_units.json").write_text(
        json.dumps(
            {
                "units": [
                    {
                        "unit_id": "u1",
                        "op_id": "View",
                        "title": "查看列表",
                        "clickable": {"text": None, "selector": None},
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    ledger = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={})
    op = (ledger.get("ops") or [])[0]
    clickable = op.get("clickable") or {}
    assert str(clickable.get("text") or "") == "查看列表"
    # CI-D.1：纯 text 不算 constructible；计入 text_only_count
    ratio = (ledger.get("summary") or {}).get("clickable_constructible_ratio")
    assert ratio is not None and float(ratio) == 0.0
    assert int((ledger.get("summary") or {}).get("text_only_count") or 0) >= 1
    assert str(op.get("next_action") or "") == "observe"


def test_t_corr_b0e_ensure_rebuilds_when_units_exist(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    leaf.mkdir()
    r1.mkdir()
    # 先空 ledger
    empty = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={})
    assert int((empty.get("summary") or {}).get("total") or 0) == 0
    _write_units(r1, ["View"])
    rebuilt = build_gap_ledger(leaf_dir=leaf, r1_dir=r1, pack=None, object_keys={})
    assert int((rebuilt.get("summary") or {}).get("total") or 0) >= 1
