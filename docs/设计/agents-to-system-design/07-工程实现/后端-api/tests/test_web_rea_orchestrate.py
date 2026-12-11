# -*- coding: utf-8 -*-
"""
Web-REA 编排单测：默认 on（全档）· 可显式关闸 · HAR 投影绑定不覆盖既有 bindings。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.rea.web_orchestrate import LOCKED_WEB_CLI, run_web_rea_orchestrate
from adapters.rea.web_rea_config import (
    ALL_TIERS,
    DEFAULT_TIERS,
    is_web_rea_enabled,
    resolve_web_rea_tiers,
)
from app.features.projects.unit_evidence import bind_units_evidence


def test_locked_cli_inventory_is_46() -> None:
    assert len(LOCKED_WEB_CLI) == 46
    assert "inspect-web-network-capture" in LOCKED_WEB_CLI
    assert "environment-build" in LOCKED_WEB_CLI
    assert "capture-browser-scenario" in LOCKED_WEB_CLI


def test_web_rea_default_on(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """无 env/项目配置时默认开启（通用最强）。"""
    monkeypatch.delenv("ARW_WEB_REA_ENABLED", raising=False)
    monkeypatch.delenv("ARW_WEB_REA_TIERS", raising=False)
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    assert is_web_rea_enabled("proj-x") is True
    assert DEFAULT_TIERS == ALL_TIERS


def test_web_rea_explicit_off(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """显式关闸：行为回到跳过编排（不伤回退）。"""
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "0")
    assert is_web_rea_enabled("proj-x") is False
    r1 = tmp_path / "R1"
    r1.mkdir()
    result = run_web_rea_orchestrate(r1_dir=r1, project_id="proj-x", base_url="https://example.test")
    assert result["skipped"] is True
    assert result["reason"] == "web_rea_disabled"
    assert not (r1 / "web_rea").exists()
    assert not (r1 / "unit_bindings.json").exists()


def test_tiers_default_and_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ARW_WEB_REA_TIERS", raising=False)
    assert resolve_web_rea_tiers("") == ALL_TIERS
    monkeypatch.setenv("ARW_WEB_REA_TIERS", "L0,L2")
    assert resolve_web_rea_tiers("") == frozenset({"L0", "L2"})

def test_enabled_har_projects_bindings_without_overwrite(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "1")
    monkeypatch.setenv("ARW_WEB_REA_TIERS", "L0,L5")
    r1 = tmp_path / "R1"
    har_dir = r1 / "har"
    har_dir.mkdir(parents=True)
    (r1 / "checked_actions.json").write_text(
        json.dumps(
            {
                "parallel_actions": [
                    {"id": "Save", "title": "保存"},
                    {"id": "Export", "title": "导出"},
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    # 既有人工绑定：Save 不得被覆盖
    (r1 / "unit_bindings.json").write_text(
        json.dumps(
            {
                "bindings": [
                    {
                        "op_id": "Save",
                        "gold_samples": 1,
                        "api_binding": {
                            "mode": "local_replay",
                            "path": "/manual/Save",
                            "recorded_response": {"ok": True, "source": "manual"},
                        },
                    }
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    har_doc = {
        "log": {
            "version": "1.2",
            "creator": {"name": "fixture", "version": "1"},
            "entries": [
                {
                    "request": {
                        "method": "POST",
                        "url": "https://example.test/api/Save?x=1",
                        "postData": {"text": '{"op":"Save"}'},
                    },
                    "response": {"status": 200, "content": {"text": "{}"}},
                },
                {
                    "request": {
                        "method": "POST",
                        "url": "https://example.test/api/Export",
                        "postData": {"text": "Export"},
                    },
                    "response": {"status": 200, "content": {"text": "{}"}},
                },
            ],
        }
    }
    (har_dir / "ops.har").write_text(json.dumps(har_doc), encoding="utf-8")

    result = run_web_rea_orchestrate(
        r1_dir=r1,
        project_id="proj-har",
        base_url="https://example.test",
        force_enabled=True,
    )
    assert result.get("skipped") is False
    assert (r1 / "web_rea" / "v1" / "report.json").is_file()
    report = json.loads((r1 / "web_rea" / "v1" / "report.json").read_text(encoding="utf-8"))
    assert report["schema"] == "arw.web_rea.report.v1"
    assert "L0" in report["tiers_run"]
    assert report["inventory"]["locked_total"] == 46

    bindings_doc = json.loads((r1 / "unit_bindings.json").read_text(encoding="utf-8"))
    by_op = {b["op_id"]: b for b in bindings_doc["bindings"]}
    assert by_op["Save"]["api_binding"]["path"] == "/manual/Save"
    assert by_op["Export"]["api_binding"]["mode"] == "local_replay"
    assert "Export" in by_op["Export"]["api_binding"]["path"] or by_op["Export"]["api_binding"]["path"].endswith(
        "/Export"
    )

    units = bind_units_evidence(
        r1,
        [
            {"kind": "form_operation", "op_id": "Save", "title": "保存", "form_id": "X", "evidence": {}},
            {"kind": "form_operation", "op_id": "Export", "title": "导出", "form_id": "X", "evidence": {}},
        ],
    )
    by_u = {u["op_id"]: u for u in units}
    assert by_u["Save"]["evidence"]["api_binding"]["path"] == "/manual/Save"
    assert by_u["Export"]["evidence"]["api_binding"]["mode"] == "local_replay"


def test_force_disabled_even_if_env_on(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "1")
    r1 = tmp_path / "R1"
    r1.mkdir()
    # force_enabled=False 显式关（用于调用方测试）
    result = run_web_rea_orchestrate(r1_dir=r1, project_id="p", force_enabled=False)
    assert result["skipped"] is True
    assert not (r1 / "web_rea").exists()


def test_t_corr_c4b_corroboration_ref_no_path_binding(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """C4b：report 含 corroboration_ref；Pack path 不写入 api_binding。"""
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "1")
    monkeypatch.setenv("ARW_WEB_REA_TIERS", "L0")
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    r1.mkdir(parents=True)
    from app.platform.workspace import leaf_corroboration_pack_path

    pack_path = leaf_corroboration_pack_path(leaf)
    pack_path.parent.mkdir(parents=True)
    pack = {
        "schema": "arw.corroboration.pack.v1",
        "openapi": {
            "status": "fuzzy",
            "candidates": [{"method": "POST", "path": "/pack/only/path", "summary": "x"}],
        },
        "sql": {"status": "miss", "tables_hit": [], "fields_hint": []},
        "path": str(pack_path),
    }
    pack_path.write_text(json.dumps(pack), encoding="utf-8")
    result = run_web_rea_orchestrate(
        r1_dir=r1,
        project_id="proj-c4b",
        base_url="https://example.test",
        force_enabled=True,
        corroboration_pack=pack,
        op_manifest=[{"op_id": "NoClick", "title": "", "clickable": {}}],
        capture_plan={"queue": [{"op_id": "NoClick", "status": "pending"}]},
        active_op_id="NoClick",
    )
    assert result.get("skipped") is False
    assert result.get("corroboration_ref")
    report = json.loads((r1 / "web_rea" / "v1" / "report.json").read_text(encoding="utf-8"))
    assert report.get("corroboration_ref")
    # SKIP 诚实：无 clickable → skip.json + limitations
    skip = r1 / "web_rea" / "v1" / "scenarios" / "NoClick" / "skip.json"
    assert skip.is_file()
    skip_doc = json.loads(skip.read_text(encoding="utf-8"))
    assert skip_doc.get("limitations")
    # 不得因 Pack 伪造 binding.path
    bind_path = r1 / "unit_bindings.json"
    if bind_path.is_file():
        doc = json.loads(bind_path.read_text(encoding="utf-8"))
        for b in doc.get("bindings") or []:
            path = str(((b.get("api_binding") or {}) if isinstance(b, dict) else {}).get("path") or "")
            assert "/pack/only/path" not in path


def test_t_corr_c4b_pack_without_path_field_backfills_disk(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """盘上 Pack 无 path 字段时，编排仍须回填 corroboration_ref。"""
    monkeypatch.setenv("ARW_WEB_REA_ENABLED", "1")
    monkeypatch.setenv("ARW_WEB_REA_TIERS", "L0")
    leaf = tmp_path / "leaf"
    r1 = leaf / "R1"
    r1.mkdir(parents=True)
    from app.platform.workspace import leaf_corroboration_pack_path

    pack_path = leaf_corroboration_pack_path(leaf)
    pack_path.parent.mkdir(parents=True)
    pack_on_disk = {
        "schema": "arw.corroboration.pack.v1",
        "openapi": {"status": "miss", "candidates": []},
        "sql": {"status": "miss", "tables_hit": [], "fields_hint": []},
    }
    pack_path.write_text(json.dumps(pack_on_disk), encoding="utf-8")
    # 模拟读盘后传入（无 path 键）
    result = run_web_rea_orchestrate(
        r1_dir=r1,
        project_id="proj-c4b-pathless",
        force_enabled=True,
        corroboration_pack=dict(pack_on_disk),
        op_manifest=[{"op_id": "NoClick", "title": "", "clickable": {}}],
        capture_plan={"queue": [{"op_id": "NoClick", "status": "pending"}]},
        active_op_id="NoClick",
    )
    assert str(result.get("corroboration_ref") or "").endswith("先验/印证包/v1.json")
    report = json.loads((r1 / "web_rea" / "v1" / "report.json").read_text(encoding="utf-8"))
    assert str(report.get("corroboration_ref") or "").endswith("先验/印证包/v1.json")
