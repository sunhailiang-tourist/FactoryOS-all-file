# -*- coding: utf-8 -*-
"""
resource_map 核心单测：A1–A16 / G6 / G14 / identity / meta scope。
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from app.features.resource_map import ensure_leaf_resource_map
from app.features.resource_map import config, identity, inject, meta_tables, openapi_index, pack, promote, proposer, reasons, sql_index
from app.platform.workspace import capability_project_dir, project_groups_root

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "resource_map"


def _seed_project(name: str, fixture: str) -> Path:
    src = FIXTURES / fixture
    root = capability_project_dir(project_name=name)
    if src.is_dir():
        for item in src.iterdir():
            dest = root / item.name
            if item.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(item, dest)
            else:
                shutil.copy2(item, dest)
    return root


def _leaf_with_register(project_root: Path, form_id: str) -> Path:
    leaf = project_root / "系统模块" / "测模块" / "测功能"
    leaf.mkdir(parents=True, exist_ok=True)
    (leaf / "注册文档.md").write_text(
        "# 注册\n\n```json\n"
        + json.dumps({"form_id": form_id, "function_name": "测功能"}, ensure_ascii=False, indent=2)
        + "\n```\n",
        encoding="utf-8",
    )
    return leaf


def test_l8_reasons_complete() -> None:
    assert reasons.NO_SOURCE_REF in reasons.L8_ALL
    assert len(reasons.L8_ALL) == 15


def test_gate_off_noop(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A1：关闸 ≡ 无映射副作用。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_ENABLED", "0")
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={},
        leaf_dir=leaf,
        path_names={"project_name": "ProjA"},
    )
    assert out.get("skipped") is True
    assert out.get("reason") == reasons.RESOURCE_MAP_DISABLED
    from app.platform.workspace import LEAF_PRIOR_DIRNAME, LEAF_RESOURCE_MAP_DIRNAME

    assert not (leaf / LEAF_PRIOR_DIRNAME / LEAF_RESOURCE_MAP_DIRNAME).exists()


def test_identity_json_form_id(tmp_path: Path) -> None:
    leaf = tmp_path / "leaf"
    leaf.mkdir()
    (leaf / "注册文档.md").write_text(
        '```json\n{"form_id": "BD_OPERATOR"}\n```\n',
        encoding="utf-8",
    )
    assert identity.extract_object_keys({}, leaf) == {"form_id": "BD_OPERATOR"}


def test_no_cross_form_ops(monkeypatch: pytest.MonkeyPatch) -> None:
    """A2：不得串其它对象 ops。"""
    monkeypatch.delenv("ARW_RESOURCE_MAP_ENABLED", raising=False)
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("MissOA", "miss_openapi")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={"id": "n1", "inputs": {"form_id": "OBJ_DEMO"}},
        leaf_dir=leaf,
        path_names={"project_name": "MissOA", "function_name": "测功能"},
    )
    pack_obj = out.get("pack") or {}
    assert pack_obj.get("op_hints") == []
    assert (pack_obj.get("coverage") or {}).get("state") == "S0"


def test_hit_s1_and_meta_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    """A3/A5/A9 语义 + meta 作用域：S1；path 不进 pack；噪声表不进。"""
    monkeypatch.delenv("ARW_RESOURCE_MAP_ENABLED", raising=False)
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("HitS1", "hit_s1")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={"id": "n1", "inputs": {"form_id": "OBJ_DEMO"}},
        leaf_dir=leaf,
        path_names={"project_name": "HitS1", "function_name": "测功能"},
    )
    assert out.get("ok") is True
    pack_obj = out["pack"]
    assert pack_obj["coverage"]["state"] == "S1"
    assert len(pack_obj["op_hints"]) == 2
    assert all("path" not in h for h in pack_obj["op_hints"])
    tables = set(pack_obj["sql_match"]["tables_hit"])
    assert "T_DEMO_OBJ" in tables
    # CI 规范
    assert "t_demo_aux" in tables or "T_DEMO_AUX" in {t.upper() for t in tables}
    assert "T_NOISE_OUTSIDE" not in tables
    assert pack_obj["field_allowlist"]
    assert all(h["source_ref"].get("via") in pack.VIA_OK for h in pack_obj["op_hints"])


def test_meta_scope_excludes_extras() -> None:
    apis = openapi_index.load_apis(_seed_project("MetaScope", "meta_scope"))
    meta = openapi_index.iter_business_meta(apis, "OBJ_DEMO")[0]
    scoped = set(meta_tables.extract_scoped_table_names(meta))
    assert "T_DEMO_OBJ" in scoped
    assert "T_NOISE_OUTSIDE" not in scoped


def test_no_prefix_sql(monkeypatch: pytest.MonkeyPatch) -> None:
    """A4：禁止前缀凑表。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("Pref", "hit_s1")
    assert sql_index.resolve_existing(root, "T_DEMO_") is None
    assert sql_index.resolve_existing(root, "t_demo_obj") == "T_DEMO_OBJ"


