# -*- coding: utf-8 -*-
"""
先验资料台 · 纯领域库操作（无 FastAPI）。

作用：status / list / get / upload / mkdir / move / delete / fetch_url。
业务关联：蓝图 §4–§7；锁定 §7.1.4 tier · §7.3 MIME 2MB。
上游：controller HTTP。
下游：PriorWriter · prior_paths · prior_config；fetch_url → arw_crawler（Crawl4AI）。
门禁：关旗零写盘；不 import reverse_jobs；不写 tables/；PDF 拒收；禁止 raw HTML 壳当成功正文。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from app.features.projects import prior_config
from app.features.projects.prior_paths import (
    DEFAULT_FOLDERS,
    TABLES_DIRNAME,
    ensure_prior_scaffold,
    flags_json_path,
    is_scaffold_present,
    library_root,
    prior_root_for_label,
    resolve_system_label,
    resolve_under_library,
    sanitize_filename,
    sanitize_folder_name,
)
from app.features.projects.prior_writer import PriorWriter
from app.platform.errors import ArwError

# 蓝图 §4.3 / 锁定 §7.3
MAX_TEXT_BYTES = 2 * 1024 * 1024
ALLOWED_MIME = frozenset({"text/plain", "text/markdown", "text/html"})
FETCH_TIMEOUT_SEC = 30

_EXT_MIME = {
    ".md": "text/markdown",
    ".markdown": "text/markdown",
    ".txt": "text/plain",
    ".html": "text/html",
    ".htm": "text/html",
}
_MIME_PREVIEW = {
    "text/markdown": "markdown",
    "text/plain": "text",
    "text/html": "html",
}
_VALID_TIERS = frozenset({"core", "secondary", "aux"})


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _disabled_payload() -> dict[str, Any]:
    return {
        "enabled": False,
        "reason": "prior_disabled",
        "docs": [],
        "folders": [],
    }


def _flags_path_for(project_id: str) -> Path | None:
    """拼 flags 路径；关旗时不 create。"""
    try:
        label = resolve_system_label(project_id)
    except ArwError:
        return None
    root = prior_root_for_label(label, create=False)
    return flags_json_path(root)


def _ctx(project_id: str, *, write: bool) -> tuple[Path, PriorWriter, dict[str, Any]]:
    """
    功能：旗校验 + ensure（仅 write/启用读）+ 返回 root/writer/index。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        raise ArwError("ARW_GATE_BLOCKED", "prior_disabled")
    label = resolve_system_label(project_id)
    root = prior_root_for_label(label, create=True)
    ensure_prior_scaffold(root)
    writer = PriorWriter(root)
    with writer.locked():
        index = writer.read_index()
    return root, writer, index


def status(project_id: str) -> dict[str, Any]:
    """
    功能：返回旗解析结果与是否已 scaffold。
    业务含义：关旗不 ensure、不写盘。
    """
    flags_path = _flags_path_for(project_id)
    enabled = prior_config.library_api_enabled(flags_path=flags_path)
    label = resolve_system_label(project_id)
    root = prior_root_for_label(label, create=False)
    scaffolded = is_scaffold_present(root)
    agent_search = prior_config.is_prior_agent_search_enabled(flags_path=flags_path)
    if not enabled:
        out = _disabled_payload()
        out["scaffolded"] = scaffolded
        out["prior_root"] = str(root)
        out["agent_search"] = False
        return out
    # 旗 on：ensure 后读 index 元数据（不含大 body）
    root = prior_root_for_label(label, create=True)
    ensure_prior_scaffold(root)
    writer = PriorWriter(root)
    try:
        index = writer.read_index()
    except ArwError:
        index = {}
    folders = index.get("folders") if isinstance(index.get("folders"), list) else []
    docs = index.get("docs") if isinstance(index.get("docs"), list) else []
    return {
        "enabled": True,
        "reason": None,
        "scaffolded": True,
        "prior_root": str(root),
        "agent_search": agent_search,
        "folders": folders,
        "docs": docs,
    }


def list_library(project_id: str) -> dict[str, Any]:
    """
    功能：folders + docs 来自 index。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    _root, writer, index = _ctx(project_id, write=False)
    folders = index.get("folders") if isinstance(index.get("folders"), list) else []
    docs = index.get("docs") if isinstance(index.get("docs"), list) else []
    return {
        "enabled": True,
        "folders": folders,
        "docs": docs,
        "schema": index.get("schema"),
    }


def get_doc(project_id: str, doc_id: str) -> dict[str, Any]:
    """
    功能：元数据 + body 文本；path 安全校验。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    root, writer, index = _ctx(project_id, write=False)
    doc = _find_doc(index, doc_id)
    if not doc:
        raise ArwError("ARW_NOT_FOUND", f"doc 不存在: {doc_id}")
    lib = library_root(root)
    path = resolve_under_library(lib, str(doc.get("rel_path") or ""))
    body = ""
    if path.is_file():
        raw = path.read_bytes()
        body = raw.decode("utf-8", errors="replace")
    return {
        "enabled": True,
        "doc": doc,
        "body": body,
    }


