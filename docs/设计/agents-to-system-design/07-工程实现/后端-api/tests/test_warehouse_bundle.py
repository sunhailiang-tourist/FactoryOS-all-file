# -*- coding: utf-8 -*-
"""
资料仓库 · 整仓打包导出（独立只读）。

门禁：不改 prior/observe 写语义；覆盖 W2–W5/W7（空仓/有料/层级/密钥排除）。
"""
from __future__ import annotations

import io
import uuid
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


from app.features.projects.prior_paths import (
    ensure_prior_scaffold,
    library_root,
    prior_root_for_label,
)
from app.main import app
from app.platform.sqlite_meta import connect, init_schema
from app.platform.workspace import (
    SQL_SCHEMA_DIRNAME,
    SUPPLEMENT_DOCS_DIRNAME,
    SYSTEM_RULES_DIRNAME,
    capability_project_dir,
    catalog_dir,
)

LABEL = "仓打包测系统"
ACTOR = {"X-Actor-Id": "actor_biz"}


@pytest.fixture()
def empty_env(tmp_path, monkeypatch):
    """空仓：仅建项目脚手架，无实质资料文件。"""
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")
    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "空仓项目", LABEL, "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    root = prior_root_for_label(LABEL, create=True)
    ensure_prior_scaffold(root)
    return {"pid": pid, "root": root, "proj": capability_project_dir(project_name=LABEL)}


