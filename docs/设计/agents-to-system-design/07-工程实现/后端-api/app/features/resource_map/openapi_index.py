# -*- coding: utf-8 -*-
"""
resource_map · OpenAPI / webapi catalog 索引。

作用：扫描先验 library/OpenAPI，提供精确 form 命中与 ops 迭代。
业务关联：升格通道 OpenAPI；禁 path 当可调用 API。
上游：proposer / promote / autofill。
下游：pack.op_hints。
关联文档：FD §3.7；策略 §1.3。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.platform.workspace import PRIOR_DATA_DIRNAME


def _openapi_root(project_root: Path) -> Path:
    return Path(project_root) / PRIOR_DATA_DIRNAME / "library" / "OpenAPI"


def load_apis(project_root: Path) -> list[dict[str, Any]]:
    """
    功能：加载项目 OpenAPI/webapi.json 中全部 apis。
    业务含义：只读资料仓；文件坏损则跳过该文件。
    """
    root = _openapi_root(project_root)
    if not root.is_dir():
        return []
    out: list[dict[str, Any]] = []
    files = sorted(root.rglob("*.json"))
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and isinstance(data.get("apis"), list):
            for api in data["apis"]:
                if isinstance(api, dict):
                    row = dict(api)
                    row["_rel_path"] = str(path.relative_to(project_root))
                    out.append(row)
        elif isinstance(data, list):
            for api in data:
                if isinstance(api, dict):
                    row = dict(api)
                    row["_rel_path"] = str(path.relative_to(project_root))
                    out.append(row)
    return out


def has_exact_form(apis: list[dict[str, Any]], form_id: str) -> bool:
    """
    功能：catalog 是否精确命中对象键。
    业务含义：form_id 相等，或 business_meta.id 相等（实据 form_id 可为 null）。
    """
    fid = str(form_id or "").strip()
    if not fid:
        return False
    for api in apis:
        if str(api.get("form_id") or "") == fid:
            return True
        if api.get("kind") == "business_meta" and str(api.get("id") or "") == fid:
            return True
    return False


def iter_ops_for_form(apis: list[dict[str, Any]], form_id: str) -> list[dict[str, Any]]:
    """
    功能：返回某 form 的 form_operation 列表（精确 form_id）。
    业务含义：不含把 path 当 op；business_meta 不进 ops。
    """
    fid = str(form_id or "").strip()
    if not fid:
        return []
    return [
        a
        for a in apis
        if a.get("kind") == "form_operation" and str(a.get("form_id") or "") == fid
    ]


def iter_business_meta(apis: list[dict[str, Any]], object_key: str) -> list[dict[str, Any]]:
    """
    功能：按对象键取 business_meta（匹配 id 或 form_id）。
    业务含义：实据 id=对象键、form_id=null。
    """
    key = str(object_key or "").strip()
    if not key:
        return []
    return [
        a
        for a in apis
        if a.get("kind") == "business_meta"
        and (str(a.get("id") or "") == key or str(a.get("form_id") or "") == key)
    ]


def catalog_digest(apis: list[dict[str, Any]]) -> str:
    """
    功能：输入侧 OpenAPI 摘要（指纹用）。
    业务含义：api.id|form_id|kind 排序拼接。
    """
    rows = []
    for a in apis:
        rows.append(f"{a.get('id')}|{a.get('form_id')}|{a.get('kind')}")
    rows.sort()
    return "\n".join(rows)


__all__ = [
    "catalog_digest",
    "has_exact_form",
    "iter_business_meta",
    "iter_ops_for_form",
    "load_apis",
]