def upload(
    project_id: str,
    *,
    filename: str,
    content: bytes,
    folder: str,
    actor_id: str,
    mime: str | None = None,
    tier: str | None = None,
    kind: str | None = None,
    search_keyword: str | None = None,
) -> dict[str, Any]:
    """
    功能：人发起上传 → 视为已批准写入 library + index + approvals。
    业务含义：upload ≠ Agent 直写；tier 省略保持 null。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()

    safe_name = sanitize_filename(filename)
    if not safe_name:
        raise ArwError("ARW_VALIDATION_ERROR", "无效文件名")
    folder_name = sanitize_folder_name(folder) or "笔记"
    if folder_name == "_assets":
        raise ArwError("ARW_VALIDATION_ERROR", "禁止向 _assets 上传业务文件")

    mime_n = _normalize_mime(mime, safe_name)
    if mime_n not in ALLOWED_MIME:
        raise ArwError("ARW_VALIDATION_ERROR", f"E1 拒收 MIME: {mime_n}")
    if len(content) > MAX_TEXT_BYTES:
        raise ArwError("ARW_VALIDATION_ERROR", f"超过 2MB 上限: {len(content)}")

    tier_v = _normalize_tier(tier)
    sha = hashlib.sha256(content).hexdigest()

    root, writer, index = _ctx(project_id, write=True)
    lib = library_root(root)

    with writer.locked():
        index = writer.read_index()
        _ensure_folder_in_index(index, folder_name)
        # 幂等：同 folder+name+sha → 返回已有
        for d in index.get("docs") or []:
            if not isinstance(d, dict):
                continue
            if (
                d.get("folder") == folder_name
                and d.get("name") == safe_name
                and d.get("content_sha256") == sha
            ):
                return {"enabled": True, "doc": d, "idempotent": True}

        dest = lib / folder_name / safe_name
        writer.write_bytes_atomic(dest, content)
        now = _utc_now_iso()
        doc = {
            "id": f"doc_{uuid.uuid4().hex[:12]}",
            "name": safe_name,
            "folder": folder_name,
            "rel_path": f"library/{folder_name}/{safe_name}",
            "source_url": None,
            "preview_kind": _MIME_PREVIEW.get(mime_n, "text"),
            "mime": mime_n,
            "bytes": len(content),
            "content_sha256": sha,
            "approved": True,
            "tier": tier_v,
            "kind": kind,
            "search_keyword": search_keyword,
            "created_at": now,
            "updated_at": now,
        }
        docs = list(index.get("docs") or [])
        # 同名覆盖：替换条目并覆盖文件（已写）
        docs = [
            d
            for d in docs
            if not (
                isinstance(d, dict)
                and d.get("folder") == folder_name
                and d.get("name") == safe_name
            )
        ]
        docs.append(doc)
        index["docs"] = docs
        writer.write_index(index)
        writer.append_approval(
            {
                "action": "approve_upload",
                "doc_id": doc["id"],
                "actor_id": actor_id,
                "folder": folder_name,
                "name": safe_name,
                "content_sha256": sha,
                "search_keyword": search_keyword,
            }
        )
    return {"enabled": True, "doc": doc, "idempotent": False}


def create_folder(project_id: str, *, name: str, actor_id: str) -> dict[str, Any]:
    """
    功能：新建资料夹；禁名 _assets。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    folder_name = sanitize_folder_name(name)
    if not folder_name:
        raise ArwError("ARW_VALIDATION_ERROR", "无效文件夹名")
    if folder_name == "_assets":
        raise ArwError("ARW_VALIDATION_ERROR", "禁止创建或覆盖 _assets")

    root, writer, _ = _ctx(project_id, write=True)
    lib = library_root(root)
    with writer.locked():
        index = writer.read_index()
        existing = {
            str(f.get("name"))
            for f in (index.get("folders") or [])
            if isinstance(f, dict)
        }
        if folder_name in existing:
            raise ArwError("ARW_CONFLICT", f"文件夹已存在: {folder_name}")
        (lib / folder_name).mkdir(parents=True, exist_ok=True)
        folders = list(index.get("folders") or [])
        folders.append(
            {
                "id": f"f_{uuid.uuid4().hex[:8]}",
                "name": folder_name,
                "system": False,
            }
        )
        index["folders"] = folders
        writer.write_index(index)
        writer.append_approval(
            {
                "action": "mkdir",
                "folder": folder_name,
                "actor_id": actor_id,
            }
        )
    return {"enabled": True, "folder": folder_name, "folders": index["folders"]}


