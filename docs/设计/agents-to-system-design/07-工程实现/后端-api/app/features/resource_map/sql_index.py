# -*- coding: utf-8 -*-
"""
resource_map · SQL 表清单索引。

作用：读完整sql库表结构/tables.json，提供 CI 存在性解析；禁止前缀族扫。
业务关联：table 升格；field_allowlist 取列。
上游：promote / pack。
下游：pack.sql_match / field_allowlist。
关联文档：FD §3.7；策略 §1.3；A3/A4。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.platform.workspace import SQL_SCHEMA_DIRNAME


def _schema_dir(project_root: Path) -> Path:
    return Path(project_root) / SQL_SCHEMA_DIRNAME


def load_table_names(project_root: Path) -> dict[str, str]:
    """
    功能：upper(TABLE_NAME) → 真实表名。
    业务含义：无 tables.json → 空 dict（不 mkdir、不假绿）。
    """
    path = _schema_dir(project_root) / "tables.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    names: list[str] = []
    if isinstance(data, list):
        for row in data:
            if isinstance(row, dict) and row.get("TABLE_NAME"):
                names.append(str(row["TABLE_NAME"]))
            elif isinstance(row, str):
                names.append(row)
    elif isinstance(data, dict):
        if isinstance(data.get("tables"), list):
            for row in data["tables"]:
                if isinstance(row, dict) and row.get("TABLE_NAME"):
                    names.append(str(row["TABLE_NAME"]))
                elif isinstance(row, str):
                    names.append(row)
        else:
            names.extend(str(k) for k in data.keys())
    return {n.upper(): n for n in names if n}


def resolve_existing(project_root: Path, name: str, *, index: dict[str, str] | None = None) -> str | None:
    """
    功能：CI 存在性 → 真实 TABLE_NAME；不存在返回 None。
    业务含义：**禁止** startswith 前缀凑表（A4）。
    """
    key = str(name or "").strip()
    if not key:
        return None
    idx = index if index is not None else load_table_names(project_root)
    return idx.get(key.upper())


def load_columns_for_tables(
    project_root: Path,
    tables: list[str],
    *,
    limit_per_table: int = 512,
) -> dict[str, list[str]]:
    """
    功能：按表取 COLUMN_NAME 列表（可截断）。
    业务含义：供 field_allowlist；巨表截断并交由调用方记 fields_truncated。
    """
    needed = {str(t).upper() for t in tables if t}
    if not needed:
        return {}
    path = _schema_dir(project_root) / "columns.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    out: dict[str, list[str]] = {}
    rows: list[Any]
    if isinstance(data, list):
        rows = data
    elif isinstance(data, dict) and isinstance(data.get("columns"), list):
        rows = data["columns"]
    else:
        return {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        tn = str(row.get("TABLE_NAME") or "")
        cn = str(row.get("COLUMN_NAME") or "")
        if not tn or not cn:
            continue
        if tn.upper() not in needed:
            continue
        bucket = out.setdefault(tn, [])
        if len(bucket) >= limit_per_table:
            continue
        bucket.append(cn)
    return out


def tables_digest(index: dict[str, str]) -> str:
    """功能：输入侧表清单摘要（指纹用）。"""
    return "\n".join(sorted(index.values()))


__all__ = [
    "load_columns_for_tables",
    "load_table_names",
    "resolve_existing",
    "tables_digest",
]
