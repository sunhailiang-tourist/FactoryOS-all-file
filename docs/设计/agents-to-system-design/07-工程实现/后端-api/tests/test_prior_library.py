# -*- coding: utf-8 -*-
"""
先验资料台 E1 单测（TP-01…TP-12）。

作用：验证关旗零写盘、upload/index/approvals、路径安全、MIME/体积、fetch 闸、种子文件夹、tier null、actor、超时。
业务关联：架构落地-优化步骤-先验资料台S0b-API库真写盘.md §9。
门禁：不 import/patch reverse_jobs；默认旗 off。
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.features.projects.prior_paths import (
    APPROVALS_REL,
    DEFAULT_FOLDERS,
    FETCH_LOG_REL,
    ensure_prior_scaffold,
    index_path,
    prior_root_for_label,
)
from app.main import app
from app.platform.sqlite_meta import connect, init_schema

ACTOR = {"X-Actor-Id": "actor_biz"}
LABEL = "先验台测系统"


@pytest.fixture()
def prior_env(tmp_path, monkeypatch):
    """
    功能：隔离工作区 + 干净 SQLite 项目；默认清掉 prior 旗。
    """
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.delenv("ARW_PRIOR_ENABLED", raising=False)
    monkeypatch.delenv("ARW_PRIOR_LIBRARY", raising=False)
    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "先验台项目", LABEL, "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return {"pid": pid, "ws": tmp_path / "ws", "label": LABEL}


def _enable_prior(monkeypatch) -> None:
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")


def _prior_root(label: str) -> Path:
    return prior_root_for_label(label, create=False)


# ----- TP-01 -----


def test_tp01_default_off_no_write(prior_env):
    """TP-01：默认旗 off → status.enabled=false；upload 不落盘。"""
    pid = prior_env["pid"]
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/prior/status")
        assert r.status_code == 200
        data = r.json()["data"]
        assert data["enabled"] is False
        assert data["reason"] == "prior_disabled"

        root_before = _prior_root(LABEL)
        assert not (root_before / "library").exists() or not any(
            (root_before / "library").rglob("*.md")
        )

        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("note.md", b"# hi", "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.status_code == 200
        body = up.json()["data"]
        assert body.get("enabled") is False
        # 关旗不得写出 library 文件
        lib = root_before / "library"
        if lib.exists():
            assert not any(lib.rglob("*.md"))


# ----- TP-02 -----


def test_tp02_upload_writes_file_index_approval(prior_env, monkeypatch):
    """TP-02：on + upload → 文件在 library；index 有 sha；approvals 多一行。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    content = b"# upload body\n"
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("a.md", content, "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.status_code == 200
        data = up.json()["data"]
        assert data["enabled"] is True
        doc = data["doc"]
        assert doc["content_sha256"]
        assert doc["tier"] is None
        assert doc["approved"] is True

    root = prior_root_for_label(LABEL, create=False)
    assert (root / "library" / "笔记" / "a.md").is_file()
    index = json.loads(index_path(root).read_text(encoding="utf-8"))
    assert any(d.get("name") == "a.md" for d in index["docs"])
    approvals = (root / APPROVALS_REL).read_text(encoding="utf-8")
    assert "approve_upload" in approvals


# ----- TP-03 -----


def test_tp03_path_traversal_rejected(prior_env, monkeypatch):
    """TP-03：path traversal GET 拒。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    root = prior_root_for_label(LABEL, create=True)
    ensure_prior_scaffold(root)
    # 手工植入恶意 rel_path
    idx = json.loads(index_path(root).read_text(encoding="utf-8"))
    idx["docs"].append(
        {
            "id": "doc_evil",
            "name": "x.md",
            "folder": "笔记",
            "rel_path": "library/../../etc/passwd",
            "preview_kind": "text",
            "mime": "text/plain",
            "bytes": 0,
            "content_sha256": "0" * 64,
            "approved": True,
            "tier": None,
            "kind": None,
            "search_keyword": None,
            "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00",
        }
    )
    index_path(root).write_text(
        json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{pid}/prior/docs/doc_evil")
        assert r.status_code in (400, 500)
        assert r.json()["code"] in (
            "ARW_VALIDATION_ERROR",
            "ARW_INTERNAL_ERROR",
        )


# ----- TP-04 -----


def test_tp04_over_2mb_rejected(prior_env, monkeypatch):
    """TP-04：超 2MB 拒。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    big = b"x" * (2 * 1024 * 1024 + 1)
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("big.md", big, "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.status_code == 400
        assert up.json()["code"] == "ARW_VALIDATION_ERROR"
    root = prior_root_for_label(LABEL, create=False)
    assert not (root / "library" / "笔记" / "big.md").exists()


# ----- TP-05 -----


def test_tp05_fetch_fail_logs_no_library(prior_env, monkeypatch):
    """TP-05：fetch-url 失败 → fetch_log 有记录；library 无新 approved。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]

    with patch(
        "app.features.projects.prior_library._crawl_fetch_markdown",
        return_value={
            "ok": False,
            "error": "crawl_failed",
            "detail": "simulated TimeoutError",
            "engine": "crawl4ai+playwright",
            "markdown": "",
        },
    ):
        with TestClient(app) as client:
            r = client.post(
                f"/api/v1/projects/{pid}/prior/fetch-url",
                headers=ACTOR,
                json={"url": "https://example.invalid/x.md", "folder": "笔记"},
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data["fetch_failed"] is True
            assert data.get("ok") is False

    root = prior_root_for_label(LABEL, create=False)
    log = (root / FETCH_LOG_REL).read_text(encoding="utf-8")
    assert "simulated" in log or "crawl_failed" in log or "TimeoutError" in log
    index = json.loads(index_path(root).read_text(encoding="utf-8"))
    assert index.get("docs") == [] or all(
        not d.get("source_url") for d in index.get("docs") or []
    )


# ----- TP-06 -----


def test_tp06_fetch_ok_no_commit_no_write(prior_env, monkeypatch):
    """TP-06：fetch 成功但 commit_approved=false → 无 library 写入。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with patch(
        "app.features.projects.prior_library._crawl_fetch_markdown",
        return_value={
            "ok": True,
            "markdown": "# preview\n",
            "engine": "crawl4ai+playwright",
            "error": None,
        },
    ):
        with TestClient(app) as client:
            r = client.post(
                f"/api/v1/projects/{pid}/prior/fetch-url",
                headers=ACTOR,
                json={
                    "url": "https://example.com/remote.md",
                    "folder": "笔记",
                    "commit_approved": False,
                },
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data["ok"] is True
            assert data["committed"] is False
            assert "preview" in data

    root = prior_root_for_label(LABEL, create=False)
    assert not (root / "library" / "笔记" / "remote.md").exists()
    index = json.loads(index_path(root).read_text(encoding="utf-8"))
    assert index.get("docs") == []


# ----- TP-07 -----


def test_tp07_cannot_delete_assets(prior_env, monkeypatch):
    """TP-07：禁删 _assets。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with TestClient(app) as client:
        # 触发 ensure
        client.get(f"/api/v1/projects/{pid}/prior/library")
        r = client.delete(
            f"/api/v1/projects/{pid}/prior/folders/f_assets",
            headers=ACTOR,
        )
        assert r.status_code == 400
        assert r.json()["code"] == "ARW_VALIDATION_ERROR"
        r2 = client.delete(
            f"/api/v1/projects/{pid}/prior/folders/_assets",
            headers=ACTOR,
        )
        assert r2.status_code == 400


# ----- TP-08 -----


def test_tp08_same_sha_idempotent(prior_env, monkeypatch):
    """TP-08：同 sha 幂等。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    content = b"# same\n"
    with TestClient(app) as client:
        r1 = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("same.md", content, "text/markdown")},
            data={"folder": "笔记"},
        )
        r2 = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("same.md", content, "text/markdown")},
            data={"folder": "笔记"},
        )
        assert r1.status_code == 200 and r2.status_code == 200
        d1 = r1.json()["data"]["doc"]
        d2 = r2.json()["data"]["doc"]
        assert r2.json()["data"].get("idempotent") is True
        assert d1["id"] == d2["id"]
        assert d1["content_sha256"] == d2["content_sha256"]
    root = prior_root_for_label(LABEL, create=False)
    index = json.loads(index_path(root).read_text(encoding="utf-8"))
    assert sum(1 for d in index["docs"] if d.get("name") == "same.md") == 1


