# -*- coding: utf-8 -*-
"""
先验 · 爬虫探活/拉起 HTTP 领域封装。

作用：status / start 对接 arw_crawler（优先爬虫 .venv 子进程 RPC）。
上游：controller。
下游：arw_crawler（07-工程实现/爬虫）。
"""
from __future__ import annotations

from typing import Any

from app.features.projects import prior_config, prior_library
from app.features.projects.prior_paths import flags_json_path, prior_root_for_label, resolve_system_label
from app.platform.errors import ArwError


def _flags_path(project_id: str):
    label = resolve_system_label(project_id)
    return flags_json_path(prior_root_for_label(label, create=False))


def crawler_status(project_id: str) -> dict[str, Any]:
    """功能：探活爬虫引擎。"""
    _ = project_id
    if prior_library._crawler_venv_python() is not None:
        st = prior_library._run_crawler_rpc(["status"], timeout_sec=45.0)
        st["enabled"] = True
        return st
    try:
        prior_library._ensure_arw_crawler_path()
        from arw_crawler import get_status  # type: ignore[import-not-found]
    except Exception as exc:  # noqa: BLE001
        return {
            "enabled": True,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "detail": f"无法加载爬虫包：{exc}",
            "last_error": str(exc)[:300],
        }
    st = get_status()
    st["enabled"] = True
    return st


def crawler_start(project_id: str, *, actor_id: str) -> dict[str, Any]:
    """功能：拉起/热身爬虫；返回 message 供前端「拉起成功」。"""
    flags = _flags_path(project_id)
    if not prior_config.library_api_enabled(flags_path=flags):
        raise ArwError("ARW_VALIDATION_ERROR", "先验资料台未开启，无法拉起爬虫")
    _ = actor_id
    if prior_library._crawler_venv_python() is not None:
        res = prior_library._run_crawler_rpc(
            ["start", "--timeout", "90"],
            timeout_sec=120.0,
        )
        res["enabled"] = True
        if "message" not in res:
            res["message"] = "拉起成功" if res.get("ready") or res.get("ok") else "拉起失败"
        return res
    try:
        prior_library._ensure_arw_crawler_path()
        from arw_crawler import start_service  # type: ignore[import-not-found]
    except Exception as exc:  # noqa: BLE001
        return {
            "enabled": True,
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "message": "拉起失败",
            "detail": str(exc)[:300],
        }
    res = start_service(timeout_sec=90.0)
    res["enabled"] = True
    return res