def test_no_path_in_pack(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("PathPack", "hit_s1")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={"inputs": {"form_id": "OBJ_DEMO"}},
        leaf_dir=leaf,
        path_names={"project_name": "PathPack"},
    )
    for h in out["pack"]["op_hints"]:
        assert "path" not in h


def test_ensure_never_raises(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """A6。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    leaf = tmp_path / "x"
    leaf.mkdir()
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node=None,  # type: ignore[arg-type]
        leaf_dir=leaf,
        path_names={"project_name": "EmptyP"},
    )
    assert "ok" in out


def test_annotate_no_blocker() -> None:
    """A7。"""
    units = [{"unit_id": "u1", "evidence": {"api_binding": {"path": None}}, "status": "discovered"}]
    allow = [{"name": "FID", "table": "T_DEMO_OBJ"}]
    out = inject.annotate_units_fields(units, allow)
    assert out[0]["evidence"]["api_binding"] == {"path": None}
    assert out[0]["evidence"]["field_notes"]["source"] == "resource_map"
    assert "blocker" not in out[0]


def test_no_required_ui_contract() -> None:
    """A8：本模块无 FastAPI controller 路由注册。"""
    pkg = Path(__file__).resolve().parents[1] / "app" / "features" / "resource_map"
    assert not (pkg / "controller.py").exists()


def test_no_object_key_skip_p1b(monkeypatch: pytest.MonkeyPatch) -> None:
    """A11。"""
    monkeypatch.delenv("ARW_RESOURCE_MAP_AUTOFILL", raising=False)
    root = _seed_project("NoKey", "hit_s1")
    leaf = root / "系统模块" / "m" / "f"
    leaf.mkdir(parents=True, exist_ok=True)
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={"id": "n"},
        leaf_dir=leaf,
        path_names={"project_name": "NoKey"},
    )
    autofill = out.get("autofill") or []
    assert any(s.get("reason") == reasons.NO_OBJECT_KEY for s in autofill if s.get("step") == "P-1b")


def test_no_source_ref_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """A12。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("NoRef", "hit_s1")
    bad = [{"id": "x", "channel": "openapi", "kind": "op_hint", "value": {"op_id": "X", "title": "X"}, "drafted_by": "rules", "status": "proposed"}]
    promoted, _ = promote.promote_proposals(project_root=root, object_keys={"form_id": "OBJ_DEMO"}, proposals=bad)
    assert promoted[0]["status"] == "rejected"
    assert promoted[0]["reason"] == reasons.NO_SOURCE_REF


def test_llm_unverified(monkeypatch: pytest.MonkeyPatch) -> None:
    """A13。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("Llm", "hit_s1")
    props = [
        {
            "id": "llm",
            "channel": "sql_schema",
            "kind": "table",
            "value": {"table_name": "NO_SUCH_TABLE_XYZ"},
            "source_ref": {"channel": "sql_schema", "rel_path": "x", "locator": "llm", "via": "proposer"},
            "drafted_by": "llm",
            "status": "proposed",
        }
    ]
    promoted, _ = promote.promote_proposals(project_root=root, object_keys={"form_id": "OBJ_DEMO"}, proposals=props)
    assert promoted[0]["status"] == "unresolved"
    assert promoted[0]["reason"] == reasons.LLM_UNVERIFIED


def test_m1_merge_keeps_checked() -> None:
    """A14。"""
    r1 = FIXTURES / "m1_merge_keeps_checked"
    patch = [{"op_id": "Save", "title": "保存", "text": "保存"}]
    merged = inject.merge_op_manifest(r1_dir=r1, patch=patch)
    ids = {m["op_id"] for m in merged}
    assert "PRECHECKED" in ids and "Save" in ids
    pre = next(m for m in merged if m["op_id"] == "PRECHECKED")
    assert pre.get("selector") == "css"


def test_fingerprint_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    """A15。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("Fp", "hit_s1")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    node = {"id": "n", "inputs": {"form_id": "OBJ_DEMO"}}
    pn = {"project_name": "Fp", "function_name": "测功能"}
    a = ensure_leaf_resource_map(project_id="p", actor_id="a", node=node, leaf_dir=leaf, path_names=pn)
    b = ensure_leaf_resource_map(project_id="p", actor_id="a", node=node, leaf_dir=leaf, path_names=pn)
    assert b.get("skipped") is True
    assert b.get("reason") == reasons.FINGERPRINT_UNCHANGED
    assert a.get("pack_path") == b.get("pack_path")


def test_empty_warehouse(monkeypatch: pytest.MonkeyPatch) -> None:
    """A16。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = capability_project_dir(project_name="EmptyWh")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={"inputs": {"form_id": "OBJ_DEMO"}},
        leaf_dir=leaf,
        path_names={"project_name": "EmptyWh"},
    )
    assert out.get("ok") is True
    assert (out.get("pack") or {}).get("coverage", {}).get("state") == "S0"


def test_agent_no_default_T_formula(monkeypatch: pytest.MonkeyPatch) -> None:
    """G14：仅 object_key 时不发射 table。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("NoFormula", "miss_openapi")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    props = proposer.run_proposer(
        project_id="p",
        project_root=root,
        leaf_dir=leaf,
        object_keys={"form_id": "OBJ_DEMO"},
        enable_llm=False,
    )
    assert not any(p.get("kind") == "table" for p in props)


def test_source_ref_via_enum(monkeypatch: pytest.MonkeyPatch) -> None:
    """G6。"""
    monkeypatch.setenv("ARW_RESOURCE_MAP_AUTOFILL", "0")
    root = _seed_project("Via", "hit_s1")
    leaf = _leaf_with_register(root, "OBJ_DEMO")
    out = ensure_leaf_resource_map(
        project_id="p",
        actor_id="a",
        node={"inputs": {"form_id": "OBJ_DEMO"}},
        leaf_dir=leaf,
        path_names={"project_name": "Via"},
    )
    for h in out["pack"]["op_hints"]:
        assert h["source_ref"]["via"] in {"auto_fetch", "auto_export", "proposer", "meta"}
    for f in out["pack"]["field_allowlist"]:
        assert f["source_ref"]["via"] in {"auto_fetch", "auto_export", "proposer", "meta"}


def test_autofill_skip_no_template(monkeypatch: pytest.MonkeyPatch) -> None:
    """A10 语义：无模板 skip，不挡。"""
    monkeypatch.delenv("ARW_RESOURCE_MAP_AUTOFILL", raising=False)

    # 让 load_connect_env 读到无 DOC_FETCH 的 env：用 prior_connect 路径依赖 project_id
    # 这里直接测 autofill 模块对空 DOC_FETCH 的行为
    from app.features.resource_map.autofill import run_autofill

    root = _seed_project("NoTpl", "autofill_skip_no_template")

    def _fake_load(_pid: str) -> dict[str, str]:
        return {"BASE_URL": "http://127.0.0.1", "LOGIN_PATHS": "x"}

    monkeypatch.setattr("app.features.projects.prior_connect.load_connect_env", _fake_load)
    steps = run_autofill(
        project_id="p",
        actor_id="a",
        project_root=root,
        object_keys={"form_id": "OBJ_DEMO"},
        enabled=True,
    )
    assert any(s.get("reason") == reasons.NO_META_DOC_FETCH_TEMPLATE for s in steps)


def test_business_meta_match_by_id() -> None:
    root = _seed_project("BmId", "hit_s1")
    apis = openapi_index.load_apis(root)
    assert openapi_index.has_exact_form(apis, "OBJ_DEMO") is True
    assert openapi_index.iter_business_meta(apis, "OBJ_DEMO")