def patch_doc(
    project_id: str,
    doc_id: str,
    *,
    actor_id: str,
    name: str | None = None,
    folder: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    """
    功能：改名 / 改 folder（拖拽）/ 可选写正文 body（UTF-8 文本）。
    业务含义：body 省略 ≡ 旧行为；提供则重算 sha 并原子写盘。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    if name is None and folder is None and body is None:
        raise ArwError("ARW_VALIDATION_ERROR", "须提供 name 或 folder 或 body")

    root, writer, _ = _ctx(project_id, write=True)
    lib = library_root(root)
    body_bytes: bytes | None = None
    if body is not None:
        body_bytes = body.encode("utf-8")
        if len(body_bytes) > MAX_TEXT_BYTES:
            raise ArwError("ARW_VALIDATION_ERROR", f"超过 2MB 上限: {len(body_bytes)}")
    with writer.locked():
        index = writer.read_index()
        doc = _find_doc(index, doc_id)
        if not doc:
            raise ArwError("ARW_NOT_FOUND", f"doc 不存在: {doc_id}")
        old_path = resolve_under_library(lib, str(doc.get("rel_path") or ""))
        new_name = sanitize_filename(name) if name is not None else str(doc.get("name"))
        new_folder = (
            sanitize_folder_name(folder) if folder is not None else str(doc.get("folder"))
        )
        if not new_name or not new_folder:
            raise ArwError("ARW_VALIDATION_ERROR", "无效 name/folder")
        if new_folder == "_assets":
            raise ArwError("ARW_VALIDATION_ERROR", "禁止移入 _assets")
        _ensure_folder_in_index(index, new_folder)
        new_path = lib / new_folder / new_name
        new_path.parent.mkdir(parents=True, exist_ok=True)
        if body_bytes is not None:
            writer.write_bytes_atomic(new_path, body_bytes)
            if old_path.is_file() and old_path.resolve() != new_path.resolve():
                try:
                    old_path.unlink()
                except OSError:
                    pass
            doc["content_sha256"] = hashlib.sha256(body_bytes).hexdigest()
            doc["size"] = len(body_bytes)
        elif old_path.is_file():
            if old_path.resolve() != new_path.resolve():
                old_path.replace(new_path)
        doc["name"] = new_name
        doc["folder"] = new_folder
        doc["rel_path"] = f"library/{new_folder}/{new_name}"
        doc["updated_at"] = _utc_now_iso()
        writer.write_index(index)
        action = "patch_doc_body" if body_bytes is not None else "patch_doc"
        writer.append_approval(
            {
                "action": action,
                "doc_id": doc_id,
                "actor_id": actor_id,
                "name": new_name,
                "folder": new_folder,
                "content_sha256": doc.get("content_sha256"),
            }
        )
    return {"enabled": True, "doc": doc}


def delete_doc(
    project_id: str,
    doc_id: str,
    *,
    actor_id: str,
    confirm_source_missing: bool = False,
) -> dict[str, Any]:
    """
    功能：删文件 + index 条目；若被三表 source_ref 引用则 source_missing 警告。
    业务含义：有引用且未确认 → 不删，仅警告；确认后仍可删（不静默改 CT/R5）。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    root, writer, _ = _ctx(project_id, write=True)
    refs = _find_source_refs(root, doc_id)
    if refs and not confirm_source_missing:
        return {
            "enabled": True,
            "deleted": False,
            "source_missing": True,
            "warning": "source_missing",
            "refs": refs[:20],
            "doc_id": doc_id,
        }
    lib = library_root(root)
    with writer.locked():
        index = writer.read_index()
        doc = _find_doc(index, doc_id)
        if not doc:
            raise ArwError("ARW_NOT_FOUND", f"doc 不存在: {doc_id}")
        path = resolve_under_library(lib, str(doc.get("rel_path") or ""))
        if path.is_file():
            path.unlink()
        elif path.is_dir():
            import shutil

            shutil.rmtree(path, ignore_errors=True)
        index["docs"] = [
            d
            for d in (index.get("docs") or [])
            if not (isinstance(d, dict) and d.get("id") == doc_id)
        ]
        writer.write_index(index)
        writer.append_approval(
            {
                "action": "delete_doc",
                "doc_id": doc_id,
                "actor_id": actor_id,
                "source_missing": bool(refs),
                "refs_count": len(refs),
            }
        )
    return {
        "enabled": True,
        "deleted": doc_id,
        "source_missing": bool(refs),
        "refs": refs[:20] if refs else [],
    }


def clear_library_for_reingest(
    project_id: str,
    *,
    actor_id: str,
    confirm: bool = False,
) -> dict[str, Any]:
    """
    功能：清空本项目 library 全部已入库文档，并把 inbox 已批候选改回 pending，供按勾选重新入库。
    业务含义：查找步「确认重新入库」；不碰系统规则文档 / 连接配置 / preview-cache。
    """
    import shutil

    from app.features.projects.prior_paths import CANDIDATES_REL

    if not confirm:
        raise ArwError("ARW_VALIDATION_ERROR", "清空重入须 confirm=true")
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    root, writer, _ = _ctx(project_id, write=True)
    lib = library_root(root)
    deleted: list[str] = []
    with writer.locked():
        index = writer.read_index()
        docs = [d for d in (index.get("docs") or []) if isinstance(d, dict)]
        for doc in docs:
            doc_id = str(doc.get("id") or "")
            if doc_id:
                deleted.append(doc_id)
        # 1:1 清空：整夹抹掉内容（含 GitHub 仓目录），保留夹名骨架；禁碰 _assets
        if lib.is_dir():
            for child in list(lib.iterdir()):
                if child.name.startswith(".") or child.name == "_assets":
                    continue
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                    child.mkdir(parents=True, exist_ok=True)
                elif child.is_file():
                    try:
                        child.unlink()
                    except OSError:
                        pass
        index["docs"] = []
        writer.write_index(index)
        cand_path = root / CANDIDATES_REL
        cands: list[Any] = []
        if cand_path.is_file():
            try:
                raw = json.loads(cand_path.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    cands = raw
            except (OSError, json.JSONDecodeError):
                cands = []
        reset_ids: list[str] = []
        for c in cands:
            if not isinstance(c, dict):
                continue
            if str(c.get("status") or "") != "approved":
                continue
            c["status"] = "pending"
            c.pop("approved_at", None)
            c.pop("approved_by", None)
            c.pop("doc_id", None)
            reset_ids.append(str(c.get("id") or ""))
        cand_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = cand_path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(cands, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        tmp.replace(cand_path)
        writer.append_approval(
            {
                "action": "clear_library_for_reingest",
                "actor_id": actor_id,
                "deleted_docs": len(deleted),
                "reset_candidates": len(reset_ids),
            }
        )
    return {
        "enabled": True,
        "ok": True,
        "deleted_docs": deleted,
        "reset_candidates": reset_ids,
    }


def delete_folder(
    project_id: str,
    folder_id: str,
    *,
    actor_id: str,
    confirm_non_empty: bool = False,
) -> dict[str, Any]:
    """
    功能：删资料夹；禁删 _assets；非空须 confirm_non_empty。
    """
    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()
    root, writer, _ = _ctx(project_id, write=True)
    lib = library_root(root)
    with writer.locked():
        index = writer.read_index()
        folder = None
        for f in index.get("folders") or []:
            if isinstance(f, dict) and (
                f.get("id") == folder_id or f.get("name") == folder_id
            ):
                folder = f
                break
        if not folder:
            raise ArwError("ARW_NOT_FOUND", f"folder 不存在: {folder_id}")
        name = str(folder.get("name") or "")
        if name == "_assets" or folder.get("system"):
            raise ArwError("ARW_VALIDATION_ERROR", "禁止删除系统夹 _assets")
        docs_in = [
            d
            for d in (index.get("docs") or [])
            if isinstance(d, dict) and d.get("folder") == name
        ]
        if docs_in and not confirm_non_empty:
            raise ArwError(
                "ARW_CONFLICT",
                "文件夹非空，须 confirm_non_empty=true",
                data={"doc_count": len(docs_in)},
            )
        # 删文件
        for d in docs_in:
            try:
                p = resolve_under_library(lib, str(d.get("rel_path") or ""))
                if p.is_file():
                    p.unlink()
            except ArwError:
                continue
        folder_path = lib / name
        if folder_path.is_dir():
            # 仅删空或残留
            for child in folder_path.rglob("*"):
                if child.is_file():
                    child.unlink()
            try:
                folder_path.rmdir()
            except OSError:
                pass
        index["docs"] = [
            d
            for d in (index.get("docs") or [])
            if not (isinstance(d, dict) and d.get("folder") == name)
        ]
        index["folders"] = [
            f
            for f in (index.get("folders") or [])
            if not (isinstance(f, dict) and f.get("id") == folder.get("id"))
        ]
        writer.write_index(index)
        writer.append_approval(
            {
                "action": "delete_folder",
                "folder_id": folder.get("id"),
                "folder": name,
                "actor_id": actor_id,
            }
        )
    return {"enabled": True, "deleted_folder": name}


def fetch_url(
    project_id: str,
    *,
    url: str,
    folder: str = "笔记",
    actor_id: str,
    tier: str | None = None,
    kind: str | None = None,
    channel: str | None = None,
    official_pending: bool = False,
    search_keyword: str | None = None,
    commit_approved: bool = False,
    filename: str | None = None,
    timeout_sec: float | None = None,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """
    功能：S0c 拉取 URL；失败只记 fetch_log；成功默认预览，commit_approved 才入库。
    业务含义：查找步=核对并写 .cache；入库=只迁移缓存进 library，禁止再联网重抓。
    force_refresh=True 仅「重新爬取」预览；批准入库永不 force 重抓。
    """
    from app.features.projects import prior_fetch_plan
    from app.features.projects import prior_preview_cache

    flags_path = _flags_path_for(project_id)
    if not prior_config.library_api_enabled(flags_path=flags_path):
        return _disabled_payload()

    request_url = str(url or "").strip()
    url_s = request_url
    if not re.match(r"^https?://", url_s, re.I):
        raise ArwError("ARW_VALIDATION_ERROR", "url 须为 http(s)")

    root, writer, _ = _ctx(project_id, write=True)
    from app.features.projects import prior_connect
    from app.features.projects import connect_auth_fetch

    connect_env = prior_connect.load_connect_env(project_id)
    # 门户根页 → sources.docs_url（避免只抓导航 chrome）
    url_s = _prefer_docs_url(root, url_s)
    aliases = [url_s] if url_s != request_url else []

    # 未强制刷新：读预览缓存。入库=迁移缓存；预览=直接回填。
    if not force_refresh:
        cached = prior_preview_cache.load_preview_cache(
            project_id,
            url=request_url,
            channel=channel,
            alias_urls=aliases,
        )
        if cached:
            if commit_approved:
                return _commit_cached_preview(
                    project_id,
                    cached=cached,
                    request_url=request_url,
                    folder=folder,
                    actor_id=actor_id,
                    tier=tier,
                    kind=kind,
                    channel=channel,
                    search_keyword=search_keyword,
                    filename=filename,
                )
            return cached

    # 批准入库且无缓存：禁止联网补抓（须先在查找步爬取核对）
    if commit_approved and not force_refresh:
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": "preview_cache_missing",
            "detail": "无已核对预览缓存。请先在查找步对该条点「爬取数据」核对后再入库（入库只迁移缓存，不重抓）。",
            "source_url": request_url,
            "channel": channel,
        }

    # §7.1.5：sources.entries 非空时校验 host；连接配置 BASE_URL host 额外放行
    host_err = _check_url_against_sources(
        root,
        url_s,
        extra_hosts=_connect_env_hosts(connect_env),
    )
    if host_err:
        with writer.locked():
            writer.append_fetch_log(
                {
                    "url": url_s,
                    "ok": False,
                    "error": "host_not_in_sources",
                    "detail": host_err,
                    "actor_id": actor_id,
                }
            )
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": "host_not_in_sources",
            "detail": host_err,
        }

    plan = prior_fetch_plan.resolve_fetch_plan(
        url=url_s,
        channel=channel,
        tier=tier,
        kind=kind,
        search_keyword=search_keyword,
        official_pending=bool(official_pending),
    )
    if not plan.ok:
        with writer.locked():
            writer.append_fetch_log(
                {
                    "url": url_s,
                    "ok": False,
                    "error": plan.error or "resolve_failed",
                    "detail": plan.detail,
                    "channel": plan.channel,
                    "fetch_mode": plan.fetch_mode,
                    "actor_id": actor_id,
                }
            )
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": plan.error or "resolve_failed",
            "detail": plan.detail,
            "channel": plan.channel,
            "fetch_mode": plan.fetch_mode,
            "source_url": plan.source_url,
            "resolved_url": plan.resolved_url,
        }

    # 未显式传 folder 或仍是默认「笔记」时，用渠道映射（与界面 Tab 同名）
    folder_eff = folder
    if not folder or folder == "笔记":
        folder_eff = plan.folder or folder or "官网"

    # GitHub 仓资产：独立模块委托（不伤其它 channel；禁用下方 expand）
    ch_eff = str(plan.channel or channel or "").strip().lower()
    if ch_eff == "github":
        from app.features.projects import prior_github_adapter

        preview_res = prior_github_adapter.fetch_preview_bundle(
            project_id,
            url=url_s,
            kind=kind,
            official_pending=bool(official_pending),
            actor_id=actor_id,
            force_refresh=bool(force_refresh),
        )
        if not preview_res.get("ok"):
            return preview_res
        if commit_approved:
            bundle = preview_res.get("github_bundle") or {}
            committed = prior_github_adapter.commit_github_bundle(
                project_id,
                bundle=bundle if isinstance(bundle, dict) else {},
                actor_id=actor_id,
                tier=tier,
                search_keyword=search_keyword,
            )
            committed["source_url"] = plan.source_url
            committed["resolved_url"] = plan.resolved_url or committed.get("resolved_url")
            committed["channel"] = "github"
            committed["fetch_mode"] = "github_bundle"
            return committed
        prior_preview_cache.save_preview_cache(
            project_id,
            url=request_url,
            channel="github",
            payload=preview_res,
            alias_urls=[url_s] if url_s != request_url else None,
        )
        return preview_res

    timeout = FETCH_TIMEOUT_SEC if timeout_sec is None else float(timeout_sec)
    # 双轨：needs_connect_auth → 连接配置轨；否则公开轨（G2/G3）
    auth_target = str(plan.resolved_url or url_s)
    use_auth = prior_connect.needs_connect_auth(
        auth_target, connect_env
    ) or prior_connect.needs_connect_auth(url_s, connect_env)
    if use_auth:
        if not connect_env:
            return {
                "enabled": True,
                "ok": False,
                "fetch_failed": True,
                "error": "connect_env_missing",
                "detail": "目标需登录：请先在「连接配置」上传项目 connect.env",
                "channel": plan.channel,
                "fetch_mode": "webapi_auth",
                "source_url": plan.source_url,
                "resolved_url": plan.resolved_url,
            }
        crawled = connect_auth_fetch.fetch_authenticated_markdown(
            auth_target,
            env=connect_env,
            timeout_sec=max(timeout, 45.0),
        )
        if crawled.get("ok"):
            crawled["fetch_mode"] = "webapi_auth"
    else:
        crawled = _execute_fetch_plan(
            plan, timeout_sec=timeout, search_keyword=search_keyword
        )
    fetch_mode_eff = str(crawled.get("fetch_mode") or plan.fetch_mode)
    if not crawled.get("ok"):
        err = str(crawled.get("error") or "crawl_failed")
        detail = str(crawled.get("detail") or "")[:300]
        # G3a/B9：公开轨失败时提示可能需连接配置（不改判定、不伪造 connect_env_missing）
        if not use_auth:
            hint = "若目标需登录，请在「连接配置」上传 connect.env 后再爬"
            if hint not in detail:
                detail = f"{detail}；{hint}" if detail else hint
        with writer.locked():
            writer.append_fetch_log(
                {
                    "url": url_s,
                    "resolved_url": plan.resolved_url,
                    "ok": False,
                    "error": err,
                    "detail": detail,
                    "engine": crawled.get("engine") or plan.fetch_mode,
                    "channel": plan.channel,
                    "fetch_mode": fetch_mode_eff,
                    "actor_id": actor_id,
                }
            )
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": err,
            "detail": detail[:500],
            "channel": plan.channel,
            "fetch_mode": fetch_mode_eff,
            "source_url": plan.source_url,
            "resolved_url": plan.resolved_url,
        }

    preview_text = str(crawled.get("markdown") or "")
    expand_meta: dict[str, Any] = {"followed_ok": 0, "followed": [], "pages_extra": 0}
    # 有价值外链应取尽取（单层扩抓，不再递归）
    try:
        from app.features.projects import prior_expand

        def _fetch_one(
            follow_url: str,
            *,
            timeout_sec: float = 45.0,
            search_keyword: str | None = None,
        ) -> dict[str, Any]:
            sub = prior_fetch_plan.resolve_fetch_plan(
                url=follow_url,
                channel=None,
                search_keyword=search_keyword,
                official_pending=False,
            )
            if not sub.ok:
                return {
                    "ok": False,
                    "error": sub.error or "resolve_failed",
                    "detail": sub.detail,
                    "markdown": "",
                }
            return _execute_fetch_plan(
                sub,
                timeout_sec=timeout_sec,
                search_keyword=search_keyword,
            )

        expanded = prior_expand.expand_valuable_documents(
            preview_text,
            seed_url=str(plan.resolved_url or url_s),
            fetch_one=_fetch_one,
            search_keyword=search_keyword,
            timeout_sec=max(timeout, 45.0),
        )
        preview_text = str(expanded.get("markdown") or preview_text)
        expand_meta = {
            "followed_ok": int(expanded.get("followed_ok") or 0),
            "followed": list(expanded.get("followed") or [])[:20],
            "pages_extra": int(expanded.get("pages_extra") or 0),
        }
    except Exception as exc:  # noqa: BLE001
        expand_meta["detail"] = str(exc)[:200]

    content = preview_text.encode("utf-8")
    mime_n = "text/markdown"
    final_name = sanitize_filename(filename) or "fetch.md"
    folder = folder_eff
    if len(content) > MAX_TEXT_BYTES:
        with writer.locked():
            writer.append_fetch_log(
                {
                    "url": url_s,
                    "ok": False,
                    "error": "too_large",
                    "bytes": len(content),
                    "actor_id": actor_id,
                }
            )
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": "too_large",
            "bytes": len(content),
        }

    sha = hashlib.sha256(content).hexdigest()
    safe_name = sanitize_filename(filename or final_name) or f"fetch_{sha[:8]}.md"
    if not safe_name.lower().endswith((".md", ".markdown", ".txt")):
        safe_name = f"{safe_name}.md"
    folder_name = sanitize_folder_name(folder) or "笔记"

    with writer.locked():
        writer.append_fetch_log(
            {
                "url": url_s,
                "ok": True,
                "bytes": len(content),
                "mime": mime_n,
                "content_sha256": sha,
                "commit_approved": bool(commit_approved),
                "actor_id": actor_id,
                "search_keyword": search_keyword,
                "channel": plan.channel,
                "fetch_mode": fetch_mode_eff,
                "resolved_url": plan.resolved_url,
                "expand_followed_ok": expand_meta.get("followed_ok"),
            }
        )

    if not commit_approved:
        from app.features.projects.prior_expand import PREVIEW_BODY_CHARS

        catalog = crawled.get("webapi_catalog")
        if not (isinstance(catalog, dict) and catalog.get("apis")):
            catalog = _webapi_catalog_from_text(
                str(crawled.get("markdown") or preview_text or ""),
                source=str(plan.resolved_url or url_s),
            )
        has_fox = isinstance(catalog, dict) and bool(catalog.get("apis"))
        # G3a：公开轨薄正文也附上传连接配置提示（判定不变）
        body_out = preview_text[:PREVIEW_BODY_CHARS]
        if (
            not use_auth
            and len(preview_text.strip()) < 120
            and "连接配置" not in preview_text
        ):
            body_out = (
                preview_text
                + "\n\n> 提示：正文偏少。若目标需登录，请在「连接配置」上传 connect.env 后再爬。\n"
            )[:PREVIEW_BODY_CHARS]
        preview_payload: dict[str, Any] = {
            "name": safe_name,
            "folder": folder_name,
            "mime": mime_n,
            "preview_kind": (
                "webapi_fox" if has_fox else _MIME_PREVIEW.get(mime_n, "text")
            ),
            "bytes": len(content),
            "content_sha256": sha,
            "body_excerpt": body_out,
            "source_url": url_s,
            "resolved_url": plan.resolved_url,
            "channel": plan.channel,
            "fetch_mode": fetch_mode_eff,
            "tier": _normalize_tier(tier),
            "search_keyword": search_keyword,
            "expand_followed_ok": expand_meta.get("followed_ok"),
        }
        if has_fox:
            preview_payload["webapi_catalog"] = catalog
        out = {
            "enabled": True,
            "ok": True,
            "fetch_failed": False,
            "committed": False,
            "channel": plan.channel,
            "fetch_mode": fetch_mode_eff,
            "source_url": plan.source_url,
            "resolved_url": plan.resolved_url,
            "expand": expand_meta,
            "webapi_catalog": catalog if has_fox else None,
            "preview": preview_payload,
        }
        resolved = str(plan.resolved_url or url_s or "").strip()
        aliases = []
        if url_s != request_url:
            aliases.append(url_s)
        if resolved and resolved != request_url and resolved != url_s:
            aliases.append(resolved)
        prior_preview_cache.save_preview_cache(
            project_id,
            url=request_url,
            channel=str(plan.channel or channel or "") or None,
            payload=out,
            alias_urls=aliases or None,
        )
        return out

    # 人确认入库
    result = upload(
        project_id,
        filename=safe_name,
        content=content,
        folder=folder_name,
        actor_id=actor_id,
        mime=mime_n,
        tier=tier,
        kind=kind,
        search_keyword=search_keyword,
    )
    if result.get("enabled") and result.get("doc"):
        # 补 source_url
        root2, writer2, _ = _ctx(project_id, write=True)
        with writer2.locked():
            index = writer2.read_index()
            doc = _find_doc(index, result["doc"]["id"])
            if doc:
                doc["source_url"] = url_s
                doc["resolved_url"] = plan.resolved_url
                doc["channel"] = plan.channel
                doc["fetch_mode"] = fetch_mode_eff
                doc["updated_at"] = _utc_now_iso()
                writer2.write_index(index)
                result["doc"] = doc
                writer2.append_approval(
                    {
                        "action": "approve_ingest",
                        "doc_id": doc["id"],
                        "actor_id": actor_id,
                        "source_url": url_s,
                        "resolved_url": plan.resolved_url,
                        "channel": plan.channel,
                        "fetch_mode": fetch_mode_eff,
                        "search_keyword": search_keyword,
                    }
                )
        result["committed"] = True
        result["ok"] = True
        result["fetch_failed"] = False
        result["channel"] = plan.channel
        result["fetch_mode"] = fetch_mode_eff
        result["source_url"] = plan.source_url
        result["resolved_url"] = plan.resolved_url
    return result


