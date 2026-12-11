"""
能力图缺口补跑回写单测。
"""

from __future__ import annotations

import json
from pathlib import Path

from adapters.browser_use.cfm_compile import compile_cfm_prior_map
from adapters.browser_use.cfm_gap_run import finalize_gap_runs_for_job, mark_gap_run_started
from adapters.browser_use.cfm_io import CFM_REL, GAP_RUNS_DIR, GAP_SET_NAME


def _write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_gap_run_start_and_finalize(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("ARW_BU_CFM_ALLOW_MKDIR", raising=False)
    _write_json(
        tmp_path / "先验" / "印证包" / "v1.json",
        {"openapi": {"candidates": [{"summary": "提交", "source_ref": {"id": "O.Submit"}}]}, "sql": {}},
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "包.json",
        {"op_hints": [{"op_id": "Submit", "title": "提交"}], "field_allowlist": []},
    )
    _write_json(
        tmp_path / "先验" / "资源图" / "v1" / "缺口台账.json",
        {"ops": [{"op_id": "Submit", "title": "提交", "required": True, "noop": False, "lane": "required"}]},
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
                    "schedule_state": "open",
                }
            ],
        },
    )
    mark_gap_run_started(
        tmp_path,
        gap_id="gap:Submit",
        job_id="job-gap-1",
        capability_id="Submit",
        display="提交",
    )
    run_path = root / GAP_RUNS_DIR / "gap_Submit.json"
    assert run_path.is_file()
    run = json.loads(run_path.read_text(encoding="utf-8"))
    assert run["schedule_state"] == "running"
    assert run["job_id"] == "job-gap-1"

    fmap = {
        "capabilities": [
            {"capability_id": "Submit", "evidence": "verified_ok", "origin": "from_prior"}
        ]
    }
    fin = finalize_gap_runs_for_job(tmp_path, job_id="job-gap-1", function_map=fmap)
    assert fin["updated"] >= 1
    gaps = json.loads((root / GAP_SET_NAME).read_text(encoding="utf-8"))["gaps"]
    assert all(g.get("capability_id") != "Submit" for g in gaps)
    run2 = json.loads(run_path.read_text(encoding="utf-8"))
    assert run2["result"] == "verified_ok"
    assert run2["schedule_state"] == "done"
