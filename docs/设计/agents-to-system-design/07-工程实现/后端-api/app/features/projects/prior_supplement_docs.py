# -*- coding: utf-8 -*-
"""
项目「补充资料/」列表与读写（旁路）。

作用：资料库步「补充资料」Chip 真源；与先验 library/、系统规则文档/ 隔离。
业务关联：架构落地-优化步骤-先验补充资料旁路上传与资料库Tab.md。
上游：controller prior/supplement-docs* · warehouse.observe。
下游：workspace.supplement_docs_dir · prior_side_fs。
门禁：禁止路径穿越；不写 library_index；不改 prior_rule_docs。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.features.projects.prior_paths import resolve_system_label
from app.features.projects.prior_side_fs import list_side_entries, read_side_text, safe_relpath
from app.platform.errors import ArwError
from app.platform.workspace import supplement_docs_dir


def _supplement_root(project_id: str) -> Path:
    label = resolve_system_label(project_id)
    return supplement_docs_dir(project_name=label)


def _safe_filename(name: str) -> str:
    """上传/删除仅允许单段文件名（不允许子路径）。"""
    norm = safe_relpath(name)
    if not norm or "/" in norm:
        raise ArwError("ARW_VALIDATION_ERROR", "非法文件名")
    return norm


def list_supplement_docs(project_id: str, *, rel: str | None = None) -> dict[str, Any]:
    """功能：列出补充资料目录下文件与文件夹（一层；rel 可下钻）。"""
    return list_side_entries(_supplement_root(project_id), rel=rel, dir_label="补充资料")


def get_supplement_doc_content(project_id: str, *, name: str) -> dict[str, Any]:
    """功能：读补充资料文本；name 可为相对路径（含文件夹）。"""
    return read_side_text(_supplement_root(project_id), name=name)


def upload_supplement_doc(
    project_id: str,
    *,
    filename: str,
    content: bytes,
    actor_id: str,
) -> dict[str, Any]:
    """功能：上传/覆盖写入补充资料根目录。"""
    _ = actor_id
    safe = _safe_filename(filename)
    root = _supplement_root(project_id)
    path = root / safe
    path.write_bytes(content)
    return {
        "enabled": True,
        "ok": True,
        "name": safe,
        "bytes": len(content),
        "dir": "补充资料",
    }


def delete_supplement_doc(project_id: str, *, name: str, actor_id: str) -> dict[str, Any]:
    """功能：删除补充资料根目录下文件。"""
    _ = actor_id
    safe = _safe_filename(name)
    path = _supplement_root(project_id) / safe
    if not path.is_file():
        raise ArwError("ARW_NOT_FOUND", f"补充资料不存在: {safe}")
    path.unlink()
    return {"enabled": True, "ok": True, "deleted": safe}
