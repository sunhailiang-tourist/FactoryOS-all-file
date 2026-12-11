# -*- coding: utf-8 -*-
"""
爬虫引擎探活 / 拉起（热身）。

作用：供先验台在抓取前判断就绪；未就绪可 start 热身浏览器。
业务关联：用户门禁 — 死→弹窗拉起→loading→成功后再抓。
上游：prior HTTP status/start（常经子进程 RPC，须落盘 stamp 跨进程）。
下游：Crawl4AI / Playwright。
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
import os
import time
from pathlib import Path
from typing import Any

from arw_crawler.fetch import _prepare_crawl4ai_home

# 进程内态（同进程连调）；跨进程以 stamp 文件为准
_STATE: dict[str, Any] = {
    "ready": False,
    "last_error": None,
    "last_ok_at": None,
    "starting": False,
}

# 热身成功后 stamp 有效期（秒）；过期需再点拉起
_READY_TTL_SEC = 6 * 3600


def _stamp_path() -> Path:
    """就绪 stamp 路径（落在 crawl4ai home 旁）。"""
    _prepare_crawl4ai_home()
    base = Path(os.environ["CRAWL4_AI_BASE_DIRECTORY"])
    return base / "engine_ready.json"


def _read_ready_stamp() -> float | None:
    """读取 stamp 的 last_ok_at；无效则 None。"""
    p = _stamp_path()
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        ts = float(data.get("last_ok_at") or 0)
    except Exception:  # noqa: BLE001
        return None
    if ts <= 0:
        return None
    if time.time() - ts > _READY_TTL_SEC:
        return None
    return ts


def _write_ready_stamp(ok_at: float, *, error: str | None = None) -> None:
    """写入/清除就绪 stamp。"""
    p = _stamp_path()
    if error:
        try:
            if p.is_file():
                p.unlink()
        except OSError:
            pass
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps({"last_ok_at": ok_at, "engine": "crawl4ai+playwright"}, ensure_ascii=False),
        encoding="utf-8",
    )


def get_status() -> dict[str, Any]:
    """
    功能：只读探活（轻量：import + 跨进程 stamp）。
    返回：ready / status(up|down|starting) / engine / detail。
    """
    if _STATE.get("starting"):
        return {
            "ready": False,
            "status": "starting",
            "engine": "crawl4ai+playwright",
            "detail": "爬虫服务拉起中…",
            "last_error": _STATE.get("last_error"),
        }
    stamped = _read_ready_stamp()
    if _STATE.get("ready") or stamped is not None:
        ok_at = _STATE.get("last_ok_at") or stamped
        return {
            "ready": True,
            "status": "up",
            "engine": "crawl4ai+playwright",
            "detail": "爬虫服务就绪",
            "last_ok_at": ok_at,
            "last_error": None,
        }
    # 未热身：做一次轻量 import 探活（不启浏览器）
    try:
        _prepare_crawl4ai_home()
        import crawl4ai  # noqa: F401
        from playwright.sync_api import sync_playwright  # noqa: F401
    except Exception as exc:  # noqa: BLE001
        _STATE["last_error"] = str(exc)[:300]
        return {
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "detail": f"引擎不可用：{type(exc).__name__}",
            "last_error": _STATE["last_error"],
        }
    return {
        "ready": False,
        "status": "down",
        "engine": "crawl4ai+playwright",
        "detail": "爬虫服务未拉起（依赖已安装，待热身浏览器）",
        "last_error": _STATE.get("last_error"),
    }


async def _warmup_browser() -> None:
    """异步热身：启动 Chromium/本机 Chrome 通道并立刻关闭。"""
    from crawl4ai import AsyncWebCrawler, BrowserConfig

    cfg = BrowserConfig(
        browser_type="chromium",
        headless=True,
        chrome_channel="chrome",
        channel="chrome",
        verbose=False,
    )
    try:
        async with AsyncWebCrawler(config=cfg) as crawler:
            _ = crawler
    except TypeError:
        async with AsyncWebCrawler() as crawler:
            _ = crawler


def start_service(*, timeout_sec: float = 60.0) -> dict[str, Any]:
    """
    功能：拉起/热身爬虫服务（浏览器）；带 starting 态。
    返回：ok / ready / status / message。
    """
    if _STATE.get("starting"):
        return {
            "ok": False,
            "ready": False,
            "status": "starting",
            "engine": "crawl4ai+playwright",
            "message": "正在拉起中，请稍候",
            "detail": _STATE.get("last_error"),
        }

    _STATE["starting"] = True
    _STATE["ready"] = False
    try:
        _prepare_crawl4ai_home()
        os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")

        def _run() -> None:
            asyncio.run(_warmup_browser())

        try:
            asyncio.get_running_loop()
            running = True
        except RuntimeError:
            running = False

        if running:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(_run)
                fut.result(timeout=float(timeout_sec))
        else:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(_run)
                fut.result(timeout=float(timeout_sec))

        now = time.time()
        _STATE["ready"] = True
        _STATE["last_ok_at"] = now
        _STATE["last_error"] = None
        _write_ready_stamp(now)
        return {
            "ok": True,
            "ready": True,
            "status": "up",
            "engine": "crawl4ai+playwright",
            "message": "拉起成功",
            "detail": "爬虫服务已就绪",
        }
    except Exception as exc:  # noqa: BLE001
        _STATE["ready"] = False
        _STATE["last_error"] = str(exc)[:300]
        _write_ready_stamp(0, error=str(exc))
        return {
            "ok": False,
            "ready": False,
            "status": "down",
            "engine": "crawl4ai+playwright",
            "message": "拉起失败",
            "detail": _STATE["last_error"],
        }
    finally:
        _STATE["starting"] = False
