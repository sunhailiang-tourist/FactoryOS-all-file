# -*- coding: utf-8 -*-
"""
ARW 先验强爬包（Crawl4AI + Playwright）。

作用：对外导出 fetch_markdown / FetchResult。
"""
from arw_crawler.contract import ENGINE, FetchResult
from arw_crawler.fetch import fetch_markdown
from arw_crawler.service import get_status, start_service

__all__ = [
    "ENGINE",
    "FetchResult",
    "fetch_markdown",
    "get_status",
    "start_service",
]
