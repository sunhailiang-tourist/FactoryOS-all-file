# -*- coding: utf-8 -*-
"""
Web-REA 项目/环境开关与分级配置。

作用：解析 `ARW_WEB_REA_*` 与项目级 `meta/web_rea/{project_id}.json`。
业务关联：REA-Web通用最强升级-执行文档-v2；锁定策略 46 CLI。
上游：web_orchestrate / reverse_jobs 插入点。
下游：仅开关与 tiers，不执行 REA CLI。

默认（2026-11-06 起）：
  · 开启 Web-REA（通用最强产出）
  · 档位 L0–L5 全开
  · vendor 默认空（零耦合；厂商插件须显式配置）
关闸：`ARW_WEB_REA_ENABLED=0` 或项目 `enabled: false`（不伤回退能力）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from app.platform.workspace import workspace_root

# 通用最强默认：全档；单步失败只记 reason，不假绿
DEFAULT_TIERS: frozenset[str] = frozenset({"L0", "L1", "L2", "L3", "L4", "L5"})
ALL_TIERS: frozenset[str] = frozenset({"L0", "L1", "L2", "L3", "L4", "L5"})

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"0", "false", "no", "off"})


def project_web_rea_path(project_id: str) -> Path:
    """
    功能：项目级 Web-REA 配置落盘路径。
    业务含义：可按项目覆盖全局默认（关闸或收窄 tiers）。
    """
    pid = str(project_id or "").strip() or "_unknown"
    return workspace_root() / "meta" / "web_rea" / f"{pid}.json"


def load_project_web_rea_settings(project_id: str) -> dict[str, Any]:
    """
    功能：读项目 web_rea.json；缺文件/坏 JSON → 空 dict。
    上游：is_web_rea_enabled / resolve_web_rea_tiers。
    """
    path = project_web_rea_path(project_id)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_project_web_rea_settings(project_id: str, settings: dict[str, Any]) -> Path:
    """
    功能：写入项目级开关（供运维/测试）；不入业务主路径。
    """
    path = project_web_rea_path(project_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(settings or {})
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def is_web_rea_enabled(project_id: str = "") -> bool:
    """
    功能：Web-REA 编排是否开启。
    优先级：环境变量显式 → 项目文件 enabled → **默认 True（通用最强）**。
    关闸：ARW_WEB_REA_ENABLED=0/false 或项目 enabled:false。
    """
    env = str(os.environ.get("ARW_WEB_REA_ENABLED", "") or "").strip().lower()
    if env in _TRUTHY:
        return True
    if env in _FALSY:
        return False
    cfg = load_project_web_rea_settings(project_id)
    if "enabled" in cfg:
        return bool(cfg.get("enabled"))
    return True


def resolve_web_rea_tiers(project_id: str = "") -> frozenset[str]:
    """
    功能：解析要跑的分级集合。
    优先级：ARW_WEB_REA_TIERS → 项目 tiers → DEFAULT_TIERS（全档）。
    """
    raw = str(os.environ.get("ARW_WEB_REA_TIERS", "") or "").strip()
    if not raw:
        cfg = load_project_web_rea_settings(project_id)
        tiers_val = cfg.get("tiers")
        if isinstance(tiers_val, str) and tiers_val.strip():
            raw = tiers_val.strip()
        elif isinstance(tiers_val, (list, tuple)):
            raw = ",".join(str(x) for x in tiers_val)
    if not raw:
        return DEFAULT_TIERS
    found: set[str] = set()
    for part in raw.replace(";", ",").split(","):
        token = part.strip().upper()
        if token in ALL_TIERS:
            found.add(token)
    return frozenset(found) if found else DEFAULT_TIERS


def resolve_cdp_endpoint_hint(project_id: str = "") -> str:
    """
    功能：可选 CDP 端点提示（项目配置或环境）。
    业务含义：不强制拉起 Chrome；仅编排器用。
    """
    env = str(os.environ.get("ARW_WEB_REA_CDP", "") or "").strip()
    if env:
        return env
    cfg = load_project_web_rea_settings(project_id)
    return str(cfg.get("cdp_endpoint") or "").strip()


def resolve_vendor(project_id: str = "") -> str:
    """
    功能：可选厂商插件名（如 kingdee）；空=零耦合主路径。
    """
    env = str(os.environ.get("ARW_WEB_REA_VENDOR", "") or "").strip().lower()
    if env:
        return env
    cfg = load_project_web_rea_settings(project_id)
    return str(cfg.get("vendor") or "").strip().lower()


__all__ = [
    "ALL_TIERS",
    "DEFAULT_TIERS",
    "is_web_rea_enabled",
    "load_project_web_rea_settings",
    "project_web_rea_path",
    "resolve_cdp_endpoint_hint",
    "resolve_vendor",
    "resolve_web_rea_tiers",
    "save_project_web_rea_settings",
]
