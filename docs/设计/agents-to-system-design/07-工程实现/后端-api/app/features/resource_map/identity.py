# -*- coding: utf-8 -*-
"""
resource_map · 叶对象键抽取。

作用：从 node.inputs / 注册文档.md 解析 form_id 等 object_keys（可空）。
业务关联：P-1b / op_hint 精确命中依赖叶键；无键则跳过对象级采（G10/A11）。
上游：ensure_leaf_resource_map。
下游：proposer / autofill / promote。
关联文档：FD §2.5 C1；§14（JSON 引号形态）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_KEY_NAMES = ("form_id", "object_code", "object_key", "FormId")


def _from_mapping(data: dict[str, Any]) -> dict[str, str]:
    """
    功能：从 dict 抽非空对象键。
    业务含义：优先 form_id；并存时可带 object_code/object_key。
    """
    out: dict[str, str] = {}
    for name in _KEY_NAMES:
        val = str(data.get(name) or "").strip()
        if not val:
            continue
        # 统一小写键名对外；FormId → form_id
        key = "form_id" if name.lower() == "formid" else name
        if key not in out:
            out[key] = val
    return out


def _from_register_md(text: str) -> dict[str, str]:
    """
    功能：解析注册文档中的对象键（JSON 引号优先，其次行式）。
    业务含义：样例叶为 JSON 码块；窄行式正则会抽空（§14）。
    """
    # 1) JSON 字段
    m = re.search(r'"(?:form_id|FormId|object_code|object_key)"\s*:\s*"([^"]+)"', text)
    if m:
        raw = m.group(0)
        if "object_code" in raw:
            return {"object_code": m.group(1)}
        if "object_key" in raw:
            return {"object_key": m.group(1)}
        return {"form_id": m.group(1)}
    # 2) 尝试整段 JSON 码块
    for block in re.findall(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, flags=re.I):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            got = _from_mapping(data)
            if got:
                return got
    # 3) 行式
    m2 = re.search(
        r"(?:form_id|FormId|object_code|object_key)\s*[:=]\s*`?([A-Za-z0-9_]+)`?",
        text,
    )
    if m2:
        return {"form_id": m2.group(1)}
    return {}


def extract_object_keys(node: dict[str, Any] | None, leaf_dir: Path | None) -> dict[str, str]:
    """
    功能：叶 object_keys 抽取（可返回空 dict）。
    业务含义：有则用于精确命中；无则合法，跳过对象级 P-1b。
    上游：ensure；下游：autofill/proposer/promote。
    """
    node = node if isinstance(node, dict) else {}
    inputs = node.get("inputs")
    if isinstance(inputs, str):
        try:
            inputs = json.loads(inputs)
        except json.JSONDecodeError:
            inputs = {}
    if isinstance(inputs, dict):
        got = _from_mapping(inputs)
        if got:
            return got
    # 注册文档
    if leaf_dir is not None:
        reg = Path(leaf_dir) / "注册文档.md"
        if reg.is_file():
            try:
                text = reg.read_text(encoding="utf-8")
            except OSError:
                text = ""
            got = _from_register_md(text)
            if got:
                return got
    return {}


__all__ = ["extract_object_keys"]