@pytest.fixture()
def filled_env(empty_env):
    """有料仓：先验/规则/补充/sql/catalog + 故意放密钥与 R1。"""
    pid = empty_env["pid"]
    root = empty_env["root"]
    proj = empty_env["proj"]

    lib = library_root(root)
    openapi = lib / "OpenAPI"
    openapi.mkdir(parents=True, exist_ok=True)
    (openapi / "fetch.webapi.json").write_text('{"ok":1}', encoding="utf-8")
    assets = lib / "_assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / "noise.bin").write_bytes(b"x")

    # GitHub：盘上残树 + 完整 _repo.zip（模拟仓面物化不全）
    gh = lib / "GitHub" / "demo__fullrepo"
    gh.mkdir(parents=True, exist_ok=True)
    (gh / "_meta.json").write_text('{"owner":"demo","repo":"fullrepo"}', encoding="utf-8")
    (gh / "README.md").write_text("# preview only\n", encoding="utf-8")
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as zf:
        zf.writestr("fullrepo-abc123/README.md", "# full\n")
        zf.writestr("fullrepo-abc123/src/main.py", "print(1)\n")
        zf.writestr("fullrepo-abc123/src/util.py", "X=1\n")
        zf.writestr("fullrepo-abc123/.github/workflows/ci.yml", "name: ci\n")
    (gh / "_repo.zip").write_bytes(inner.getvalue())

    rules = proj / SYSTEM_RULES_DIRNAME
    rules.mkdir(parents=True, exist_ok=True)
    (rules / "01-规范.md").write_text("# 规则\n", encoding="utf-8")

    supp = proj / SUPPLEMENT_DOCS_DIRNAME
    supp.mkdir(parents=True, exist_ok=True)
    (supp / "补充.md").write_text("# 补\n", encoding="utf-8")

    sql = proj / SQL_SCHEMA_DIRNAME
    sql.mkdir(parents=True, exist_ok=True)
    (sql / "tables.json").write_text("[]", encoding="utf-8")

    # 密钥：不得进包
    conn_dir = proj / "连接配置"
    conn_dir.mkdir(parents=True, exist_ok=True)
    (conn_dir / "connect.env").write_text("SECRET=1\n", encoding="utf-8")

    # R1：不得因本功能扫入
    r1 = proj / "系统模块" / "Demo" / "R1"
    r1.mkdir(parents=True, exist_ok=True)
    (r1 / "evidence.json").write_text("{}", encoding="utf-8")

    cdir = catalog_dir(pid)
    cdir.mkdir(parents=True, exist_ok=True)
    (cdir / "catalog_phase.json").write_text('{"phase":"done"}', encoding="utf-8")
    (cdir / "structure_precheck_report.json").write_text('{"ok":true}', encoding="utf-8")
    (cdir / "structure_precheck_progress.json").write_text('{"p":1}', encoding="utf-8")

    # SOP 叶真源（与仓面 observe 同源）
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, kind, name, path, parent_id, status, lifecycle, sop_grade, inputs_json, structure_json)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                "mod-wh-1",
                pid,
                "module",
                "测试模块",
                "/测试模块",
                None,
                "active",
                "draft",
                "catalog_only",
                "{}",
                None,
            ),
        )
        conn.execute(
            """
            INSERT INTO map_nodes(id, project_id, kind, name, path, parent_id, status, lifecycle, sop_grade, inputs_json, structure_json)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                "leaf-wh-1",
                pid,
                "function",
                "测试功能",
                "/测试模块/测试功能",
                "mod-wh-1",
                "active",
                "draft",
                "sop_ready",
                '{"form_id":"BD_TEST"}',
                '{"fields":[{"key":"FBillNo"}]}',
            ),
        )
        conn.commit()
    finally:
        conn.close()

    return empty_env


def test_bundle_status_empty(empty_env):
    pid = empty_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/bundle/status", headers=ACTOR)
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["channel"] == "warehouse.bundle"
        assert data["mode"] == "read_only"
        assert data["has_content"] is False
        assert data["file_count"] == 0


def test_bundle_download_empty_rejects(empty_env):
    pid = empty_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/bundle/download", headers=ACTOR)
        assert r.status_code != 200
        body = r.json()
        assert body["code"] == "ARW_VALIDATION_ERROR"
        assert (body.get("data") or {}).get("reason") == "warehouse_bundle_empty"


def test_bundle_status_has_content(filled_env):
    pid = filled_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/bundle/status", headers=ACTOR)
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["has_content"] is True
        assert data["file_count"] >= 5
        names = {s["name"] for s in data["sections"]}
        assert "先验资料库" in names
        assert "SQL识库" in names


def test_bundle_download_zip_hierarchy(filled_env):
    pid = filled_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/bundle/download", headers=ACTOR)
        assert r.status_code == 200
        assert "application/zip" in (r.headers.get("content-type") or "")
        zf = zipfile.ZipFile(io.BytesIO(r.content))
        names = set(zf.namelist())
        assert "先验资料库/网络材料/OpenAPI/fetch.webapi.json" in names
        assert "先验资料库/规则文档/01-规范.md" in names
        assert "先验资料库/补充资料/补充.md" in names
        assert "SQL识库/完整sql结构/tables.json" in names
        assert "SQL识库/全量功能抓取/catalog_phase.json" in names
        assert "SQL识库/SOP功能预核/structure_precheck_report.json" in names
        assert "SQL识库/SOP功能预核/structure_precheck_progress.json" in names
        assert "SQL识库/SOP功能预核/叶真源/_manifest.json" in names
        assert any(n.startswith("SQL识库/SOP功能预核/叶真源/测试模块/") and n.endswith("leaf-wh-1.json") for n in names)
        # GitHub：完整仓来自 _repo.zip 展开（不是盘上残树）
        assert "先验资料库/网络材料/GitHub/demo__fullrepo/_repo.zip" in names
        assert "先验资料库/网络材料/GitHub/demo__fullrepo/完整仓/src/main.py" in names
        assert "先验资料库/网络材料/GitHub/demo__fullrepo/完整仓/src/util.py" in names
        assert "先验资料库/网络材料/GitHub/demo__fullrepo/完整仓/.github/workflows/ci.yml" in names
        # _assets 跳过
        assert not any("_assets" in n for n in names)


def test_bundle_excludes_secrets(filled_env):
    pid = filled_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/warehouse/bundle/download", headers=ACTOR)
        assert r.status_code == 200
        names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
        joined = "\n".join(names)
        assert "connect.env" not in joined
        assert "连接配置" not in joined
        assert "/R1/" not in joined and not any(p.split("/")[0] == "R1" for p in names)
        assert "evidence.json" not in joined
        assert "resource_map" not in joined
