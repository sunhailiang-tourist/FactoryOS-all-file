# -*- coding: utf-8 -*-
"""
Git tree flat → 嵌套目录树。

作用：把 GitHub Trees API 扁平 path 建成可折叠 UI 节点。
业务关联：方案 §3.1 tree。
上游：fetch_bundle。
下游：preview / _meta.json。
"""
from __future__ import annotations

from typing import Any

from arw_github.contract import (
    TreeNode,
    is_previewable_image,
    is_probably_text,
    language_for_path,
)
from arw_github.ignore import should_ignore_path
from arw_github.limits import MAX_TREE_ENTRIES


def build_tree(
    entries: list[dict[str, Any]],
    *,
    max_entries: int = MAX_TREE_ENTRIES,
) -> dict[str, Any]:
    """
    功能：entries[{path,type,size,sha}] → {version,root,file_count,truncated}。
    type: blob→file, tree→dir。
    """
    truncated = len(entries) > max_entries
    use = entries[:max_entries]
    root_dirs: dict[str, TreeNode] = {}
    root_files: list[TreeNode] = []
    file_count = 0

    # path → dir node
    dir_map: dict[str, TreeNode] = {}

    def ensure_dir(dir_path: str) -> TreeNode:
        if dir_path in dir_map:
            return dir_map[dir_path]
        name = dir_path.rsplit("/", 1)[-1]
        node = TreeNode(name=name, path=dir_path, type="dir")
        dir_map[dir_path] = node
        parent = dir_path.rsplit("/", 1)[0] if "/" in dir_path else ""
        if parent:
            ensure_dir(parent).children.append(node)
        else:
            root_dirs[dir_path] = node
        return node

    for ent in use:
        if not isinstance(ent, dict):
            continue
        path = str(ent.get("path") or "").strip().lstrip("/")
        if not path or should_ignore_path(path):
            continue
        etype = str(ent.get("type") or "")
        if etype == "tree":
            ensure_dir(path)
            continue
        if etype not in {"blob", "file"}:
            continue
        file_count += 1
        name = path.rsplit("/", 1)[-1]
        node = TreeNode(
            name=name,
            path=path,
            type="file",
            size=int(ent.get("size") or 0),
            sha=str(ent.get("sha") or ""),
            previewable=is_probably_text(path) or is_previewable_image(path),
            language="image" if is_previewable_image(path) else language_for_path(path),
        )
        if "/" in path:
            parent = path.rsplit("/", 1)[0]
            ensure_dir(parent).children.append(node)
        else:
            root_files.append(node)

    def sort_rec(n: TreeNode) -> None:
        n.children.sort(key=lambda c: (0 if c.type == "dir" else 1, c.name.lower()))
        for c in n.children:
            if c.type == "dir":
                sort_rec(c)

    roots = list(root_dirs.values()) + root_files
    for r in roots:
        if r.type == "dir":
            sort_rec(r)
    roots.sort(key=lambda c: (0 if c.type == "dir" else 1, c.name.lower()))

    return {
        "version": 1,
        "root": [n.to_dict() for n in roots],
        "file_count": file_count,
        "truncated": truncated,
    }
