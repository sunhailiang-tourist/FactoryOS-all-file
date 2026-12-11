"""
一键缺口补跑批次 + 清单结案单测。
"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.browser_use.cfm_compile import compile_cfm_prior_map
from adapters.browser_use.cfm_gap_run import (
    complete_batch_if_done,
    create_gap_batch,
    finalize_gap_runs_for_job,
    list_schedulable_gaps,
    mark_batch_item_skipped,
    mark_gap_run_started,
    next_pending_gap,
    write_gap_list_verdict,
)
from adapters.browser_use.cfm_io import CFM_REL, GAP_BATCH_NAME, GAP_SET_NAME, GAP_VERDICT_NAME


def _write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def _seed_leaf(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _write_json(
        tmp_path / "先验" / "印证包" / "v1.json",
        {
            "openapi": {
                "candidates": [
                    {"summary": "提交", "source_ref": {"id": "O.Submit"}},
                    {"summary": "审核", "source_ref": {"id": "O.Audit"}},
                ]
            },
            "sql": {},
        },
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "包.json",
        {
            "op_hints": [
                {"op_id": "Submit", "title": "提交"},
                {"op_id": "Audit", "title": "审核"},
            ],
            "field_allowlist": [],
        },
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "缺口台账.json",
        {
            "ops": [
                {"op_id": "Submit", "title": "提交", "required": True, "noop": False, "lane": "required"},
                {"op_id": "Audit", "title": "审核", "required": True, "noop": False, "lane": "required"},
            ]
        },
    )
    compile_cfm_prior_map(tmp_path, write=True)
    root = tmp_path / "browser_use" / "v1" / CFM_REL
    _write_json(
        root / GAP_SET_NAME,
        {
            "schema_version": "arw.cfm.gap_set.v1",
            "round": 0,
            "gaps": [
                {
                    "gap_id": "gap:Submit",
                    "capability_id": "Submit",
                    "display": "提交",
                    "priority": "required",
                    "origin": "from_prior",
                    "schedule_state": "open",
                },
                {
                    "gap_id": "gap:Audit",
                    "capability_id": "Audit",
                    "display": "审核",
                    "priority": "required",
                    "origin": "from_prior",
                    "schedule_state": "open",
                },
            ],
        },
    )


def test_batch_create_skip_and_verdict(tmp_path: Path, monkeypatch):
    _seed_leaf(tmp_path, monkeypatch)
    gaps = list_schedulable_gaps(tmp_path)
    assert len(gaps) == 2
    batch = create_gap_batch(tmp_path, project_id="p1", node_id="n1", gaps=gaps)
    assert batch["status"] == "running"
    assert (tmp_path / "browser_use" / "v1" / CFM_REL / GAP_BATCH_NAME).is_file()

    nxt = next_pending_gap(batch)
    assert nxt and nxt["gap_id"] in {"gap:Audit", "gap:Submit"}
    # 首条跳过不拦；次条补跑后 verified → cleared
    first_id = str(nxt["gap_id"])
    second_id = "gap:Submit" if first_id == "gap:Audit" else "gap:Audit"
    second_cap = "Submit" if second_id == "gap:Submit" else "Audit"
    mark_batch_item_skipped(tmp_path, gap_id=first_id, reason="机制不可用测例")
    mark_gap_run_started(
        tmp_path,
        gap_id=second_id,
        job_id="job-a",
        capability_id=second_cap,
        display=second_cap,
        batch_id=batch["batch_id"],
    )
    finalize_gap_runs_for_job(
        tmp_path,
        job_id="job-a",
        function_map={
            "capabilities": [
                {"capability_id": second_cap, "evidence": "verified_ok", "origin": "from_prior"}
            ]
        },
    )
    verdict = complete_batch_if_done(tmp_path)
    assert verdict is not None
    assert (tmp_path / "browser_use" / "v1" / CFM_REL / GAP_VERDICT_NAME).is_file()
    sm = verdict["summary"]
    assert sm["cleared"] >= 1
    assert sm["skipped_no_block"] >= 1 or sm["inconclusive"] >= 1
    by_id = {i["gap_id"]: i["verdict"] for i in verdict["items"]}
    assert by_id[second_id] == "cleared"
    assert by_id[first_id] == "inconclusive"


def test_verdict_confirmed_when_still_open(tmp_path: Path, monkeypatch):
    _seed_leaf(tmp_path, monkeypatch)
    batch = create_gap_batch(tmp_path, project_id="p1", node_id="n1")
    mark_gap_run_started(
        tmp_path,
        gap_id="gap:Submit",
        job_id="job-s",
        capability_id="Submit",
        display="提交",
        batch_id=batch["batch_id"],
    )
    finalize_gap_runs_for_job(
        tmp_path,
        job_id="job-s",
        function_map={"capabilities": []},
    )
    mark_batch_item_skipped(tmp_path, gap_id="gap:Audit", reason="skip rest")
    verdict = write_gap_list_verdict(tmp_path)
    by_id = {i["gap_id"]: i["verdict"] for i in verdict["items"]}
    assert by_id["gap:Submit"] == "confirmed_gap"
