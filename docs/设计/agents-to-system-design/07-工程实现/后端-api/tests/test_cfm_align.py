"""
FD-BU-CFM WP2–4 · Enrich/Align/缺口清单。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_align import align_cfm
from adapters.browser_use.cfm_compile import compile_cfm_prior_map
from adapters.browser_use.cfm_enrich import enrich_cfm_suggestions
from adapters.browser_use.cfm_io import CFM_REL, GAP_SET_NAME, FUNCTION_MAP_NAME
from adapters.browser_use.cfm_reference import build_explore_reference
from adapters.browser_use.cfm_schemas import explore_reference_forbidden_keys as ref_forbid


def _write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def _mini_prior(tmp_path: Path) -> None:
    _write_json(
        tmp_path / "先验" / "印证包" / "v1.json",
        {
            "openapi": {
                "status": "exact",
                "candidates": [
                    {"summary": "保存", "source_ref": {"id": "O.Save"}},
                    {"summary": "提交", "source_ref": {"id": "O.Submit"}},
                ],
            },
            "sql": {"status": "miss"},
        },
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "包.json",
        {
            "op_hints": [
                {"op_id": "Save", "title": "保存"},
                {"op_id": "Submit", "title": "提交"},
            ],
            "field_allowlist": [{"name": "F1"}],
        },
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "缺口台账.json",
        {
            "ops": [
                {"op_id": "Save", "title": "保存", "required": True, "noop": False, "lane": "required"},
                {"op_id": "Submit", "title": "提交", "required": True, "noop": False, "lane": "required"},
            ]
        },
    )


def test_enrich_drops_no_quote(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _mini_prior(tmp_path)
    prior, _ = compile_cfm_prior_map(tmp_path, write=True)
    sug, report = enrich_cfm_suggestions(
        tmp_path,
        prior,
        write=True,
        allow_llm=False,
        precomputed=[
            {
                "display": "幽灵能力",
                "enrichment": {
                    "gap_reason": "x",
                    "rationale": "y",
                    "confidence": "high",
                    "based_on": [{"rel_path": "README.md", "quote_span": "", "channel": "doc"}],
                },
            },
            {
                "display": "有出处能力",
                "enrichment": {
                    "gap_reason": "缺",
                    "rationale": "文档有",
                    "confidence": "high",
                    "based_on": [
                        {"rel_path": "README.md", "quote_span": "应支持提交", "channel": "doc"}
                    ],
                },
            },
        ],
    )
    assert report["dropped_no_quote"] >= 1
    assert report["accepted"] == 1
    assert len(sug["capabilities"]) == 1


def test_align_forces_gap_set_and_no_crud_fake(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _mini_prior(tmp_path)
    prior, _ = compile_cfm_prior_map(tmp_path, write=True)
    enrich_cfm_suggestions(tmp_path, prior, write=True, allow_llm=False, precomputed=[])
    # 仅有 CRUD 粗类，未点名 Submit → Submit 必须 prior_only 入缺口
    trace: dict[str, Any] = {
        "schema_version": "bu.explore.v1",
        "job_id": "j1",
        "status": "completed",
        "success": True,
        "leaf_ref": {},
        "steps": [
            {"intent": "查询-列表", "ok": True, "phase": "read"},
            {"intent": "新增-保存", "ok": True, "phase": "create"},
            {"intent": "编辑改为值后保存", "ok": True, "phase": "update"},
            {"intent": "删除-确认", "ok": True, "phase": "delete"},
            {"intent": "打开菜单", "ok": True, "phase": "enumerate"},
        ],
        "controls_found": [{"name": "保存"}],
    }
    success_before = trace["success"]
    out = align_cfm(tmp_path, trace=trace, prior_map=prior, write=True)
    assert trace["success"] is success_before
    gap_path = tmp_path / "browser_use" / "v1" / CFM_REL / GAP_SET_NAME
    assert gap_path.is_file()
    gaps = json.loads(gap_path.read_text(encoding="utf-8"))["gaps"]
    ids = {g["capability_id"] for g in gaps}
    assert "Submit" in ids
    fmap = json.loads((tmp_path / "browser_use" / "v1" / CFM_REL / FUNCTION_MAP_NAME).read_text(encoding="utf-8"))
    submit = next(c for c in fmap["capabilities"] if c["capability_id"] == "Submit")
    assert submit["evidence"] != "verified_ok"
    assert out["open_gaps"] >= 1


def test_reference_no_playbook_keys(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _mini_prior(tmp_path)
    prior, _ = compile_cfm_prior_map(tmp_path, write=True)
    ref = build_explore_reference(tmp_path, prior_map=prior, write=True)
    assert ref_forbid(ref) == []
    assert "click_sequence" not in ref
