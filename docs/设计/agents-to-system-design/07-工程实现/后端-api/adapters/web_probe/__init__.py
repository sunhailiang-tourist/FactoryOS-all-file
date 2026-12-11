"""
Web 可达探测 Adapter（V1）。

作用：校验目标系统 URL 可达；凭证非空则记为已提交（完整会话登录留给后续）。
业务关联：项目初始化双验通 · Web 通道。
上游：projects.service.probe。下游：urllib。
关联文档：产品设计-V1-项目地图HITL.md。
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from typing import Any


def probe_web(*, url: str, username: str, password: str, timeout: float = 8.0) -> dict[str, Any]:
    """
    探测 Web 目标。

    功能：HTTP GET 基址；区分不可达 / 鉴权字段缺失。
    业务含义：锁定被逆向系统入口，不代表业务会话已登录成功。
    上游：create_project。下游：无。
    返回：{reachable, latency_ms, credentials_present, http_status?}。
    """
    url = (url or "").strip()
    if not url:
        return {
            "reachable": False,
            "error": "url_empty",
            "credentials_present": False,
        }
    if not url.startswith(("http://", "https://")):
        return {
            "reachable": False,
            "error": "url_scheme",
            "credentials_present": bool(username and password),
        }
    creds = bool((username or "").strip() and (password or "").strip())
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "ARW-WebProbe/1"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200) or 200
            _ = resp.read(256)
        latency_ms = int((time.perf_counter() - t0) * 1000)
        ok = 200 <= int(status) < 500
        return {
            "reachable": ok,
            "latency_ms": latency_ms,
            "http_status": int(status),
            "credentials_present": creds,
            "auth_note": "v1_credentials_recorded" if creds else "credentials_missing",
        }
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        # 401/403 仍说明主机可达
        reachable = exc.code in (401, 403) or (400 <= exc.code < 500)
        return {
            "reachable": reachable,
            "latency_ms": latency_ms,
            "http_status": exc.code,
            "credentials_present": creds,
            "auth_note": "http_error",
        }
    except Exception as exc:  # noqa: BLE001 — 探测须吞并网络类异常
        return {
            "reachable": False,
            "latency_ms": int((time.perf_counter() - t0) * 1000),
            "error": type(exc).__name__,
            "credentials_present": creds,
        }


__all__ = ["probe_web"]
