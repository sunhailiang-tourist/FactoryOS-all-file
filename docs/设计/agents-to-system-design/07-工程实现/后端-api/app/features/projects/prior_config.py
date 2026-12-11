# -*- coding: utf-8 -*-
"""
先验资料台 · 功能旗解析（默认 off）。

作用：统一读取 `ARW_PRIOR_*` 与项目级 `先验资料数据/meta/flags.json`。
业务关联：架构落地-优化步骤-先验资料台S0b-API库真写盘.md §3；锁定策略 §2.2。
上游：prior HTTP / prior_library。
下游：仅布尔开关，不执行写盘。
绝对门禁：未显式开启必须 False（关旗 ≡ 现网无 prior 副作用）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"0", "false", "no", "off"})


def _env_bool(name: str) -> bool | None:
    """
    功能：解析环境变量三态。
    返回：True/False；未设置或非法 → None（交给下一级默认）。
    """
    raw = str(os.environ.get(name, "") or "").strip().lower()
    if not raw:
        return None
    if raw in _TRUTHY:
        return True
    if raw in _FALSY:
        return False
    return None


def load_project_prior_flags(flags_path: Path) -> dict[str, Any]:
    """
    功能：读项目 flags.json；缺文件/坏 JSON → 空 dict。
    业务含义：项目级可覆盖 env（仅当 env 未显式设定时）。
    """
    if not flags_path.is_file():
        return {}
    try:
        data = json.loads(flags_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _flag(name: str, *, flags: dict[str, Any], key: str) -> bool:
    """
    功能：单旗解析。
    优先级：env 显式 → flags.json 同名键 → 默认 False。
    """
    env = _env_bool(name)
    if env is not None:
        return env
    if key in flags:
        return bool(flags.get(key))
    return False


def is_prior_enabled(*, flags_path: Path | None = None) -> bool:
    """
    功能：总开关 ARW_PRIOR_ENABLED。
    业务含义：off 时 P0–P2 / prior API 全跳过写盘。
    """
    flags = load_project_prior_flags(flags_path) if flags_path else {}
    return _flag("ARW_PRIOR_ENABLED", flags=flags, key="enabled")


def is_prior_library_enabled(*, flags_path: Path | None = None) -> bool:
    """
    功能：资料台库 API 开关 ARW_PRIOR_LIBRARY（默认 off）。
    业务含义：蓝图「任一 off → library 关」——须 ENABLED ∧ LIBRARY。
    """
    flags = load_project_prior_flags(flags_path) if flags_path else {}
    if not is_prior_enabled(flags_path=flags_path):
        return False
    return _flag("ARW_PRIOR_LIBRARY", flags=flags, key="library")


def library_api_enabled(*, flags_path: Path | None = None) -> bool:
    """
    功能：HTTP/领域层统一入口——库 API 是否可读写真盘。
    """
    return is_prior_library_enabled(flags_path=flags_path)


def is_prior_agent_search_enabled(*, flags_path: Path | None = None) -> bool:
    """
    功能：Agent 真搜开关 ARW_PRIOR_AGENT_SEARCH（默认 off）。
    业务含义：须 ENABLED；不影响本地 upload / fetch-url。
    """
    flags = load_project_prior_flags(flags_path) if flags_path else {}
    if not is_prior_enabled(flags_path=flags_path):
        return False
    return _flag("ARW_PRIOR_AGENT_SEARCH", flags=flags, key="agent_search")


def is_prior_r1_consume_enabled(*, flags_path: Path | None = None) -> bool:
    """
    功能：R1 只读 hypotheses（默认 off）。
    """
    flags = load_project_prior_flags(flags_path) if flags_path else {}
    if not is_prior_enabled(flags_path=flags_path):
        return False
    return _flag("ARW_PRIOR_R1_CONSUME", flags=flags, key="r1_consume")


def is_prior_ct_inject_enabled(*, flags_path: Path | None = None) -> bool:
    """
    功能：R5 CT 注入 confirmed 规则（默认 off）。
    """
    flags = load_project_prior_flags(flags_path) if flags_path else {}
    if not is_prior_enabled(flags_path=flags_path):
        return False
    return _flag("ARW_PRIOR_CT_INJECT", flags=flags, key="ct_inject")


def search_fixture_mode() -> bool:
    """
    功能：单测夹具搜（不联网）。ARW_PRIOR_SEARCH_FIXTURE=1。
    """
    return _env_bool("ARW_PRIOR_SEARCH_FIXTURE") is True
