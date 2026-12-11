"""
FD-BU-CFM WP1 · Compile 真实层。

夹具：tmp_path；零业务专名。
"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.browser_use.cfm_compile import compile_cfm_prior_map
from adapters.browser_use.cfm_io import COMPILE_REPORT_NAME, PRIOR_MAP_NAME, CFM_REL


def _write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_compile_empty_leaf(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    prior, report = compile_cfm_prior_map(tmp_path, write=True)
    assert report["compile_status"] == "empty"
    assert prior["compile_status"] == "empty"
    assert prior["capabilities"] == []
    assert (tmp_path / "browser_use" / "v1" / CFM_REL / PRIOR_MAP_NAME).is_file()


def test_compile_with_structured_prior(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _write_json(
        tmp_path / "先验" / "印证包" / "v1.json",
        {
            "schema": "arw.corroboration.pack.v1",
            "openapi": {
                "status": "exact",
                "candidates": [
                    {
                        "summary": "保存",
                        "source_ref": {"id": "OBJ.Save"},
                    },
                    {
                        "summary": "提交",
                        "source_ref": {"id": "OBJ.Submit"},
                    },
                ],
            },
            "sql": {"status": "miss"},
            "rules_status": "miss",
        },
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "包.json",
        {
            "schema": "arw.resource_map.pack.v1",
            "op_hints": [
                {"op_id": "Save", "title": "保存"},
                {"op_id": "Submit", "title": "提交"},
                {"op_id": "Audit", "title": "审核"},
            ],
            "field_allowlist": [{"name": "F1"}, {"name": "F2"}],
            "coverage": {"state": "S1"},
        },
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "缺口台账.json",
        {
            "schema": "arw.resource_map.gap_ledger.v1",
            "ops": [
                {"op_id": "Save", "title": "保存", "required": True, "noop": False, "lane": "required"},
                {"op_id": "Audit", "title": "审核", "required": True, "noop": False, "lane": "required"},
                {"op_id": "Noise", "title": "噪声", "required": False, "noop": True, "lane": "optional"},
            ],
        },
    )
    prior, report = compile_cfm_prior_map(tmp_path, write=True)
    assert report["compile_status"] == "full"
    assert report["field_allowlist_count"] == 2
    assert report["channel_status"]["sql"] == "miss"
    ids = {c["capability_id"] for c in prior["capabilities"]}
    assert "Save" in ids and "Submit" in ids and "Audit" in ids
    save = next(c for c in prior["capabilities"] if c["capability_id"] == "Save")
    assert save["priority"] == "required"
    assert save["origin"] == "from_prior"
    assert save["sources"]
    noise = next(c for c in prior["capabilities"] if c["capability_id"] == "Noise")
    assert noise["scope"] == "infra_or_noise"
    # 字段未建成能力节点
    assert "F1" not in ids
    assert (tmp_path / "browser_use" / "v1" / "能力图" / COMPILE_REPORT_NAME).is_file()


def test_compile_without_r1_still_full(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _write_json(
        tmp_path / "先验" / "印证包" / "v1.json",
        {"openapi": {"status": "exact", "candidates": [{"summary": "查看", "source_ref": {"id": "X.View"}}]}, "sql": {}},
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "包.json",
        {"op_hints": [{"op_id": "View", "title": "查看"}], "field_allowlist": []},
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "缺口台账.json",
        {"ops": [{"op_id": "View", "title": "查看", "required": False, "noop": False}]},
    )
    prior, report = compile_cfm_prior_map(tmp_path, write=False)
    assert report["compile_status"] == "full"
    assert "R1_business_flow_absent_ok" in report["notes"]
