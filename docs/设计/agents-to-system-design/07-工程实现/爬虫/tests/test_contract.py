# -*- coding: utf-8 -*-
"""FetchResult 合同字段单测。"""
from __future__ import annotations

from arw_crawler.contract import ENGINE, fail, ok_result


def test_ok_result_fields():
    d = ok_result("https://example.com", markdown="# Hi\n\nbody text here for length ok.")
    assert d["ok"] is True
    assert d["url"] == "https://example.com"
    assert d["engine"] == ENGINE
    assert d["error"] is None
    assert d["chars"] == len(d["markdown"])
    assert d["markdown"].startswith("# Hi")


def test_fail_result_fields():
    d = fail("https://x", error="shell_rejected", detail="html shell")
    assert d["ok"] is False
    assert d["markdown"] == ""
    assert d["chars"] == 0
    assert d["error"] == "shell_rejected"
    assert d["engine"] == ENGINE