# ----- helpers -----


def _commit_cached_preview(
    project_id: str,
    *,
    cached: dict[str, Any],
    request_url: str,
    folder: str,
    actor_id: str,
    tier: str | None,
    kind: str | None,
    channel: str | None,
    search_keyword: str | None,
    filename: str | None,
) -> dict[str, Any]:
    """
    功能：把查找步已核对的 .cache 迁入 library（禁止再联网）。
    业务含义：GitHub → copytree 仓包；其它渠道 → 用缓存正文 upload。
    """
    from app.features.projects import prior_github_adapter

    ch = str(
        cached.get("channel")
        or channel
        or (cached.get("preview") or {}).get("channel")
        or ""
    ).strip().lower()
    bundle = cached.get("github_bundle")
    if not isinstance(bundle, dict):
        preview = cached.get("preview")
        if isinstance(preview, dict) and isinstance(preview.get("github_bundle"), dict):
            bundle = preview["github_bundle"]

    if ch == "github" or (
        isinstance(bundle, dict) and bundle.get("bundle_mode") == "full"
    ):
        if not isinstance(bundle, dict) or not bundle.get("ok"):
            return {
                "enabled": True,
                "ok": False,
                "fetch_failed": True,
                "error": "preview_cache_missing",
                "detail": "GitHub 预览缓存不完整，请先在查找步对该仓点「爬取数据」",
                "channel": "github",
                "source_url": request_url,
            }
        # 用 bundle 自带路径核对盘上 zip；元数据在、仓包不在 → 明确报路径，不静默联网
        try:
            from app.features.projects.prior_paths import (
                prior_root_for_label,
                resolve_system_label,
            )

            root_chk = prior_root_for_label(
                resolve_system_label(project_id), create=False
            )
            bundle = prior_github_adapter.annotate_bundle_disk(root_chk, bundle)
        except Exception:  # noqa: BLE001
            pass
        if bundle.get("cache_pack_missing") or not (
            isinstance(bundle.get("zipball"), dict) and bundle["zipball"].get("present")
        ):
            expect = str(
                bundle.get("cache_rel_path")
                or (bundle.get("zipball") or {}).get("rel_path")
                or ".cache/github/<owner>__<repo>/_repo.zip"
            )
            return {
                "enabled": True,
                "ok": False,
                "fetch_failed": True,
                "error": "github_pack_missing",
                "detail": (
                    f"预览元数据在，但仓包文件不在预期路径（{expect}）。"
                    "请在查找步对该条重新「爬取数据」落包后再入库。"
                ),
                "channel": "github",
                "source_url": request_url,
            }
        try:
            committed = prior_github_adapter.commit_github_bundle(
                project_id,
                bundle=bundle,
                actor_id=actor_id,
                tier=tier,
                search_keyword=search_keyword,
            )
        except ArwError as e:
            return {
                "enabled": True,
                "ok": False,
                "fetch_failed": True,
                "error": e.code if hasattr(e, "code") else "ARW_VALIDATION_ERROR",
                "detail": str(getattr(e, "message", None) or e),
                "channel": "github",
                "source_url": request_url,
            }
        committed["source_url"] = cached.get("source_url") or request_url
        committed["resolved_url"] = cached.get("resolved_url") or committed.get(
            "resolved_url"
        )
        committed["channel"] = "github"
        committed["fetch_mode"] = "github_bundle"
        committed["from_cache"] = True
        committed["promoted"] = True
        return committed

    preview = cached.get("preview") if isinstance(cached.get("preview"), dict) else {}
    body = str(preview.get("body_excerpt") or "").strip()
    if not body:
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": "preview_cache_empty",
            "detail": "预览缓存无正文，请先在查找步重新爬取后再入库",
            "channel": ch or channel,
            "source_url": request_url,
        }

    # 1:1：夹名/文件名跟预览缓存一致；缺省再用 channel→Tab 映射
    from app.features.projects.prior_fetch_plan import folder_for_channel

    folder_name = sanitize_folder_name(str(preview.get("folder") or "").strip()) or ""
    if not folder_name:
        folder_name = folder_for_channel(ch or channel, tier=tier)
    if not folder_name:
        folder_name = sanitize_folder_name(folder) or "官网"

    safe_name = sanitize_filename(
        filename or str(preview.get("name") or "").strip() or "fetch.md"
    ) or "fetch.md"
    if not safe_name.lower().endswith((".md", ".markdown", ".txt", ".json")):
        safe_name = f"{safe_name}.md"

    # WebAPI 目录：正文旁落 catalog（旁车不走 upload MIME 门禁，避免 .json 被拒）
    catalog = cached.get("webapi_catalog")
    if not (isinstance(catalog, dict) and catalog.get("apis")):
        catalog = preview.get("webapi_catalog")
    content = body.encode("utf-8")
    side_rel: str | None = None
    if isinstance(catalog, dict) and catalog.get("apis"):
        side = json.dumps(catalog, ensure_ascii=False, indent=2).encode("utf-8")
        side_name = safe_name.rsplit(".", 1)[0] + ".webapi.json"
        root_s, writer_s, _ = _ctx(project_id, write=True)
        lib_s = library_root(root_s)
        with writer_s.locked():
            index_s = writer_s.read_index()
            _ensure_folder_in_index(index_s, folder_name)
            writer_s.write_index(index_s)
            writer_s.write_bytes_atomic(lib_s / folder_name / side_name, side)
        side_rel = f"library/{folder_name}/{side_name}"

    # 正文一律按 markdown 迁入（预览 mime 若为 octet-stream 等不得卡死入库）
    result = upload(
        project_id,
        filename=safe_name,
        content=content,
        folder=folder_name,
        actor_id=actor_id,
        mime="text/markdown",
        tier=tier,
        kind=kind,
        search_keyword=search_keyword,
    )
    if result.get("enabled") and result.get("doc"):
        root2, writer2, _ = _ctx(project_id, write=True)
        with writer2.locked():
            index = writer2.read_index()
            doc = _find_doc(index, result["doc"]["id"])
            if doc:
                doc["source_url"] = str(
                    cached.get("source_url") or preview.get("source_url") or request_url
                )
                doc["resolved_url"] = str(
                    cached.get("resolved_url")
                    or preview.get("resolved_url")
                    or doc.get("source_url")
                    or ""
                )
                doc["channel"] = ch or channel or doc.get("channel")
                doc["fetch_mode"] = str(
                    cached.get("fetch_mode")
                    or preview.get("fetch_mode")
                    or "cache_promote"
                )
                doc["updated_at"] = _utc_now_iso()
                if isinstance(catalog, dict) and catalog.get("apis"):
                    doc["preview_kind"] = "webapi_fox"
                    doc["webapi_catalog"] = catalog
                    if side_rel:
                        doc["webapi_sidecar"] = side_rel
                writer2.write_index(index)
                result["doc"] = doc
                writer2.append_approval(
                    {
                        "action": "approve_ingest_from_cache",
                        "doc_id": doc["id"],
                        "actor_id": actor_id,
                        "source_url": doc.get("source_url"),
                        "channel": doc.get("channel"),
                        "fetch_mode": doc.get("fetch_mode"),
                        "search_keyword": search_keyword,
                    }
                )
        result["committed"] = True
        result["ok"] = True
        result["fetch_failed"] = False
        result["from_cache"] = True
        result["promoted"] = True
        result["channel"] = result.get("doc", {}).get("channel") or ch or channel
        result["fetch_mode"] = result.get("doc", {}).get("fetch_mode") or "cache_promote"
        result["source_url"] = result.get("doc", {}).get("source_url") or request_url
        result["resolved_url"] = result.get("doc", {}).get("resolved_url")
    return result


