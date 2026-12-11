# -*- coding: utf-8 -*-
"""资料库只读对账：缓存左轴 vs library_index（不写业务链路）。"""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest


@pytest.fixture()
def reconcile_env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")
    from app.platform.sqlite_meta import connect, init_schema

    init_schema()
    pid = str(uuid.uuid4())
    label = "对账测系统"
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "对账测", label, "draft"),
        )
        conn.commit()
    finally:
        conn.close()

    from app.features.projects.prior_paths import prior_root_for_label
    from app.platform.workspace import prior_data_dir

    # 脚手架：用 workspace 建一次（测试夹具），业务 reconcile 本身不 create
    root = prior_data_dir(project_name=label)
    (root / ".cache" / "preview").mkdir(parents=True, exist_ok=True)
    (root / ".cache" / "github").mkdir(parents=True, exist_ok=True)
    (root / "library" / "官网").mkdir(parents=True, exist_ok=True)
    (root / "library" / "GitHub").mkdir(parents=True, exist_ok=True)
    (root / "meta").mkdir(parents=True, exist_ok=True)
    (root / "meta" / "flags.json").write_text(
        json.dumps({"enabled": True, "library": True}, ensure_ascii=False),
        encoding="utf-8",
    )
    return {"pid": pid, "root": prior_root_for_label(label, create=False), "label": label}


def _write_preview(root: Path, *, url: str, channel: str, payload: dict) -> None:
    import hashlib

    raw = f"{channel}|{url.strip().lower().rstrip('/')}"
    key = hashlib.sha256(raw.encode()).hexdigest()[:32]
    doc = {
        "version": 1,
        "url": url,
        "channel": channel,
        "payload": payload,
    }
    path = root / ".cache" / "preview" / f"{key}.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_index(root: Path, docs: list[dict]) -> None:
    idx = {
        "schema": "arw.prior.library_index.v1",
        "folders": [],
        "docs": docs,
    }
    (root / "meta" / "library_index.json").write_text(
        json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_reconcile_alias_dedupe_and_ingested(reconcile_env):
    from app.features.projects import prior_reconcile

    root: Path = reconcile_env["root"]
    pid = reconcile_env["pid"]
    portal = "https://open.example.com/"
    docs_url = "https://help.example.com/"
    payload = {
        "ok": True,
        "channel": "official",
        "fetch_mode": "browser_md",
        "source_url": docs_url,
        "resolved_url": docs_url,
        "preview": {
            "name": "fetch.md",
            "bytes": 100,
            "body_excerpt": "hello",
            "channel": "official",
            "fetch_mode": "browser_md",
        },
    }
    _write_preview(root, url=portal, channel="official", payload=payload)
    _write_preview(root, url=docs_url, channel="official", payload=payload)
    _write_index(
        root,
        [
            {
                "id": "doc_1",
                "name": "fetch.md",
                "folder": "官网",
                "source_url": docs_url,
                "resolved_url": docs_url,
                "channel": "official",
                "fetch_mode": "browser_md",
                "bytes": 100,
            }
        ],
    )

    out = prior_reconcile.reconcile_library(pid)
    assert out["ok"] is True
    assert out["summary"]["cache_count"] == 1
    assert out["summary"]["ingested_count"] == 1
    assert out["summary"]["missing_count"] == 0
    assert out["rows"][0]["verdict"] == "ingested"
    assert out["rows"][0]["cache"]["bytes"] == 100
    assert out["rows"][0]["library"]["present"] is True


def test_reconcile_missing_and_github_zip_bytes(reconcile_env):
    from app.features.projects import prior_reconcile

    root: Path = reconcile_env["root"]
    pid = reconcile_env["pid"]
    owner, repo = "acme", "demo-sdk"
    pack = root / ".cache" / "github" / f"{owner}__{repo}"
    pack.mkdir(parents=True, exist_ok=True)
    zip_path = pack / "_repo.zip"
    zip_path.write_bytes(b"x" * 2048)

    payload = {
        "ok": True,
        "channel": "github",
        "fetch_mode": "github_bundle",
        "source_url": f"https://github.com/{owner}/{repo}",
        "resolved_url": f"https://github.com/{owner}/{repo}",
        "github_bundle": {
            "owner": owner,
            "repo": repo,
            "bundle_mode": "full",
            "zipball": {"bytes": 999, "present": True},
        },
        "preview": {"channel": "github", "fetch_mode": "github_bundle"},
    }
    _write_preview(
        root,
        url=f"https://github.com/{owner}/{repo}",
        channel="github",
        payload=payload,
    )
    _write_index(root, [])

    out = prior_reconcile.reconcile_library(pid)
    assert out["summary"]["cache_count"] == 1
    assert out["summary"]["missing_count"] == 1
    row = out["rows"][0]
    assert row["verdict"] == "missing"
    assert row["library"]["present"] is False
    assert row["cache"]["bytes"] == 2048  # 盘上 zip 优先于 meta 999


def test_reconcile_orphan_github_dir_not_listed(reconcile_env):
    from app.features.projects import prior_reconcile

    root: Path = reconcile_env["root"]
    pid = reconcile_env["pid"]
    orphan = root / ".cache" / "github" / "orphan__only-pack"
    orphan.mkdir(parents=True, exist_ok=True)
    (orphan / "_repo.zip").write_bytes(b"abc")
    _write_index(root, [])

    out = prior_reconcile.reconcile_library(pid)
    assert out["summary"]["cache_count"] == 0
    assert out["rows"] == []


def test_reconcile_no_mkdir_on_missing_preview_dir(reconcile_env, tmp_path):
    """只读：无 preview 目录时不创建。"""
    from app.features.projects import prior_reconcile

    root: Path = reconcile_env["root"]
    pid = reconcile_env["pid"]
    preview = root / ".cache" / "preview"
    if preview.exists():
        for p in preview.glob("*"):
            p.unlink()
        preview.rmdir()
    _write_index(root, [])
    assert not preview.exists()
    out = prior_reconcile.reconcile_library(pid)
    assert out["ok"] is True
    assert not preview.exists()


def test_reconcile_lists_real_rule_and_supplement_files(reconcile_env):
    """垂直追加：仅列出盘上真实存在的规则文档 / 补充资料。"""
    from app.features.projects import prior_reconcile
    from app.platform.workspace import SUPPLEMENT_DOCS_DIRNAME, SYSTEM_RULES_DIRNAME

    root: Path = reconcile_env["root"]
    pid = reconcile_env["pid"]
    project_dir = root.parent
    rules = project_dir / SYSTEM_RULES_DIRNAME
    supp = project_dir / SUPPLEMENT_DOCS_DIRNAME
    rules.mkdir(parents=True, exist_ok=True)
    supp.mkdir(parents=True, exist_ok=True)
    (rules / "规则A.md").write_text("# a\n", encoding="utf-8")
    (supp / "补充B.md").write_text("# b\n", encoding="utf-8")
    _write_index(root, [])

    out = prior_reconcile.reconcile_library(pid)
    assert out["summary"]["rule_docs_count"] == 1
    assert out["summary"]["supplement_docs_count"] == 1
    assert [x["name"] for x in out["rule_docs"]["items"]] == ["规则A.md"]
    assert [x["name"] for x in out["supplement_docs"]["items"]] == ["补充B.md"]
    # 对账 rows 语义未变（无 preview）
    assert out["rows"] == []
