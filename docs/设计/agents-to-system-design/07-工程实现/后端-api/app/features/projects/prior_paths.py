# -*- coding: utf-8 -*-
"""
先验资料台 · 路径解析与脚手架 ensure。

作用：由项目 system_label 定位 `项目组/{label}/先验资料数据/`，首次 API 建齐目录与种子 index。
业务关联：蓝图 §4.1；锁定策略 §3.1；`app.platform.workspace`。
上游：prior_library / controller。
下游：工作区文件系统；不触碰 系统模块/ 与 R2 产物。
门禁：二次 ensure 不覆盖已有 library_index folders/docs；关旗路径禁止调用 ensure。
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.projects import service as projects_service
from app.platform.errors import ArwError
from app.platform.workspace import (
    PRIOR_DATA_DIRNAME,
    _fs_segment,
    prior_data_dir as workspace_prior_data_dir,
    project_groups_root,
)

INDEX_SCHEMA = "arw.prior.library_index.v1"
INDEX_REL = "meta/library_index.json"
FLAGS_REL = "meta/flags.json"
SOURCES_REL = "meta/sources.json"
APPROVALS_REL = "meta/approvals.jsonl"
FETCH_LOG_REL = "meta/fetch_log.jsonl"
CANDIDATES_REL = "inbox/candidates.json"
LIBRARY_DIRNAME = "library"
TABLES_DIRNAME = "tables"

# 与 PriorDesk 渠道 Tab 对齐：界面分类 = library/ 子目录名（文件名不改）
DEFAULT_FOLDERS: tuple[dict[str, Any], ...] = (
    {"id": "f_official", "name": "官网", "system": False},
    {"id": "f_openapi", "name": "OpenAPI", "system": False},
    {"id": "f_github", "name": "GitHub", "system": False},
    {"id": "f_gitee", "name": "Gitee", "system": False},
    {"id": "f_forum", "name": "社区", "system": False},
    {"id": "f_aux", "name": "辅助资料", "system": False},
    {"id": "f_notes", "name": "笔记", "system": False},  # 手工上传兜底
    {"id": "f_assets", "name": "_assets", "system": True},
)

_SAFE_LABEL = re.compile(r"^[\w\u4e00-\u9fff][\w\u4e00-\u9fff.\-]{0,127}$")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def resolve_system_label(project_id: str) -> str:
    """
    功能：解析项目落盘目录名。
    业务含义：DB system_label 优先，否则 name（与 PriorDesk 拉项目一致）。
    上游：所有 prior_* 入口。
    """
    project = projects_service.get_project(project_id)
    label = str(project.get("system_label") or project.get("name") or "").strip()
    if not label or not _SAFE_LABEL.match(label):
        raise ArwError("ARW_VALIDATION_ERROR", f"无效 system_label: {label!r}")
    return label


def prior_root_for_label(system_label: str, *, create: bool = False) -> Path:
    """
    功能：返回先验资料数据根。
    create=True 时走 workspace.prior_data_dir（会确保项目脚手架）；
    create=False 时仅拼路径，关旗探测用，禁止创建先验子树。
    """
    if create:
        return workspace_prior_data_dir(project_name=system_label)
    # 故意不调用 ensure_project_scaffold，避免关旗探测产生写盘副作用
    return project_groups_root() / _fs_segment(system_label, "project") / PRIOR_DATA_DIRNAME


def flags_json_path(prior_root: Path) -> Path:
    return prior_root / FLAGS_REL


def library_root(prior_root: Path) -> Path:
    return prior_root / LIBRARY_DIRNAME


def index_path(prior_root: Path) -> Path:
    return prior_root / INDEX_REL


def empty_index() -> dict[str, Any]:
    """
    功能：首次种子 index（四默认文件夹 · docs 空）。
    """
    return {
        "schema": INDEX_SCHEMA,
        "folders": [dict(f) for f in DEFAULT_FOLDERS],
        "docs": [],
        "updated_at": _utc_now_iso(),
    }


def ensure_prior_scaffold(prior_root: Path) -> dict[str, Any]:
    """
    功能：幂等建齐先验目录树；首次写 index/candidates/sources；二次不覆盖 index 内容。
    业务含义：不依赖 create_project；首次 prior API（旗 on）调用即可用。
    返回：当前 library_index 对象（内存副本）。
    """
    prior_root.mkdir(parents=True, exist_ok=True)
    lib = library_root(prior_root)
    lib.mkdir(parents=True, exist_ok=True)
    (prior_root / "meta").mkdir(parents=True, exist_ok=True)
    (prior_root / "inbox").mkdir(parents=True, exist_ok=True)
    (prior_root / TABLES_DIRNAME).mkdir(parents=True, exist_ok=True)

    idx_file = index_path(prior_root)
    if not idx_file.is_file():
        index = empty_index()
        idx_file.write_text(
            json.dumps(index, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        try:
            index = json.loads(idx_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ArwError("ARW_INTERNAL_ERROR", f"library_index 损坏: {exc}") from exc
        if not isinstance(index, dict):
            raise ArwError("ARW_INTERNAL_ERROR", "library_index 根须为 object")

    # 目录补齐：index.folders + 默认渠道夹均 mkdir；二次 ensure 不改写 index.folders/docs（TP-09）
    folders = index.get("folders") if isinstance(index.get("folders"), list) else []
    names = [str(f.get("name") or "") for f in folders if isinstance(f, dict)]
    names = [n for n in names if n]
    if not names:
        names = [f["name"] for f in DEFAULT_FOLDERS]
    for f in DEFAULT_FOLDERS:
        if f["name"] not in names:
            names.append(f["name"])
    if "_assets" not in names:
        names.append("_assets")

    for name in names:
        safe = sanitize_folder_name(name)
        if safe:
            (lib / safe).mkdir(parents=True, exist_ok=True)

    cand = prior_root / CANDIDATES_REL
    if not cand.is_file():
        cand.write_text("[]\n", encoding="utf-8")

    sources = prior_root / SOURCES_REL
    if not sources.is_file():
        sources.write_text("{}\n", encoding="utf-8")

    for rel in (APPROVALS_REL, FETCH_LOG_REL):
        p = prior_root / rel
        if not p.is_file():
            p.write_text("", encoding="utf-8")

    return index


def is_scaffold_present(prior_root: Path) -> bool:
    """
    功能：关旗探测——根与 index 是否已存在（不创建）。
    """
    return prior_root.is_dir() and index_path(prior_root).is_file()


def sanitize_folder_name(name: str) -> str:
    """
    功能：文件夹名消毒——去路径分隔与 `..`。
    """
    raw = str(name or "").strip().replace("\\", "/").split("/")[-1].strip()
    if not raw or raw in {".", ".."} or ".." in raw:
        return ""
    return raw


def sanitize_filename(name: str) -> str:
    """
    功能：文件名消毒（保留扩展名）。
    """
    return sanitize_folder_name(name)


def resolve_under_library(library_dir: Path, rel_path: str) -> Path:
    """
    功能：将 rel_path 解析到 library 下，拒绝穿越。
    业务含义：GET body / 删除均须 relative_to(library_root) 成功。
    """
    rel = str(rel_path or "").replace("\\", "/").lstrip("/")
    if ".." in Path(rel).parts:
        raise ArwError("ARW_VALIDATION_ERROR", "非法路径")
    if rel.startswith("library/"):
        inner = rel[len("library/") :]
    else:
        inner = rel
    if ".." in Path(inner).parts:
        raise ArwError("ARW_VALIDATION_ERROR", "非法路径")
    candidate = (library_dir / inner).resolve()
    try:
        candidate.relative_to(library_dir.resolve())
    except ValueError as exc:
        raise ArwError("ARW_VALIDATION_ERROR", "路径越出 library") from exc
    return candidate


def load_sources_doc(prior_root: Path) -> dict[str, Any]:
    """
    功能：读项目 meta/sources.json 全文。
    业务含义：官方 org / 门户根 path 等启发只存在于项目配置，平台不内置厂商值。
    上游：prior_agent_search · prior_library。
    返回：dict；缺文件/损坏 → {}。
    """
    path = prior_root / SOURCES_REL
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def sources_official_orgs(doc: dict[str, Any]) -> set[str]:
    """
    功能：从 sources 文档收集官方 VCS org 白名单。
    业务含义：lookup 分级 / 空仓保留官方 org；值来自项目 official_orgs 与 entries[].org。
    """
    found: set[str] = set()
    if not isinstance(doc, dict):
        return found
    for o in doc.get("official_orgs") or []:
        s = str(o or "").strip().lower()
        if s:
            found.add(s)
    entries = doc.get("entries")
    if not isinstance(entries, list):
        return found
    for e in entries:
        if not isinstance(e, dict):
            continue
        org = str(e.get("org") or "").strip().lower()
        if org:
            found.add(org)
    return found


# 平台通用：仅 URL 根路径视为门户壳（不含任何厂商 path）
GENERIC_PORTAL_ROOT_PATHS = frozenset({"", "/"})


def sources_portal_root_paths(doc: dict[str, Any]) -> set[str]:
    """
    功能：门户根 path 集合 = 平台通用根 ∪ 项目 portal_root_paths。
    业务含义：命中后可改写为同 host entry 的 docs_url；厂商 path 只写在项目 sources。
    返回：已 rstrip('/') 的 path 集合（"" 表示站点根）。
    """
    paths: set[str] = {p.rstrip("/") for p in GENERIC_PORTAL_ROOT_PATHS}

    def _add(raw: Any) -> None:
        p = str(raw or "").strip().lower().rstrip("/")
        paths.add(p)

    if not isinstance(doc, dict):
        return paths
    for p in doc.get("portal_root_paths") or []:
        _add(p)
    entries = doc.get("entries")
    if isinstance(entries, list):
        for e in entries:
            if not isinstance(e, dict):
                continue
            for p in e.get("portal_root_paths") or []:
                _add(p)
    return paths