def _webapi_catalog_from_text(text: str, *, source: str = "") -> dict[str, Any] | None:
    """
    功能：从抓取正文（纯 JSON 或 markdown 代码块）归一 Fox 目录。
    业务含义：公开轨与鉴权轨共用；无 apis 则返回 None。
    """
    from app.features.projects.webapi_catalog import build_webapi_catalog

    payloads: list[dict[str, Any]] = []
    raw = (text or "").strip()
    if not raw:
        return None
    # 纯 JSON
    if raw.startswith("{") or raw.startswith("["):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = None
        if isinstance(data, dict):
            payloads.append({"title": "fetch", "source": source, "data": data})
        elif isinstance(data, list) and data and isinstance(data[0], dict):
            # OpenAPI 少见根数组；跳过
            pass
    # markdown ```json 块
    for m in re.finditer(r"```(?:json)?\s*\n([\s\S]*?)\n```", raw, re.I):
        block = (m.group(1) or "").strip()
        if not block.startswith("{"):
            continue
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            payloads.append({"title": "block", "source": source, "data": data})
    if not payloads:
        return None
    cat = build_webapi_catalog(payloads)
    if not cat.get("apis"):
        return None
    return cat


def _execute_fetch_plan(
    plan: Any,
    *,
    timeout_sec: float,
    search_keyword: str | None,
) -> dict[str, Any]:
    """
    功能：按 FetchPlan 执行 raw_http 或 browser_md；raw 失败可回退 browser（非仓根首选）。
    """
    from app.features.projects import prior_fetch_plan

    resolved = str(plan.resolved_url or plan.source_url)
    if plan.fetch_mode == "raw_http":
        got = prior_fetch_plan.fetch_raw_text(resolved, timeout_sec=timeout_sec)
        if got.get("ok"):
            return got
        # raw 失败：仅当 resolved≠source 时再试 browser 源页（最后手段）
        if resolved != plan.source_url:
            return _crawl_fetch_markdown(
                plan.source_url,
                timeout_sec=timeout_sec,
                profile="prune",
                query=search_keyword,
            )
        return got
    return _crawl_fetch_markdown(
        resolved,
        timeout_sec=timeout_sec,
        profile=str(plan.crawler_profile or "prune"),
        query=search_keyword,
    )