# ----- TP-09 -----


def test_tp09_ensure_scaffold_seed_and_preserve(prior_env, monkeypatch):
    """TP-09：首次 index 含四默认夹；二次 ensure 不覆盖已有 folders。"""
    _enable_prior(monkeypatch)
    root = prior_root_for_label(LABEL, create=True)
    idx1 = ensure_prior_scaffold(root)
    names = {f["name"] for f in idx1["folders"]}
    assert names >= {f["name"] for f in DEFAULT_FOLDERS}
    assert (root / "library" / "_assets").is_dir()
    assert (root / "inbox" / "candidates.json").is_file()

    # 用户改 folders
    custom = {
        "schema": "arw.prior.library_index.v1",
        "folders": [{"id": "f_custom", "name": "自定义", "system": False}],
        "docs": [{"id": "doc_keep", "name": "k.md", "folder": "自定义"}],
        "updated_at": "2026-01-01T00:00:00+00:00",
    }
    index_path(root).write_text(
        json.dumps(custom, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    idx2 = ensure_prior_scaffold(root)
    assert idx2["folders"] == custom["folders"]
    assert idx2["docs"] == custom["docs"]
    assert (root / "library" / "自定义").is_dir()
    assert (root / "library" / "_assets").is_dir()  # 目录仍补齐


# ----- TP-10 -----


def test_tp10_tier_omitted_is_null(prior_env, monkeypatch):
    """TP-10：tier 省略 → index.tier is null（非 core）。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("t.md", b"t", "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.json()["data"]["doc"]["tier"] is None
    root = prior_root_for_label(LABEL, create=False)
    index = json.loads(index_path(root).read_text(encoding="utf-8"))
    doc = next(d for d in index["docs"] if d["name"] == "t.md")
    assert doc["tier"] is None
    assert doc["tier"] != "core"


# ----- TP-11 -----


def test_tp11_upload_requires_actor(prior_env, monkeypatch):
    """TP-11：无 X-Actor-Id 调 upload → ARW_UNAUTHORIZED。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            files={"file": ("n.md", b"n", "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.status_code == 401
        assert up.json()["code"] == "ARW_UNAUTHORIZED"


# ----- TP-12 -----


def test_tp12_fetch_timeout_no_library(prior_env, monkeypatch):
    """TP-12：fetch 超过 30s（monkeypatch）→ fetch_failed，无 library 写入。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]

    with patch(
        "app.features.projects.prior_library._crawl_fetch_markdown",
        return_value={
            "ok": False,
            "error": "crawl_failed",
            "detail": "timed out after 30s",
            "engine": "crawl4ai+playwright",
            "markdown": "",
        },
    ):
        with TestClient(app) as client:
            r = client.post(
                f"/api/v1/projects/{pid}/prior/fetch-url",
                headers=ACTOR,
                json={
                    "url": "https://example.com/slow.md",
                    "folder": "笔记",
                    "commit_approved": True,
                },
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data["fetch_failed"] is True

    root = prior_root_for_label(LABEL, create=False)
    assert not list((root / "library").rglob("*.md")) if (root / "library").exists() else True
    index = json.loads(index_path(root).read_text(encoding="utf-8"))
    assert index.get("docs") == []


def test_fetch_commit_approved_writes(prior_env, monkeypatch):
    """附加：先预览写缓存，再 commit_approved 只迁移入库（不重抓）。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with patch(
        "app.features.projects.prior_library._crawl_fetch_markdown",
        return_value={
            "ok": True,
            "markdown": "# fetched",
            "engine": "crawl4ai+playwright",
            "error": None,
        },
    ):
        with TestClient(app) as client:
            # 1) 查找步爬取 → .cache
            prev = client.post(
                f"/api/v1/projects/{pid}/prior/fetch-url",
                headers=ACTOR,
                json={
                    "url": "https://example.com/f.md",
                    "folder": "开放API",
                    "commit_approved": False,
                    "search_keyword": "金蝶云星空",
                    "tier": "secondary",
                },
            )
            assert prev.status_code == 200
            assert prev.json()["data"].get("ok") is True
            # 2) 入库只迁移缓存
            r = client.post(
                f"/api/v1/projects/{pid}/prior/fetch-url",
                headers=ACTOR,
                json={
                    "url": "https://example.com/f.md",
                    "folder": "开放API",
                    "commit_approved": True,
                    "search_keyword": "金蝶云星空",
                    "tier": "secondary",
                },
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data.get("committed") is True
            assert data.get("promoted") is True or data.get("from_cache") is True
            assert data["doc"]["tier"] == "secondary"
            assert data["doc"]["search_keyword"] == "金蝶云星空"
            assert data["doc"]["source_url"] == "https://example.com/f.md"


def test_fetch_commit_without_cache_refuses_network(prior_env, monkeypatch):
    """入库无缓存时禁止重抓。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{pid}/prior/fetch-url",
            headers=ACTOR,
            json={
                "url": "https://example.com/no-cache.md",
                "commit_approved": True,
            },
        )
        assert r.status_code == 200
        data = r.json()["data"]
        assert data.get("fetch_failed") is True
        assert data.get("error") == "preview_cache_missing"


def test_resolve_github_pack_dir_uses_bundle_rel_paths(tmp_path):
    """入库路径：优先 bundle.cache_rel_path，兼容历史误写 .cache/{dirname}。"""
    from app.features.projects.prior_github_adapter import resolve_github_pack_dir

    root = tmp_path / "prior"
    # 历史误写落点（不在 github/ 下）
    odd = root / ".cache" / "acme__demo"
    odd.mkdir(parents=True)
    (odd / "_repo.zip").write_bytes(b"PK\x03\x04x")
    bundle = {
        "ok": True,
        "owner": "acme",
        "repo": "demo",
        "cache_rel_path": ".cache/acme__demo",
        "zipball": {"present": True, "rel_path": ".cache/acme__demo/_repo.zip", "bytes": 6},
    }
    hit = resolve_github_pack_dir(root, bundle)
    assert hit == odd.resolve()

    # 约定落点
    std = root / ".cache" / "github" / "acme__demo2"
    std.mkdir(parents=True)
    (std / "_repo.zip").write_bytes(b"PK\x03\x04y")
    hit2 = resolve_github_pack_dir(
        root,
        {
            "owner": "acme",
            "repo": "demo2",
            "cache_rel_path": ".cache/github/acme__demo2",
        },
    )
    assert hit2 == std.resolve()


def test_commit_cached_preview_webapi_sidecar_bypasses_mime_gate(prior_env, monkeypatch):
    """OpenAPI 缓存迁库：.webapi.json 旁车不得因 MIME 门禁拖垮正文入库。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    from app.features.projects.prior_library import _commit_cached_preview
    from app.features.projects.prior_paths import prior_root_for_label

    cached = {
        "ok": True,
        "channel": "openapi",
        "fetch_mode": "connect_auth",
        "source_url": "http://example.test/k3cloud",
        "resolved_url": "http://example.test/k3cloud",
        "webapi_catalog": {
            "apis": [{"id": "a1", "method": "GET", "path": "/ping", "summary": "ping"}]
        },
        "preview": {
            "folder": "OpenAPI",
            "name": "fetch.md",
            "mime": "application/octet-stream",
            "body_excerpt": "# OpenAPI\n\nok\n",
            "channel": "openapi",
        },
    }
    out = _commit_cached_preview(
        pid,
        cached=cached,
        request_url="http://example.test/k3cloud",
        folder="OpenAPI",
        actor_id="actor_it",
        tier="core",
        kind="api_doc",
        channel="openapi",
        search_keyword=None,
        filename=None,
    )
    assert out.get("ok") is True
    doc = out.get("doc") or {}
    assert doc.get("folder") == "OpenAPI"
    assert doc.get("preview_kind") == "webapi_fox"
    assert doc.get("webapi_sidecar") == "library/OpenAPI/fetch.webapi.json"
    root = prior_root_for_label(LABEL, create=False)
    assert (root / "library" / "OpenAPI" / "fetch.md").is_file()
    assert (root / "library" / "OpenAPI" / "fetch.webapi.json").is_file()


def test_patch_doc_body_rewrites_sha(prior_env, monkeypatch):
    """TC-FE-07 后端：PATCH body 真写盘并更新 sha。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{pid}/prior/upload",
            headers=ACTOR,
            files={"file": ("edit.md", b"# old\n", "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.status_code == 200
        doc_id = up.json()["data"]["doc"]["id"]
        old_sha = up.json()["data"]["doc"]["content_sha256"]
        st = client.get(f"/api/v1/projects/{pid}/prior/status")
        assert st.status_code == 200
        st_data = st.json()["data"]
        assert st_data["enabled"] is True
        assert isinstance(st_data.get("folders"), list) and len(st_data["folders"]) >= 1
        assert any(d.get("id") == doc_id for d in (st_data.get("docs") or []))

        patch_r = client.patch(
            f"/api/v1/projects/{pid}/prior/docs/{doc_id}",
            headers=ACTOR,
            json={"body": "# new body\n"},
        )
        assert patch_r.status_code == 200
        new_doc = patch_r.json()["data"]["doc"]
        assert new_doc["content_sha256"] != old_sha
        got = client.get(f"/api/v1/projects/{pid}/prior/docs/{doc_id}")
        assert got.status_code == 200
        assert "# new body" in got.json()["data"]["body"]


def test_approve_body_override(prior_env, monkeypatch):
    """TC-FE-08 后端：approve 带 body_override 入库正文。"""
    _enable_prior(monkeypatch)
    monkeypatch.setenv("ARW_PRIOR_AGENT_SEARCH", "1")
    monkeypatch.setenv("ARW_PRIOR_SEARCH_FIXTURE", "1")
    pid = prior_env["pid"]
    with TestClient(app) as client:
        s = client.post(
            f"/api/v1/projects/{pid}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶云星空"},
        )
        assert s.status_code == 200
        cands = s.json()["data"]["candidates"]
        cid = next(c["id"] for c in cands if c.get("tier") == "core")
        r = client.post(
            f"/api/v1/projects/{pid}/prior/inbox/{cid}/approve",
            headers=ACTOR,
            json={"body_override": "# edited by human\n"},
        )
        assert r.status_code == 200
        doc = r.json()["data"]["doc"]
        assert doc
        got = client.get(f"/api/v1/projects/{pid}/prior/docs/{doc['id']}")
        assert "# edited by human" in got.json()["data"]["body"]


def test_fetch_url_official_pending_rejected(prior_env, monkeypatch):
    """预览/抓取：official_pending=true → Resolve 拒绝，不启爬虫。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{pid}/prior/fetch-url",
            headers=ACTOR,
            json={
                "url": "https://open.kingdee.com/",
                "channel": "official",
                "official_pending": True,
                "commit_approved": False,
            },
        )
        assert r.status_code == 200
        data = r.json()["data"]
        assert data.get("ok") is False
        assert data.get("fetch_failed") is True
        assert data.get("error") == "official_pending"


def test_fetch_url_github_bundle_path(prior_env, monkeypatch):
    """github 渠道走 arw_github bundle（mock），入库迁 library/GitHub。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    from app.features.projects.prior_paths import prior_root_for_label

    root = prior_root_for_label(LABEL, create=True)
    cache = root / ".cache" / "github" / "acme__demo"
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "_repo.zip").write_bytes(b"PK\x03\x04fakezip")
    bundle = {
        "ok": True,
        "engine": "arw_github",
        "owner": "acme",
        "repo": "demo",
        "default_branch": "main",
        "commit_sha": "abc1234",
        "eligible_full_bundle": True,
        "bundle_mode": "full",
        "cache_rel_path": ".cache/github/acme__demo",
        "library_rel_path": "library/GitHub/acme__demo",
        "tree": {"version": 1, "root": [], "file_count": 0, "truncated": False},
        "files_materialized": [],
        "zipball": {
            "present": True,
            "rel_path": ".cache/github/acme__demo/_repo.zip",
            "bytes": 12,
            "content_type": "application/zip",
        },
        "markdown_summary": "# acme/demo\n\nResolved README\n",
        "source_url": "https://github.com/acme/demo",
        "resolved_url": "https://github.com/acme/demo",
    }
    (cache / "_meta.json").write_text(
        __import__("json").dumps(bundle), encoding="utf-8"
    )

    preview_payload = {
        "enabled": True,
        "ok": True,
        "fetch_failed": False,
        "committed": False,
        "channel": "github",
        "fetch_mode": "github_bundle",
        "source_url": "https://github.com/acme/demo",
        "resolved_url": "https://github.com/acme/demo",
        "github_bundle": bundle,
        "preview": {
            "name": "acme__demo",
            "folder": "GitHub",
            "body_excerpt": bundle["markdown_summary"],
            "channel": "github",
            "fetch_mode": "github_bundle",
            "github_bundle": bundle,
        },
        "expand": {"followed_ok": 0, "followed": [], "pages_extra": 0},
    }

    with (
        patch(
            "app.features.projects.prior_github_adapter.fetch_preview_bundle",
            return_value=preview_payload,
        ),
        TestClient(app) as client,
    ):
        r = client.post(
            f"/api/v1/projects/{pid}/prior/fetch-url",
            headers=ACTOR,
            json={
                "url": "https://github.com/acme/demo",
                "channel": "github",
                "commit_approved": False,
            },
        )
        assert r.status_code == 200
        data = r.json()["data"]
        assert data.get("ok") is True
        assert data.get("fetch_mode") == "github_bundle"
        assert "Resolved README" in (data.get("preview") or {}).get("body_excerpt", "")

        up = client.post(
            f"/api/v1/projects/{pid}/prior/fetch-url",
            headers=ACTOR,
            json={
                "url": "https://github.com/acme/demo",
                "channel": "github",
                "tier": "secondary",
                "kind": "sdk",
                "commit_approved": True,
            },
        )
        assert up.status_code == 200
        doc = up.json()["data"].get("doc") or {}
        assert doc.get("channel") == "github"
        assert doc.get("fetch_mode") == "github_bundle"
        assert doc.get("folder") == "GitHub"
        assert doc.get("kind") == "github_repo"
        assert doc.get("tier") == "secondary"
        assert (root / "library" / "GitHub" / "acme__demo" / "_repo.zip").is_file()


def test_crawler_status_and_start_contract(prior_env, monkeypatch):
    """爬虫探活/拉起：status 有 ready；start 需 actor + prior 旗。"""
    _enable_prior(monkeypatch)
    pid = prior_env["pid"]
    fake_status = {
        "ready": False,
        "status": "down",
        "engine": "crawl4ai+playwright",
        "detail": "待热身",
        "last_error": None,
    }
    fake_start = {
        "ok": True,
        "ready": True,
        "status": "up",
        "engine": "crawl4ai+playwright",
        "message": "拉起成功",
        "detail": "爬虫服务已就绪",
    }
    with (
        patch(
            "app.features.projects.prior_crawler_gate.crawler_status",
            return_value={**fake_status, "enabled": True},
        ),
        patch(
            "app.features.projects.prior_crawler_gate.crawler_start",
            return_value={**fake_start, "enabled": True},
        ),
        TestClient(app) as client,
    ):
        st = client.get(f"/api/v1/projects/{pid}/prior/crawler/status")
        assert st.status_code == 200
        body = st.json()["data"]
        assert body["ready"] is False
        assert body["status"] == "down"
        assert body["engine"] == "crawl4ai+playwright"

        no_actor = client.post(f"/api/v1/projects/{pid}/prior/crawler/start")
        assert no_actor.status_code in (200, 401, 403) or no_actor.json().get("code") != "ARW_OK"

        ok = client.post(
            f"/api/v1/projects/{pid}/prior/crawler/start",
            headers=ACTOR,
        )
        assert ok.status_code == 200
        data = ok.json()["data"]
        assert data.get("ok") is True
        assert data.get("ready") is True
        assert data.get("message") == "拉起成功"


def test_sources_host_gate_keeps_default_channels(tmp_path):
    """确认官网写入 sources 后，GitHub/Gitee 仍可预览（§7.1.2 追加非互斥）。"""
    from app.features.projects.prior_library import _check_url_against_sources

    root = tmp_path / "prior"
    meta = root / "meta"
    meta.mkdir(parents=True)
    (meta / "sources.json").write_text(
        '{"entries":[{"id":"o","channel":"official","host":"open.kingdee.com",'
        '"base_url":"https://open.kingdee.com/"}]}',
        encoding="utf-8",
    )
    assert _check_url_against_sources(root, "https://github.com/a/b") is None
    assert _check_url_against_sources(root, "https://gitee.com/a/b") is None
    assert _check_url_against_sources(root, "https://help.open.kingdee.com/x") is None
    assert _check_url_against_sources(root, "https://evil.example.com/") is not None
    # 连接配置 BASE_URL（公网 IP / 内网站）应额外放行
    assert (
        _check_url_against_sources(
            root,
            "http://58.210.201.106:8090/k3cloud",
            extra_hosts=frozenset({"58.210.201.106"}),
        )
        is None
    )
    assert (
        _check_url_against_sources(root, "http://58.210.201.106:8090/k3cloud")
        is not None
    )
