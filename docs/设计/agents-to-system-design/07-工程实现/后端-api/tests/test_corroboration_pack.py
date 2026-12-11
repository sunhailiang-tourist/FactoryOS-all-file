# -*- coding: utf-8 -*-
"""Corroboration Pack 单测（FD-CORR T-CORR-A*）。"""
from __future__ import annotations

import json
from pathlib import Path

from app.features.resource_map.corroboration_pack import (
    SCHEMA,
    build_corroboration_pack,
    pack_path_for_leaf,
)


def test_t_corr_a1_writes_v1_json(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    proj = tmp_path / "proj"
    leaf.mkdir()
    proj.mkdir()
    doc = build_corroboration_pack(
        project_dir=proj,
        leaf_dir=leaf,
        object_keys={"form_id": "BD_OPERATOR"},
        form_id="BD_OPERATOR",
        titles=["查询"],
    )
    assert doc.get("ok") is True
    assert doc.get("schema") == SCHEMA
    out = pack_path_for_leaf(leaf)
    assert out.is_file()
    assert out.name == "v1.json"
    assert "hypotheses" not in out.name
    disk = json.loads(out.read_text(encoding="utf-8"))
    assert disk["schema"] == SCHEMA
    assert "openapi" in disk and "sql" in disk


def test_t_corr_a3_no_exact_form_fuzzy_or_miss(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    proj = tmp_path / "proj"
    leaf.mkdir()
    proj.mkdir()
    doc = build_corroboration_pack(
        project_dir=proj,
        leaf_dir=leaf,
        object_keys={"form_id": "NO_SUCH_FORM_XYZ"},
        form_id="NO_SUCH_FORM_XYZ",
        titles=[],
    )
    status = (doc.get("openapi") or {}).get("status")
    assert status in {"fuzzy", "miss"}
    if status == "miss":
        assert (doc.get("openapi") or {}).get("candidates") == []


def test_t_corr_a5_rules_miss_empty(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    proj = tmp_path / "proj"
    leaf.mkdir()
    proj.mkdir()
    doc = build_corroboration_pack(
        project_dir=proj,
        leaf_dir=leaf,
        object_keys={},
        form_id="",
        titles=[],
    )
    assert doc.get("rules_status") == "miss"
    assert doc.get("rules_excerpt") == []


def test_t_corr_a5_rules_hit_with_fixture(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    proj = tmp_path / "proj"
    from app.platform.workspace import leaf_prior_dir

    leaf_prior_dir(leaf).mkdir(parents=True)
    rules = leaf_prior_dir(leaf) / "rules-demo.md"
    rules.write_text("# 业务规则\n保存前须校验编码唯一。\n", encoding="utf-8")
    proj.mkdir()
    doc = build_corroboration_pack(
        project_dir=proj,
        leaf_dir=leaf,
        object_keys={"form_id": "X"},
        form_id="X",
        titles=[],
    )
    assert doc.get("rules_status") == "hit"
    assert doc.get("rules_excerpt")
    assert doc["rules_excerpt"][0].get("source_ref", {}).get("path")