def _crawler_root() -> Path:
    """07-工程实现/爬虫 根目录。"""
    return Path(__file__).resolve().parents[4] / "爬虫"


def _crawler_venv_python() -> Path | None:
    """爬虫独立 venv 解释器（含 crawl4ai）；不存在则 None。"""
    py = _crawler_root() / ".venv" / "bin" / "python"
    return py if py.is_file() else None


def _ensure_arw_crawler_path() -> None:
    """将 07-工程实现/爬虫 加入 sys.path（同进程导入兜底；优先走 venv 子进程）。"""
    crawler_root = _crawler_root()
    s = str(crawler_root)
    if crawler_root.is_dir() and s not in sys.path:
        sys.path.insert(0, s)


def _run_crawler_rpc(args: list[str], *, timeout_sec: float) -> dict[str, Any]:
    """
    功能：用爬虫 .venv 子进程跑 arw_crawler.rpc，返回 JSON dict。
    业务含义：API 为 3.14、爬虫为 3.12 时避免混装二进制扩展崩。
    """
    import json
    import subprocess

    py = _crawler_venv_python()
    root = _crawler_root()
    if py is None or not root.is_dir():
        return {
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "error": "engine_missing",
            "detail": "爬虫 .venv 不存在；请在 07-工程实现/爬虫 执行 bash scripts/setup.sh",
            "message": "拉起失败",
        }
    env = dict(os.environ)
    env["PYTHONPATH"] = str(root) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    # 仅当本地 browsers 目录确有 chromium 时才指定，否则让 Playwright 走本机 Chrome channel
    pw_browsers = root / ".pw-browsers"
    if pw_browsers.is_dir() and any(pw_browsers.glob("chromium-*/**/*Chrome*")):
        env.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(pw_browsers))
    else:
        env.pop("PLAYWRIGHT_BROWSERS_PATH", None)
    crawl_home = root / ".crawl4ai_home"
    crawl_home.mkdir(parents=True, exist_ok=True)
    env.setdefault("CRAWL4_AI_BASE_DIRECTORY", str(crawl_home))
    try:
        proc = subprocess.run(  # noqa: S603
            [str(py), "-m", "arw_crawler.rpc", *args],
            cwd=str(root),
            env=env,
            capture_output=True,
            text=True,
            timeout=max(float(timeout_sec), 5.0),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "error": "crawl_failed",
            "detail": f"crawler rpc timeout {timeout_sec}s",
            "message": "拉起失败",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "error": "engine_missing",
            "detail": str(exc)[:300],
            "message": "拉起失败",
        }
    out = (proc.stdout or "").strip()
    if not out:
        err = (proc.stderr or "").strip()[:300] or f"exit={proc.returncode}"
        return {
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "error": "engine_missing",
            "detail": err,
            "message": "拉起失败",
        }
    try:
        data = json.loads(out.splitlines()[-1])
    except json.JSONDecodeError:
        return {
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "error": "crawl_failed",
            "detail": out[:300],
            "message": "拉起失败",
        }
    if isinstance(data, dict):
        return data
    return {
        "ok": False,
        "ready": False,
        "status": "down",
        "engine": "crawl4ai+playwright",
        "error": "crawl_failed",
        "detail": "rpc 返回非对象",
        "message": "拉起失败",
    }


