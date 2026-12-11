# -*- coding: utf-8 -*-
"""活证×Pack 印证引擎单测（FD-CORR T-CORR-C4/C5）。"""
from __future__ import annotations

import json
from pathlib import Path

from app.features.resource_map.corroborate import corroborate_live_vs_prior


def test_t_corr_c4_no_body_not_green(tmp_path: Path) -> None:
    scen = tmp_path / "scenarios" / "View"
    scen.mkdir(parents=True)
    rep = corroborate_live_vs_prior(
        op_id="View",
        pack={"openapi": {"candidates": [{"method": "POST", "path": "/api/x"}]}},
        evidence_ref={},
        har_path=None,
        scenario_dir=scen,
    )
    assert rep.get("ok") is False
    assert "corroboration_no_body" in (rep.get("limitations") or [])
    assert float(rep.get("openapi_score") or 0) == 0.0


def test_t_corr_c4_body_and_candidate_score(tmp_path: Path) -> None:
    scen = tmp_path / "scenarios" / "View"
    scen.mkdir(parents=True)
    (scen / "result.json").write_text(
        json.dumps({"method": "post", "url": "https://x/api/x", "text": '{"a":1}'}),
        encoding="utf-8",
    )
    pack = {
        "openapi": {"candidates": [{"method": "POST", "path": "/api/x"}]},
        "sql": {"status": "hit", "fields_hint": ["a"], "tables_hit": []},
    }
    rep = corroborate_live_vs_prior(
        op_id="View",
        pack=pack,
        evidence_ref={"has_response_body": True},
        har_path=None,
        scenario_dir=scen,
    )
    assert rep.get("ok") is True
    assert float(rep.get("openapi_score") or 0) >= 0.8
    assert rep.get("sql_field_hit") is True
    assert Path(str(rep.get("path") or "")).is_file()


def test_t_corr_c5_low_score_recapture(tmp_path: Path) -> None:
    scen = tmp_path / "scenarios" / "Save"
    scen.mkdir(parents=True)
    (scen / "result.json").write_text('{"noise": true}', encoding="utf-8")
    pack = {
        "openapi": {"candidates": [{"method": "DELETE", "path": "/never/match/this"}]},
        "sql": {"status": "miss", "fields_hint": [], "tables_hit": []},
    }
    rep = corroborate_live_vs_prior(
        op_id="Save",
        pack=pack,
        evidence_ref={"has_response_body": True},
        har_path=None,
        scenario_dir=scen,
    )
    assert float(rep.get("openapi_score") or 0) < 0.3
    assert rep.get("next_action") in {"recapture", "manual_har"}
