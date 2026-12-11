# -*- coding: utf-8 -*-
"""
resource_map · 环境总闸配置。

作用：解析 ARW_RESOURCE_MAP_* 开关（默认：总线开、补料开、LLM 关）。
业务关联：G1 关闸 ≡ 未挂载。
上游：ensure_leaf_resource_map。
下游：autofill / proposer(LLM)。
关联文档：策略 §2；FD §7.1。
"""
from __future__ import annotations

import os

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"0", "false", "no", "off"})


def _env_flag(name: str, *, default: bool) -> bool:
    """
    功能：读布尔环境变量。
    业务含义：显式 0/false 关；显式 1/true 开；空则用默认。
    """
    raw = str(os.environ.get(name, "") or "").strip().lower()
    if raw in _TRUTHY:
        return True
    if raw in _FALSY:
        return False
    return default


def is_resource_map_enabled(project_id: str = "") -> bool:
    """
    功能：资料预处理总线总闸（默认开）。
    业务含义：关则 ensure 立即 skipped，无映射副作用（A1/G1）。
    参数 project_id：预留项目覆盖；当前仅读环境变量。
    """
    _ = project_id
    return _env_flag("ARW_RESOURCE_MAP_ENABLED", default=True)


def is_autofill_enabled(project_id: str = "") -> bool:
    """
    功能：P-1 补料旁路开关（默认开；总闸关则假）。
    业务含义：关则只 map 已有料，不 export/不采。
    """
    if not is_resource_map_enabled(project_id):
        return False
    return _env_flag("ARW_RESOURCE_MAP_AUTOFILL", default=True)


def is_llm_proposer_enabled(project_id: str = "") -> bool:
    """
    功能：LLM 辅助提议（默认关；仍须 Map 升格）。
    业务含义：开则允许 drafted_by=llm 候选，不得单独 validated（A13/G11）。
    """
    if not is_resource_map_enabled(project_id):
        return False
    return _env_flag("ARW_RESOURCE_MAP_LLM_PROPOSER", default=False)


__all__ = [
    "is_autofill_enabled",
    "is_llm_proposer_enabled",
    "is_resource_map_enabled",
]