def _crawl_fetch_markdown(
    url: str,
    *,
    timeout_sec: float,
    profile: str = "prune",
    query: str | None = None,
) -> dict[str, Any]:
    """
    功能：调用 arw_crawler.fetch_markdown；引擎缺失/失败 → ok=false。
    业务含义：优先爬虫 venv 子进程；禁止 urllib HTML 壳回退成功。
    """
    if _crawler_venv_python() is not None:
        args = ["fetch", url, "--timeout", str(timeout_sec), "--profile", profile]
        if query:
            args.extend(["--query", str(query)])
        return _run_crawler_rpc(args, timeout_sec=float(timeout_sec) + 90.0)

    try:
        _ensure_arw_crawler_path()
        from arw_crawler import fetch_markdown  # type: ignore[import-not-found]
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "url": url,
            "markdown": "",
            "engine": "crawl4ai+playwright",
            "error": "engine_missing",
            "detail": str(exc)[:300],
        }
    try:
        return fetch_markdown(
            url,
            timeout_sec=timeout_sec,
            profile=profile,
            query=query,
        )
    except TypeError:
        try:
            return fetch_markdown(url, timeout_sec=timeout_sec)
        except Exception as exc:  # noqa: BLE001
            return {
                "ok": False,
                "url": url,
                "markdown": "",
                "engine": "crawl4ai+playwright",
                "error": "crawl_failed",
                "detail": str(exc)[:300],
            }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "url": url,
            "markdown": "",
            "engine": "crawl4ai+playwright",
            "error": "crawl_failed",
            "detail": str(exc)[:300],
        }


def _load_source_entries(prior_root: Path) -> list[dict[str, Any]]:
    """读 meta/sources.json entries；坏文件/空 → []（≡未指定渠道）。"""
    from app.features.projects.prior_paths import load_sources_doc

    data = load_sources_doc(prior_root)
    entries = data.get("entries")
    return entries if isinstance(entries, list) else []


def _is_portal_root_url(url: str, prior_root: Path | None = None) -> bool:
    """
    功能：是否门户首页/根路径（非深链文档）。
    业务含义：平台仅认站点根；厂商门户 path 来自项目 sources.portal_root_paths。
    """
    from app.features.projects.prior_paths import (
        GENERIC_PORTAL_ROOT_PATHS,
        load_sources_doc,
        sources_portal_root_paths,
    )

    try:
        parsed = urlparse(url)
    except Exception:  # noqa: BLE001
        return False
    path = (parsed.path or "/").lower().rstrip("/")
    if prior_root is not None:
        allowed = sources_portal_root_paths(load_sources_doc(prior_root))
    else:
        allowed = {p.rstrip("/") for p in GENERIC_PORTAL_ROOT_PATHS}
    if path in allowed:
        return True
    # 通用启发：…/open/home 多为开放平台首页壳（无厂商前缀）
    return path.endswith("/open/home")


