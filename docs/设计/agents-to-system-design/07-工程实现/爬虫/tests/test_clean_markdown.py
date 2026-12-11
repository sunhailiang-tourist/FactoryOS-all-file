# -*- coding: utf-8 -*-
"""Markdown 导航噪声清洗单测（无浏览器）。"""
from __future__ import annotations

from arw_crawler.fetch import clean_markdown


def test_strips_nav_link_row():
    noisy = (
        "开放平台\n"
        "[首页](https://open.kingdee.com/a) "
        "[我的平台](https://open.kingdee.com/b) "
        "[产品大厅](https://open.kingdee.com/c) "
        "[API中心](https://open.kingdee.com/d) "
        "[体验中心](https://open.kingdee.com/e)\n"
        "金蝶云星空开放平台\n"
        "站在平台之巅，让数据驱动未来\n"
    )
    out = clean_markdown(noisy)
    assert "我的平台" not in out
    assert "金蝶云星空开放平台" in out
    assert "数据驱动未来" in out


def test_strips_empty_image_links():
    raw = "正文\n[ ](https://x/a.png)\n[![](https://x/b.png)](https://x/c)\n尾巴"
    out = clean_markdown(raw)
    assert "正文" in out and "尾巴" in out
    assert "https://x/a.png" not in out
