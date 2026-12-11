# -*- coding: utf-8 -*-
"""
旁路侧栏资料（规则文档 / 补充资料）共用文件系统列表。

作用：列出当前相对路径下的文件与文件夹；安全解析相对路径；只读文本预览。
业务关联：资料仓库 SideDocsPanel · 先验旁路 Tab。
上游：prior_rule_docs · prior_supplement_docs · warehouse.observe。
下游：磁盘目录（system_rules_dir / supplement_docs_dir）。
门禁：禁止 .. 穿越；隐藏文件与 README.md 不列。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.platform.errors import ArwError

_SAFE_SEG = re.compile(r"^[\w\u4e00-\u9fff][\w\u4e00-\u9fff.\- ()（）]{0,200}$")
_TEXT_SUFFIX = frozenset(
    {".md", ".txt", ".markdown", ".json", ".yaml", ".yml", ".csv", ".xml", ".html", ".htm"}
)


def text_suffixes() -> frozenset[str]:
    """功能：可预览文本后缀集合。"""
    return _TEXT_SUFFIX


def safe_relpath(rel: str | None) -> str:
    """
    功能：规范化相对路径（用 /，无前导/，无 ..）。

    业务含义：列表 cwd / 打开文件共用；空串=根目录。
    """
    raw = str(rel or "").strip().replace("\\", "/")
    if not raw or raw in {".", "./"}:
        return ""
    parts: list[str] = []
    for seg in raw.split("/"):
        s = seg.strip()
        if not s or s == ".":
            continue
        if s == ".." or not _SAFE_SEG.match(s):
            raise ArwError("ARW_VALIDATION_ERROR", f"非法路径段: {s!r}")
        parts.append(s)
    return "/".join(parts)


def resolve_under(root: Path, rel: str | None) -> tuple[str, Path]:
    """
    功能：把相对路径解析到 root 下真实 Path，并校验未逃逸。

    返回：(规范化 rel, 绝对路径)。
    """
    norm = safe_relpath(rel)
    root_res = root.resolve()
    target = (root_res / norm).resolve() if norm else root_res
    try:
        target.relative_to(root_res)
    except ValueError as exc:
        raise ArwError("ARW_VALIDATION_ERROR", "路径越界") from exc
    return norm, target


def list_side_entries(
    root: Path,
    *,
    rel: str | None = None,
    dir_label: str,
) -> dict[str, Any]:
    """
    功能：列出 cwd 下文件与文件夹（一层）。

    业务含义：文件夹也进 items（kind=dir），可继续用 rel 下钻。
    """
    norm, cwd = resolve_under(root, rel)
    if not cwd.exists():
        raise ArwError("ARW_NOT_FOUND", f"目录不存在: {norm or dir_label}")
    if not cwd.is_dir():
        raise ArwError("ARW_VALIDATION_ERROR", "目标不是目录")

    items: list[dict[str, Any]] = []
    for p in sorted(cwd.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
        if p.name.startswith("."):
            continue
        if p.name.upper() == "README.MD":
            continue
        child_rel = f"{norm}/{p.name}" if norm else p.name
        if p.is_dir():
            try:
                child_n = sum(
                    1
                    for c in p.iterdir()
                    if not c.name.startswith(".") and c.name.upper() != "README.MD"
                )
            except OSError:
                child_n = 0
            items.append(
                {
                    "name": p.name,
                    "kind": "dir",
                    "rel": child_rel,
                    "child_count": child_n,
                    "previewable": False,
                    "suffix": "",
                }
            )
            continue
        if not p.is_file():
            continue
        suffix = p.suffix.lower()
        items.append(
            {
                "name": p.name,
                "kind": "file",
                "rel": child_rel,
                "bytes": p.stat().st_size,
                "previewable": suffix in _TEXT_SUFFIX or suffix == "",
                "suffix": suffix,
            }
        )
    return {
        "enabled": True,
        "dir": dir_label,
        "rel": norm,
        "items": items,
        "item_count": len(items),
    }


def read_side_text(root: Path, *, name: str) -> dict[str, Any]:
    """
    功能：按相对路径读文本文件；非文本/过大返回不可预览。

    参数 name：可为 basename 或 dir/file（相对 root）。
    """
    norm, path = resolve_under(root, name)
    if not norm:
        raise ArwError("ARW_VALIDATION_ERROR", "缺少文件名")
    if not path.is_file():
        raise ArwError("ARW_NOT_FOUND", f"文件不存在: {norm}")
    suffix = path.suffix.lower()
    if suffix and suffix not in _TEXT_SUFFIX:
        return {
            "enabled": True,
            "name": norm,
            "previewable": False,
            "body": "",
            "detail": "二进制或不支持预览的类型",
        }
    raw = path.read_bytes()
    if len(raw) > 2 * 1024 * 1024:
        return {
            "enabled": True,
            "name": norm,
            "previewable": False,
            "body": "",
            "detail": "文件过大，请本地打开",
        }
    return {
        "enabled": True,
        "name": norm,
        "previewable": True,
        "body": raw.decode("utf-8", errors="replace"),
        "bytes": len(raw),
    }
