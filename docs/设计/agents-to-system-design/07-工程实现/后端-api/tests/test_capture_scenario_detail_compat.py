# -*- coding: utf-8 -*-
"""REA capture-browser-scenario --detail 兼容（方案 C · REA 6.8.0）。"""
from __future__ import annotations

from pathlib import Path

import adapters.rea.web_orchestrate as wo


def test_default_detail_mode_is_complete(monkeypatch) -> None:
    monkeypatch.delenv("ARW_WEB_REA_SCENARIO_DETAIL", raising=False)
    assert wo._scenario_detail_mode() == "complete"
    monkeypatch.setenv("ARW_WEB_REA_SCENARIO_DETAIL", "summary")
    assert wo._scenario_detail_mode() == "summary"
    monkeypatch.setenv("ARW_WEB_REA_SCENARIO_DETAIL", "off")
    assert wo._scenario_detail_mode() == "complete"


def test_build_args_omits_detail_by_default(tmp_path: Path) -> None:
    scen = tmp_path / "s.json"
    scen.write_text("{}", encoding="utf-8")
    args = wo._build_capture_browser_scenario_args(
        scen_path=scen,
        evidence_output=None,
        want_summary=False,
        cli_has_detail=False,
    )
    assert args[:3] == ["capture-browser-scenario", str(scen), "--format"]
    assert "--detail" not in args


def test_build_args_summary_requires_cli_and_evidence_output(tmp_path: Path) -> None:
    scen = tmp_path / "s.json"
    scen.write_text("{}", encoding="utf-8")
    out = tmp_path / "ev" / "scenario-evidence"
    # CLI 不支持 → 仍不传
    args = wo._build_capture_browser_scenario_args(
        scen_path=scen,
        evidence_output=out,
        want_summary=True,
        cli_has_detail=False,
    )
    assert "--detail" not in args
    # CLI 支持 → 必须带 evidence_output
    args2 = wo._build_capture_browser_scenario_args(
        scen_path=scen,
        evidence_output=out,
        want_summary=True,
        cli_has_detail=True,
    )
    assert args2[args2.index("--detail") + 1] == "summary"
    assert "--evidence_output" in args2
    assert str(out.resolve()) in args2


def test_unknown_detail_flag_detection() -> None:
    assert wo._unknown_detail_flag(
        {"ok": False, "parsed": {"code": "UNKNOWN", "message": "Unknown flag: --detail"}}
    )
    assert not wo._unknown_detail_flag({"ok": False, "parsed": {"message": "timeout"}})


def test_run_capture_retries_without_detail_on_unknown_flag(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ARW_WEB_REA_SCENARIO_DETAIL", "summary")
    wo._CAPTURE_DETAIL_HELP_CACHE["fake-rea"] = True
    calls: list[list[str]] = []

    def fake_run(rea_bin: str, args: list[str], *, timeout: float, cwd=None):
        calls.append(list(args))
        if "--detail" in args:
            return {
                "ok": False,
                "returncode": 1,
                "reason": "exit:1",
                "parsed": {"code": "UNKNOWN", "message": "Unknown flag: --detail"},
                "stdout": "",
                "stderr": "",
            }
        return {"ok": True, "returncode": 0, "reason": "", "parsed": {"ok": True}, "stdout": "{}", "stderr": ""}

    monkeypatch.setattr(wo, "_run_rea", fake_run)
    scen = tmp_path / "scenario.json"
    scen.write_text("{}", encoding="utf-8")
    res = wo._run_capture_browser_scenario(
        rea_bin="fake-rea",
        scen_path=scen,
        evidence_dir=tmp_path / "out",
    )
    assert res.get("ok") is True
    assert res.get("detail_flag_stripped") is True
    assert len(calls) == 2
    assert "--detail" in calls[0]
    assert "--detail" not in calls[1]


def test_run_capture_default_never_passes_detail(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("ARW_WEB_REA_SCENARIO_DETAIL", raising=False)
    wo._CAPTURE_DETAIL_HELP_CACHE.clear()
    calls: list[list[str]] = []

    def fake_run(rea_bin: str, args: list[str], *, timeout: float, cwd=None):
        calls.append(list(args))
        return {"ok": True, "returncode": 0, "reason": "", "parsed": {}, "stdout": "", "stderr": ""}

    monkeypatch.setattr(wo, "_run_rea", fake_run)
    monkeypatch.setattr(wo, "_capture_scenario_cli_has_detail", lambda _b: True)
    scen = tmp_path / "scenario.json"
    scen.write_text("{}", encoding="utf-8")
    res = wo._run_capture_browser_scenario(
        rea_bin="fake-rea",
        scen_path=scen,
        evidence_dir=tmp_path / "out",
    )
    assert res.get("scenario_detail_mode") == "complete"
    assert calls and "--detail" not in calls[0]
