# -*- coding: utf-8 -*-
"""
resource_map · business_meta Entrys 作用域 TableName 解析。

作用：只收集本对象 Entrys 子树中的 TableName=，禁止全文 regex 捞表。
业务关联：策略 §1.3 meta；防串入无关表（§14 extras）。
上游：proposer C4。
下游：table proposals。
关联文档：FD §2.5 C4。
"""
from __future__ import annotations

import re
from typing import Any

_TABLE_RE = re.compile(r"TableName\s*=\s*([A-Za-z0-9_]+)")


def _find_entrys(node: Any, found: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """功能：在 response_fields 树中定位 name=Entrys 的节点。"""
    if found is None:
        found = []
    if isinstance(node, dict):
        if node.get("name") == "Entrys":
            found.append(node)
        for v in node.values():
            _find_entrys(v, found)
    elif isinstance(node, list):
        for item in node:
            _find_entrys(item, found)
    return found


def _entry_children(entrys: dict[str, Any]) -> list[dict[str, Any]]:
    """功能：取 Entrys 下实体子节点列表。"""
    kids = entrys.get("children")
    if isinstance(kids, list):
        return [x for x in kids if isinstance(x, dict)]
    out: list[dict[str, Any]] = []
    for v in entrys.values():
        if isinstance(v, list):
            out.extend(x for x in v if isinstance(x, dict))
    return out


def extract_scoped_table_names(meta_api: dict[str, Any]) -> list[str]:
    """
    功能：从 business_meta 按 Entrys 作用域抽出表名（去重保序）。
    业务含义：entry.description 含 TableName=X 才收集；禁整包全文捞。
    """
    if not isinstance(meta_api, dict):
        return []
    rf = meta_api.get("response_fields") or []
    entrys_nodes = _find_entrys(rf)
    collected: list[str] = []
    seen: set[str] = set()
    for en in entrys_nodes:
        for entry in _entry_children(en):
            desc = str(entry.get("description") or "")
            for tn in _TABLE_RE.findall(desc):
                if tn not in seen:
                    seen.add(tn)
                    collected.append(tn)
    return collected


__all__ = ["extract_scoped_table_names"]