def _prefer_docs_url(prior_root: Path, url: str) -> str:
    """
    功能：若 URL 是 sources 登记的门户根页，改写为 docs_url。
    业务含义：门户壳无正文；同 host 的 docs_url 才有可抽文档。
    """
    if not _is_portal_root_url(url, prior_root):
        return url
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:  # noqa: BLE001
        return url
    for entry in _load_source_entries(prior_root):
        if not isinstance(entry, dict):
            continue
        eh = str(entry.get("host") or "").strip().lower()
        docs = str(entry.get("docs_url") or entry.get("docs_path") or "").strip()
        if not eh or not docs:
            continue
        if not _host_matches_entry(host, eh):
            continue
        if not re.match(r"^https?://", docs, re.I):
            continue
        return docs
    return url


def _host_matches_entry(url_host: str, entry_host: str) -> bool:
    """entry host 精确或后缀匹配（a.b.com 匹配 b.com）。"""
    uh = (url_host or "").lower().strip().lstrip(".")
    eh = (entry_host or "").lower().strip().lstrip(".")
    if not uh or not eh:
        return False
    return uh == eh or uh.endswith("." + eh)


# §7.1.1 默认四渠道 host：项目只追加 official 时不得误杀 GitHub/Gitee/OpenAPI 仓
_DEFAULT_CHANNEL_HOSTS = frozenset(
    {
        "github.com",
        "www.github.com",
        "raw.githubusercontent.com",
        "api.github.com",
        "gitee.com",
        "www.gitee.com",
    }
)


def _connect_env_hosts(env: dict[str, str] | None) -> frozenset[str]:
    """功能：从连接配置抽出允许抓取的 host（BASE_URL 等）。"""
    if not env:
        return frozenset()
    out: set[str] = set()
    for key in ("BASE_URL", "KINGDEE_BASE_URL", "WEB_URL"):
        raw = str(env.get(key) or "").strip()
        if not raw:
            continue
        try:
            h = (urlparse(raw).hostname or "").lower().strip()
        except Exception:  # noqa: BLE001
            h = ""
        if h:
            out.add(h)
    return frozenset(out)


def _check_url_against_sources(
    prior_root: Path,
    url: str,
    *,
    extra_hosts: frozenset[str] | set[str] | None = None,
) -> str | None:
    """
    功能：§7.1.5 host 闸。
    返回：None=放行；非空=拒绝原因。
    空 entries → 放行（≡默认四渠道）。
    有 entries → entry host ∪ 默认四渠道 host ∪ 连接配置 BASE_URL host
    （§7.1.2 追加/覆盖，非互斥替换）。
    """
    entries = _load_source_entries(prior_root)
    hosts = [
        str(e.get("host") or "").strip()
        for e in entries
        if isinstance(e, dict) and str(e.get("host") or "").strip()
    ]
    if not hosts:
        return None
    try:
        host = (urlparse(url).hostname or "").lower()
    except Exception:  # noqa: BLE001
        return "无法解析 URL host"
    if not host:
        return "URL 无 host"
    if host in _DEFAULT_CHANNEL_HOSTS:
        return None
    if any(_host_matches_entry(host, h) for h in hosts):
        return None
    # 默认渠道子域（极少）或 raw 镜像
    if any(_host_matches_entry(host, h) for h in _DEFAULT_CHANNEL_HOSTS):
        return None
    extras = extra_hosts or ()
    if any(_host_matches_entry(host, h) for h in extras):
        return None
    return f"host {host!r} 不匹配 sources.json entries（含默认四渠道）"


def _find_source_refs(prior_root: Path, doc_id: str) -> list[dict[str, Any]]:
    """扫 tables/* 中 source_ref.doc_id == doc_id 的行（只读）。"""
    found: list[dict[str, Any]] = []
    tables = prior_root / TABLES_DIRNAME
    if not tables.is_dir():
        return found
    for path in sorted(tables.glob("*.json")):
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            ref = row.get("source_ref")
            if isinstance(ref, dict) and str(ref.get("doc_id") or "") == doc_id:
                found.append(
                    {
                        "table": path.name,
                        "id": row.get("api_id") or row.get("op_id") or row.get("rule_id") or row.get("id"),
                    }
                )
    return found


def _find_doc(index: dict[str, Any], doc_id: str) -> dict[str, Any] | None:
    for d in index.get("docs") or []:
        if isinstance(d, dict) and d.get("id") == doc_id:
            return d
    return None


def _ensure_folder_in_index(index: dict[str, Any], folder_name: str) -> None:
    folders = list(index.get("folders") or [])
    names = {str(f.get("name")) for f in folders if isinstance(f, dict)}
    if folder_name not in names:
        # 若完全空，先种默认
        if not folders:
            folders = [dict(f) for f in DEFAULT_FOLDERS]
            names = {str(f["name"]) for f in folders}
        if folder_name not in names:
            folders.append(
                {
                    "id": f"f_{uuid.uuid4().hex[:8]}",
                    "name": folder_name,
                    "system": folder_name == "_assets",
                }
            )
        index["folders"] = folders


def _normalize_tier(tier: str | None) -> str | None:
    if tier is None or str(tier).strip() == "":
        return None
    t = str(tier).strip().lower()
    if t not in _VALID_TIERS:
        raise ArwError("ARW_VALIDATION_ERROR", f"非法 tier: {tier}")
    return t


def _normalize_mime(mime: str | None, filename: str) -> str:
    if mime:
        base = str(mime).split(";")[0].strip().lower()
        if base in ALLOWED_MIME:
            return base
        # text/* 常见别名
        if base in {"text/x-markdown", "application/markdown"}:
            return "text/markdown"
    ext = Path(filename).suffix.lower()
    return _EXT_MIME.get(ext, "application/octet-stream")


def _http_fetch(url: str, *, timeout: float) -> tuple[bytes, str | None, str]:
    """
    功能：同步 HTTP GET；超时由 timeout 控制。
    返回：(content, content-type, suggested_filename)
    """
    req = Request(
        url,
        headers={"User-Agent": "FactoryOS-ARW-PriorFetch/1.0"},
        method="GET",
    )
    try:
        with urlopen(req, timeout=timeout) as resp:  # noqa: S310 — 业务允许外网拉取
            ctype = resp.headers.get("Content-Type")
            data = resp.read(MAX_TEXT_BYTES + 1)
            # 从 URL 猜名
            path_part = url.split("?", 1)[0].rstrip("/").split("/")[-1] or "fetched.md"
            name = sanitize_filename(path_part) or "fetched.md"
            if "." not in name:
                if ctype and "html" in ctype:
                    name += ".html"
                elif ctype and "markdown" in ctype:
                    name += ".md"
                else:
                    name += ".txt"
            return data, ctype, name
    except HTTPError as exc:
        raise ArwError("ARW_TARGET_UNREACHABLE", f"HTTP {exc.code}") from exc
    except URLError as exc:
        raise ArwError("ARW_TARGET_UNREACHABLE", f"URLError: {exc.reason}") from exc
