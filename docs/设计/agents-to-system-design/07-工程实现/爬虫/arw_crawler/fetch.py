# -*- coding: utf-8 -*-
"""
Crawl4AI + Playwright 同步抓取入口。

作用：URL → 可读 Markdown；壳页/失败返回 ok=false。
业务关联：落地方案 §6；先验 fetch_url 主路径。
上游：CLI · prior_library · rpc。
下游：Crawl4AI · shell_detect · contract。

能力要点（避免「只剩导航栏」）：
- wait/official：networkidle + 延迟 + 全页滚动，等 SPA/门户渲染
- 剔除页眉/顶栏/登录区等 chrome 选择器
- fit_markdown 优先；过短则回退清洗后的 raw（去重复导航链）
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import os
import re
from pathlib import Path
from typing import Any

from arw_crawler.contract import fail, ok_result
from arw_crawler.shell_detect import MIN_CHARS_DEFAULT, detect_shell

# 门户常见 chrome（金蝶开放平台等）；用 excluded_selector 在抓取阶段剔除
_DEFAULT_EXCLUDED_SELECTOR = ",".join(
    [
        "nav",
        "footer",
        "header",
        ".cdp-layout-header",
        ".cdp-topbar",
        ".cdp-home-menuleft",
        ".cdp-home-menu",
        ".cdp-login-region",
        ".cdp-unlogin-group",
        "#header",
        "#footer",
        ".site-header",
        ".site-footer",
        ".navbar",
        ".global-nav",
    ]
)

# 重复顶栏导航特征词（清洗 raw 时用）
_NAV_TOKENS = ("首页", "我的平台", "产品大厅", "API中心", "体验中心", "控制台", "登录", "注册")
_FIT_MIN_CHARS = 80


def _prepare_crawl4ai_home() -> None:
    """把 Crawl4AI 数据目录落到本包旁，避免写 ~/.crawl4ai 权限问题。"""
    if os.environ.get("CRAWL4_AI_BASE_DIRECTORY"):
        return
    home = Path(__file__).resolve().parents[1] / ".crawl4ai_home"
    home.mkdir(parents=True, exist_ok=True)
    os.environ["CRAWL4_AI_BASE_DIRECTORY"] = str(home)


def clean_markdown(text: str) -> str:
    """
    功能：清洗导航噪声 / 空图链，保留正文。
    业务含义：fit 为空时 raw 仍可用；去掉门户顶栏重复链接。
    """
    s = (text or "").replace("\r\n", "\n").strip()
    if not s:
        return ""
    # 空图/空链：[ ](url) / [![](...)](url)
    s = re.sub(r"\[\s*\]\([^)]+\)", "", s)
    s = re.sub(r"\[\!?\[[^\]]*\]\([^)]*\)\s*\]\([^)]+\)", "", s)
    lines: list[str] = []
    for line in s.split("\n"):
        stripped = line.strip()
        if not stripped:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        # 单行密集导航：含 ≥3 个顶栏词，或整行几乎全是 markdown 链接
        nav_hits = sum(1 for t in _NAV_TOKENS if t in stripped)
        link_count = len(re.findall(r"\[[^\]]+\]\([^)]+\)", stripped))
        plain = re.sub(r"\[[^\]]*\]\([^)]+\)", "", stripped).strip()
        if nav_hits >= 3 and link_count >= 3:
            continue
        if link_count >= 4 and len(plain) < 12:
            continue
        lines.append(stripped)
    # 压缩多余空行
    out: list[str] = []
    for line in lines:
        if line == "" and out and out[-1] == "":
            continue
        out.append(line)
    return "\n".join(out).strip()


def _extract_markdown(result: Any) -> tuple[str, str]:
    """
    从 Crawl4AI 结果取 fit_markdown 优先（够长才用），否则清洗 raw。
    返回：(markdown, raw_html)。
    """
    raw_html = ""
    html_attr = getattr(result, "html", None)
    if isinstance(html_attr, str):
        raw_html = html_attr
    elif html_attr is not None:
        raw_html = str(getattr(html_attr, "html", "") or html_attr or "")

    md_obj = getattr(result, "markdown", None)
    fit = ""
    raw_md = ""
    if md_obj is None:
        pass
    elif hasattr(md_obj, "fit_markdown") or hasattr(md_obj, "raw_markdown"):
        # Crawl4AI StringCompatibleMarkdown 是 str 子类，须先取属性再 fallback
        fit = (
            getattr(md_obj, "fit_markdown", None)
            or getattr(md_obj, "fit_raw_markdown", None)
            or getattr(result, "fit_markdown", None)
            or ""
        )
        raw_md = (
            getattr(md_obj, "raw_markdown", None)
            or getattr(md_obj, "markdown_with_citations", None)
            or str(md_obj)
            or ""
        )
        if not isinstance(fit, str):
            fit = str(fit or "")
        if not isinstance(raw_md, str):
            raw_md = str(raw_md or "")
    elif isinstance(md_obj, str):
        raw_md = md_obj
        fit = getattr(result, "fit_markdown", None) or ""
        if not isinstance(fit, str):
            fit = str(fit or "")
    else:
        fit = str(getattr(md_obj, "fit_markdown", None) or "")
        raw_md = str(md_obj or "")

    fit_s = clean_markdown(fit)
    raw_s = clean_markdown(raw_md)
    if len(fit_s) >= _FIT_MIN_CHARS:
        text = fit_s
    elif raw_s:
        text = raw_s
    else:
        text = fit_s
    return text, raw_html or ""


def _build_markdown_generator(*, profile: str, query: str | None) -> Any:
    """
    功能：按剖面构造 Markdown 生成器。
    profile: prune | bm25 | wait（wait 用 prune 过滤 + 运行配置等待）。
    """
    try:
        from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
    except Exception:  # noqa: BLE001
        return None

    content_filter = None
    prof = (profile or "prune").lower()
    if prof == "bm25" and query:
        try:
            from crawl4ai.content_filter_strategy import BM25ContentFilter

            content_filter = BM25ContentFilter(
                user_query=str(query),
                bm25_threshold=0.5,
            )
        except Exception:  # noqa: BLE001
            content_filter = None
    if content_filter is None:
        for factory in (
            lambda: __import__(
                "crawl4ai.content_filter_strategy", fromlist=["PruningContentFilterLXML"]
            ).PruningContentFilterLXML(
                threshold=0.4,
                threshold_type="fixed",
                min_word_threshold=20,
            ),
            lambda: __import__(
                "crawl4ai.content_filter_strategy", fromlist=["PruningContentFilter"]
            ).PruningContentFilter(threshold=0.45),
        ):
            try:
                content_filter = factory()
                break
            except Exception:  # noqa: BLE001
                content_filter = None
    try:
        if content_filter is not None:
            return DefaultMarkdownGenerator(content_filter=content_filter)
        return DefaultMarkdownGenerator()
    except Exception:  # noqa: BLE001
        return None


def _build_run_config(
    *,
    timeout_sec: float,
    profile: str,
    md_gen: Any,
) -> Any:
    """
    功能：组装 CrawlerRunConfig；wait/官方路径启用等待与 chrome 剔除。
    """
    from crawl4ai import CrawlerRunConfig

    prof = (profile or "prune").lower()
    need_wait = prof in {"wait", "bm25", "prune"}
    kwargs: dict[str, Any] = {
        "page_timeout": int(max(timeout_sec, 1) * 1000),
        "exclude_all_images": True,
        "remove_overlay_elements": True,
        "excluded_selector": _DEFAULT_EXCLUDED_SELECTOR,
        "word_count_threshold": 8,
    }
    if md_gen is not None:
        kwargs["markdown_generator"] = md_gen
    if need_wait:
        kwargs.update(
            {
                "wait_until": "networkidle",
                "delay_before_return_html": 1.5 if prof == "wait" else 0.8,
                "scan_full_page": True,
                "scroll_delay": 0.15,
            }
        )
    # 逐级降级：旧版 crawl4ai 可能不认部分字段
    keys = list(kwargs.keys())
    while True:
        try:
            return CrawlerRunConfig(**kwargs)
        except TypeError:
            if len(keys) <= 2:
                # 最少：timeout + markdown_generator
                minimal: dict[str, Any] = {
                    "page_timeout": kwargs["page_timeout"],
                }
                if md_gen is not None:
                    minimal["markdown_generator"] = md_gen
                try:
                    return CrawlerRunConfig(**minimal)
                except TypeError:
                    return CrawlerRunConfig()
            # 丢掉最后一个非核心键
            drop = None
            for k in reversed(keys):
                if k not in {"page_timeout", "markdown_generator"}:
                    drop = k
                    break
            if drop is None:
                return CrawlerRunConfig()
            keys.remove(drop)
            kwargs.pop(drop, None)


async def _arun(
    url: str,
    *,
    timeout_sec: float,
    profile: str = "prune",
    query: str | None = None,
) -> dict[str, Any]:
    """异步执行一次 Crawl4AI 抓取。"""
    # 勿指向空的本地 browsers 目录（会导致误找 headless_shell）
    pw = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
    if pw and not any(Path(pw).glob("chromium-*/**/*Chrome*")):
        os.environ.pop("PLAYWRIGHT_BROWSERS_PATH", None)

    _prepare_crawl4ai_home()
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig
    except ImportError as exc:
        return fail(url, error="engine_missing", detail=f"crawl4ai import: {exc}")

    md_gen = _build_markdown_generator(profile=profile, query=query)
    config = _build_run_config(
        timeout_sec=timeout_sec,
        profile=profile,
        md_gen=md_gen,
    )

    browser_cfg = None
    try:
        browser_cfg = BrowserConfig(
            browser_type="chromium",
            headless=True,
            chrome_channel="chrome",
            channel="chrome",
            verbose=False,
        )
    except Exception:  # noqa: BLE001
        browser_cfg = None

    last_exc: Exception | None = None
    result = None
    for attempt_cfg in (browser_cfg, None):
        try:
            if attempt_cfg is not None:
                async with AsyncWebCrawler(config=attempt_cfg) as crawler:
                    result = await crawler.arun(url=url, config=config)
            else:
                async with AsyncWebCrawler() as crawler:
                    result = await crawler.arun(url=url, config=config)
            last_exc = None
            break
        except TypeError:
            try:
                async with AsyncWebCrawler() as crawler:
                    result = await crawler.arun(url=url, config=config)
                last_exc = None
                break
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                break
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            continue

    if last_exc is not None or result is None:
        exc = last_exc or RuntimeError("no crawl result")
        err = str(exc).lower()
        if "playwright" in err or "browser" in err or "executable" in err:
            return fail(
                url,
                error="engine_missing",
                detail=str(exc)[:300],
            )
        return fail(url, error="crawl_failed", detail=str(exc)[:300])

    success = bool(getattr(result, "success", True))
    if not success:
        msg = getattr(result, "error_message", None) or "crawl4ai success=false"
        return fail(url, error="crawl_failed", detail=str(msg)[:300])

    markdown, raw_html = _extract_markdown(result)
    final_url = getattr(result, "redirected_url", None) or getattr(
        result, "url", None
    ) or url

    gate = detect_shell(
        markdown,
        raw_html=raw_html,
        min_chars=MIN_CHARS_DEFAULT,
    )
    if not gate.get("ok"):
        return fail(
            url,
            error=str(gate.get("error") or "shell_rejected"),
            detail=str(gate.get("detail") or "")[:300],
            final_url=str(final_url) if final_url else None,
        )

    return ok_result(url, markdown=markdown, final_url=str(final_url) if final_url else url)


def fetch_markdown(
    url: str,
    *,
    timeout_sec: float = 30.0,
    profile: str = "prune",
    query: str | None = None,
) -> dict[str, Any]:
    """
    功能：同步抓取 URL → 合同 dict。
    业务含义：先验预览/入库正文；失败 ok=false，禁止 raw HTML 成功。
    profile：prune|bm25|wait（无渠道语义）。
    """
    url_s = str(url or "").strip()
    if not url_s:
        return fail("", error="crawl_failed", detail="empty url")

    async def _runner() -> dict[str, Any]:
        return await _arun(
            url_s,
            timeout_sec=float(timeout_sec),
            profile=profile,
            query=query,
        )

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_runner())

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        fut = pool.submit(lambda: asyncio.run(_runner()))
        return fut.result(timeout=float(timeout_sec) + 60.0)
