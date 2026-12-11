# -*- coding: utf-8 -*-
"""
项目「系统规则文档/」列表与读写。

作用：资料库步「规则文档」Chip 真源；与先验 library/ 隔离。
业务关联：PRIOR-资料库步-入库预览规则-整改方案 L4。
上游：controller prior/rule-docs* · warehouse.observe。
下游：workspace.system_rules_dir · prior_side_fs。
门禁：禁止路径穿越；不写 library_index。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.features.projects.prior_paths import resolve_system_label
from app.features.projects.prior_side_fs import list_side_entries, read_side_text, safe_relpath
from app.platform.errors import ArwError
from app.platform.workspace import system_rules_dir


def _rules_root(project_id: str) -> Path:
    label = resolve_system_label(project_id)
    return system_rules_dir(project_name=label)


def _safe_filename(name: str) -> str:
    """上传/删除仅允许单段文件名（不允许子路径）。"""
    norm = safe_relpath(name)
    if not norm or "/" in norm:
        raise ArwError("ARW_VALIDATION_ERROR", "非法文件名")
    return norm


def list_rule_docs(project_id: str, *, rel: str | None = None) -> dict[str, Any]:
    """功能：列出系统规则文档目录下文件与文件夹（一层；rel 可下钻）。"""
    return list_side_entries(_rules_root(project_id), rel=rel, dir_label="系统规则文档")


def get_rule_doc_content(project_id: str, *, name: str) -> dict[str, Any]:
    """功能：读规则文件文本；name 可为相对路径（含文件夹）。"""
    return read_side_text(_rules_root(project_id), name=name)


def upload_rule_doc(
    project_id: str,
    *,
    filename: str,
    content: bytes,
    actor_id: str,
) -> dict[str, Any]:
    """功能：上传/覆盖写入系统规则文档根目录。"""
    _ = actor_id
    safe = _safe_filename(filename)
    root = _rules_root(project_id)
    path = root / safe
    path.write_bytes(content)
    return {
        "enabled": True,
        "ok": True,
        "name": safe,
        "bytes": len(content),
        "dir": "系统规则文档",
    }


def delete_rule_doc(project_id: str, *, name: str, actor_id: str) -> dict[str, Any]:
    """功能：删除规则文档根目录下文件。"""
    _ = actor_id
    safe = _safe_filename(name)
    path = _rules_root(project_id) / safe
    if not path.is_file():
        raise ArwError("ARW_NOT_FOUND", f"规则文档不存在: {safe}")
    path.unlink()
    return {"enabled": True, "ok": True, "deleted": safe}
