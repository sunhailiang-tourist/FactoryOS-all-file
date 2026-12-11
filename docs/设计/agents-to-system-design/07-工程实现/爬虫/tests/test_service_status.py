# -*- coding: utf-8 -*-
"""爬虫探活 / 拉起合同（不真启浏览器）。"""
from __future__ import annotations

from arw_crawler import get_status, service


def test_get_status_shape():
    st = get_status()
    assert "ready" in st
    assert st["status"] in ("up", "down", "starting")
    assert st["engine"] == "crawl4ai+playwright"
    assert "detail" in st


def test_start_while_starting_rejected(monkeypatch):
    service._STATE["starting"] = True
    service._STATE["ready"] = False
    try:
        res = service.start_service(timeout_sec=1.0)
        assert res["ok"] is False
        assert res["status"] == "starting"
        assert "拉起" in res["message"]
    finally:
        service._STATE["starting"] = False
