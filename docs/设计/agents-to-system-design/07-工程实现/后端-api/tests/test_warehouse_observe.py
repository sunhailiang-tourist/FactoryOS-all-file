# -*- coding: utf-8 -*-
"""
资料仓库只读通道：先验已入库可观测。

门禁：不改 prior 写语义；只断言 /warehouse/prior-library*。
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.features.projects.prior_paths import (
    ensure_prior_scaffold,
    index_path,
    library_root,
    prior_root_for_label,
)
from app.features.projects.prior_writer import PriorWriter
from app.main import app
from app.platform.sqlite_meta import connect, init_schema

LABEL = "仓观察测系统"
ACTOR = {"X-Actor-Id": "actor_biz"}


@pytest.fixture()
def wh_env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")
    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "仓观察项目", LABEL, "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    root = prior_root_for_label(LABEL, create=True)
    ensure_prior_scaffold(root)
    lib = library_root(root)
    folder = "官网"
    (lib / folder).mkdir(parents=True, exist_ok=True)
    rel = f"{folder}/demo.md"
    (lib / rel).write_text("# 仓可读样例\nhello-warehouse\n", encoding="utf-8")
    writer = PriorWriter(root)
    index = writer.read_index()
    docs = index.get("docs") if isinstance(index.get("docs"), list) else []
    docs.append(
        {
            "id": "doc-wh-demo",
            "name": "demo.md",
            "folder": folder,
            "rel_path": rel,
            "channel": "official",
            "approved": True,
        }
    )
    index["docs"] = docs
    folders = index.get("folders") if isinstance(index.get("folders"), list) else []
    if not any(isinstance(f, dict) and f.get("name") == folder for f in folders):
        folders.append({"id": "fld-official", "name": folder, "system": True})
    index["folders"] = folders
    index_path(root).write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"pid": pid, "root": root}


def test_warehouse_prior_library_list_and_read(wh_env):
    pid = wh_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/prior-library")
        assert r.status_code == 200
        body = r.json()
        assert body["code"] == "ARW_OK"
        data = body["data"]
        assert data["channel"] == "warehouse.prior_library"
        assert data["mode"] == "read_only"
        assert data["enabled"] is True
        assert data["doc_count"] >= 1
        assert any(d.get("id") == "doc-wh-demo" for d in data["docs"])

        d = client.get(f"/api/v1/projects/{pid}/warehouse/prior-library/docs/doc-wh-demo")
        assert d.status_code == 200
        payload = d.json()["data"]
        assert payload["mode"] == "read_only"
        assert "hello-warehouse" in (payload.get("body") or "")


def test_warehouse_rule_and_supplement_readonly(wh_env, tmp_path, monkeypatch):
    """规则/补充走总仓只读通道（不改 prior 写接口）。"""
    from app.platform.workspace import supplement_docs_dir, system_rules_dir

    pid = wh_env["pid"]
    rules = system_rules_dir(project_name=LABEL)
    rules.mkdir(parents=True, exist_ok=True)
    (rules / "仓规则样例.md").write_text("rule-body-ok\n", encoding="utf-8")
    supp = supplement_docs_dir(project_name=LABEL)
    supp.mkdir(parents=True, exist_ok=True)
    (supp / "仓补充样例.md").write_text("supp-body-ok\n", encoding="utf-8")
    nested = supp / "样例文件夹"
    nested.mkdir(parents=True, exist_ok=True)
    (nested / "内层.md").write_text("nested-ok\n", encoding="utf-8")

    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/rule-docs")
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["mode"] == "read_only"
        assert any(i.get("name") == "仓规则样例.md" for i in data["items"])

        c = client.get(
            f"/api/v1/projects/{pid}/warehouse/rule-docs/content",
            params={"name": "仓规则样例.md"},
        )
        assert c.status_code == 200
        assert "rule-body-ok" in (c.json()["data"].get("body") or "")

        s = client.get(f"/api/v1/projects/{pid}/warehouse/supplement-docs")
        assert s.status_code == 200
        items = s.json()["data"]["items"]
        assert any(i.get("name") == "仓补充样例.md" for i in items)
        folder = next(i for i in items if i.get("name") == "样例文件夹")
        assert folder.get("kind") == "dir"
        assert folder.get("rel") == "样例文件夹"

        nested_list = client.get(
            f"/api/v1/projects/{pid}/warehouse/supplement-docs",
            params={"rel": "样例文件夹"},
        )
        assert nested_list.status_code == 200
        nested_items = nested_list.json()["data"]["items"]
        assert any(i.get("name") == "内层.md" and i.get("kind") == "file" for i in nested_items)

        sc = client.get(
            f"/api/v1/projects/{pid}/warehouse/supplement-docs/content",
            params={"name": "仓补充样例.md"},
        )
        assert sc.status_code == 200
        assert "supp-body-ok" in (sc.json()["data"].get("body") or "")

        nested_body = client.get(
            f"/api/v1/projects/{pid}/warehouse/supplement-docs/content",
            params={"name": "样例文件夹/内层.md"},
        )
        assert nested_body.status_code == 200
        assert "nested-ok" in (nested_body.json()["data"].get("body") or "")


def test_warehouse_sql_recognition_two_materials(wh_env):
    """SQL识库默认两份：菜单树 + catalog_phase（只读，不触发抓取）。"""
    from app.platform.workspace import catalog_dir

    pid = wh_env["pid"]
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO map_nodes(
              id, project_id, parent_id, kind, name, path, status, lifecycle,
              closed_loop, candidate_closed_loop, verb, inputs_json, outputs_json,
              confuse_with, gold_samples_json, source_hint, provenance_json, sop_grade
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                "n-fn-1",
                pid,
                None,
                "function",
                "样例功能",
                "样例/功能",
                "draft",
                "draft",
                0,
                1,
                "",
                json.dumps({"form_id": "DEMO_FORM"}, ensure_ascii=False),
                "{}",
                "",
                "[]",
                "sql:T_META_CONSOLEDETAIL",
                "{}",
                "catalog_only",
            ),
        )
        conn.commit()
    finally:
        conn.close()
    cdir = catalog_dir(pid)
    (cdir / "catalog_phase.json").write_text(
        json.dumps({"phase": "catalog_only", "functions": 1}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/sql-recognition")
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["mode"] == "read_only"
        assert data["material_count"] == 2
        ids = {m["id"] for m in data["materials"]}
        assert ids == {"sql_menu_tree", "catalog_phase"}
        assert all(m.get("present") for m in data["materials"])

        tree = client.get(f"/api/v1/projects/{pid}/warehouse/sql-recognition/materials/sql_menu_tree")
        assert tree.status_code == 200
        tbody = tree.json()["data"]["body"]
        assert "DEMO_FORM" in tbody
        assert "样例功能" in tbody

        phase = client.get(
            f"/api/v1/projects/{pid}/warehouse/sql-recognition/materials/catalog_phase"
        )
        assert phase.status_code == 200
        assert "catalog_only" in (phase.json()["data"].get("body") or "")


def test_warehouse_sop_precheck_readonly(wh_env):
    """SOP功能预核：Meta 叶真源 + 汇总壳；不触发 Job。"""
    from app.platform.workspace import catalog_dir

    pid = wh_env["pid"]
    cdir = catalog_dir(pid)
    (cdir / "structure_precheck_report.json").write_text(
        json.dumps(
            {
                "project_id": pid,
                "functions": 10,
                "sop_ready_leaves": 4,
                "blocked_leaves": 6,
                "catalog_phase": "structure_prechecked",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    mod_id = str(uuid.uuid4())
    leaf_id = str(uuid.uuid4())
    structure = {
        "ok": True,
        "reason": "structure_ok",
        "form_id": "DEMO_FORM",
        "main_table": "T_DEMO",
        "mode": "live_sql",
    }
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO map_nodes(
              id, project_id, parent_id, kind, name, path, status, lifecycle,
              closed_loop, candidate_closed_loop, verb, inputs_json, confuse_with,
              source_hint, provenance_json, sop_grade, structure_json
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                mod_id,
                pid,
                None,
                "module",
                "预核样例模块",
                "样例/预核样例模块",
                "draft",
                "draft",
                0,
                0,
                "",
                "{}",
                "",
                "sql:test",
                "{}",
                "catalog_only",
                None,
            ),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(
              id, project_id, parent_id, kind, name, path, status, lifecycle,
              closed_loop, candidate_closed_loop, verb, inputs_json, confuse_with,
              source_hint, provenance_json, sop_grade, structure_json
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                leaf_id,
                pid,
                mod_id,
                "function",
                "预核样例功能",
                "样例/预核样例模块/预核样例功能",
                "draft",
                "draft",
                0,
                0,
                "",
                json.dumps({"form_id": "DEMO_FORM"}, ensure_ascii=False),
                "",
                "sql:test",
                "{}",
                "sop_ready",
                json.dumps(structure, ensure_ascii=False),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/sop-precheck")
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["channel"] == "warehouse.sop_precheck"
        assert data["mode"] == "read_only"
        assert data["empty"] is False
        assert data["mapping"]["leaf_truth"].startswith("meta.map_nodes")
        assert data["summary"].get("sop_ready_leaves") == 1
        assert data["module_total"] >= 1
        assert any(x.get("id") == mod_id for x in data.get("modules") or [])

        mods = client.get(f"/api/v1/projects/{pid}/warehouse/sop-precheck/modules")
        assert mods.status_code == 200
        assert any(x["id"] == mod_id for x in mods.json()["data"]["modules"])

        listed = client.get(
            f"/api/v1/projects/{pid}/warehouse/sop-precheck/leaves",
            params={"grade": "sop_ready", "module_id": mod_id, "limit": 50},
        )
        assert listed.status_code == 200
        page = listed.json()["data"]
        assert page["leaf_total"] == 1
        assert any(x["id"] == leaf_id for x in page["leaves"])

        leaf = client.get(f"/api/v1/projects/{pid}/warehouse/sop-precheck/leaves/{leaf_id}")
        assert leaf.status_code == 200
        payload = leaf.json()["data"]
        assert payload["present"] is True
        assert "T_DEMO" in (payload.get("body") or "")
        assert payload["source"] == "meta.map_nodes.structure_json"

        body = client.get(
            f"/api/v1/projects/{pid}/warehouse/sop-precheck/materials/structure_precheck_report"
        )
        assert body.status_code == 200
        assert "sop_ready_leaves" in (body.json()["data"].get("body") or "")


def test_warehouse_sql_schema_export_independent(wh_env, monkeypatch):
    """完整sql结构：独立导出落盘；不碰 map discover。"""
    from unittest.mock import patch

    from app.platform.workspace import SQL_SCHEMA_DIRNAME, sql_schema_dir

    pid = wh_env["pid"]
    # 标记探针绿
    conn = connect()
    try:
        conn.execute("UPDATE projects SET probe_ok=1 WHERE id=?", (pid,))
        conn.commit()
    finally:
        conn.close()

    fake_tables = [
        {
            "TABLE_CATALOG": "demo",
            "TABLE_SCHEMA": "dbo",
            "TABLE_NAME": "T_DEMO",
            "TABLE_TYPE": "BASE TABLE",
        }
    ]
    fake_cols = [
        {
            "TABLE_SCHEMA": "dbo",
            "TABLE_NAME": "T_DEMO",
            "COLUMN_NAME": "FID",
            "ORDINAL_POSITION": 1,
            "COLUMN_DEFAULT": None,
            "IS_NULLABLE": "NO",
            "DATA_TYPE": "int",
            "CHARACTER_MAXIMUM_LENGTH": None,
            "NUMERIC_PRECISION": 10,
            "NUMERIC_SCALE": 0,
        }
    ]

    def _fake_query(sql, params=None, *, cfg=None, database=None, limit_preview=200):
        s = (sql or "").upper()
        if "TABLE_CONSTRAINTS" in s:
            return []
        if "INFORMATION_SCHEMA.COLUMNS" in s:
            return fake_cols
        if "INFORMATION_SCHEMA.TABLES" in s:
            return fake_tables
        return []

    # patch 使用点（warehouse.sql_schema_export 内绑定），避免误伤其它查询
    with patch(
        "app.features.warehouse.sql_schema_export.db_readonly.query",
        side_effect=_fake_query,
    ):
        with patch(
            "app.features.warehouse.sql_schema_export.projects_service._project_sql_cfg",
            return_value=type("C", (), {"database": "demo"})(),
        ):
            with TestClient(app) as client:
                empty = client.get(f"/api/v1/projects/{pid}/warehouse/sql-schema")
                assert empty.status_code == 200
                assert empty.json()["data"]["empty"] is True

                exp = client.post(
                    f"/api/v1/projects/{pid}/warehouse/sql-schema/export",
                    headers=ACTOR,
                )
                assert exp.status_code == 200, exp.text
                body = exp.json()["data"]
                assert body["ok"] is True
                assert body["table_count"] == 1
                assert body["dir"] == SQL_SCHEMA_DIRNAME

                root = sql_schema_dir(project_name=LABEL)
                assert (root / "manifest.json").is_file()
                assert (root / "tables.json").is_file()
                assert (root / "columns.json").is_file()

                listed = client.get(f"/api/v1/projects/{pid}/warehouse/sql-schema")
                assert listed.json()["data"]["empty"] is False

                content = client.get(
                    f"/api/v1/projects/{pid}/warehouse/sql-schema/content",
                    params={"name": "tables.json"},
                )
                assert content.status_code == 200
                assert "T_DEMO" in (content.json()["data"].get("body") or "")
