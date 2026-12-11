# -*- coding: utf-8 -*-
"""壳页检测单测（无浏览器）。"""
from __future__ import annotations

from arw_crawler.shell_detect import detect_shell

KINGDEE_SHELL = """<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN">
<html><head><script>
function loadnc(){
  var p = window.location.pathname;
  document.location.href = "/K3Cloud/Open/home";
}
</script></head><body onload="loadnc()"></body></html>
"""

GITHUB_SHELL = """<!DOCTYPE html>
<html lang="en" data-color-mode="auto">
<head>
<meta charset="utf-8">
<script type="importmap">
{"imports":{"@github/example":"https://github.githubassets.com/assets/example.js"}}
</script>
<link rel="dns-prefetch" href="https://github.githubassets.com">
</head><body></body></html>
"""

GOOD_MD = """# 金蝶云星空 WebAPI 说明

## 鉴权

调用前需获取 SessionId，并在后续请求头中携带。

## 单据查询

使用 ExecuteBillQuery 查询销售订单字段与状态机说明，供对照 FormId。

## 保存

Save 接口用于提交单据，注意必填字段与版本号。
"""


def test_kingdee_redirect_shell_rejected():
    r = detect_shell("", raw_html=KINGDEE_SHELL)
    assert r["ok"] is False
    assert r["error"] == "shell_rejected"


def test_github_importmap_shell_rejected():
    r = detect_shell(GITHUB_SHELL[:200], raw_html=GITHUB_SHELL)
    assert r["ok"] is False
    assert r["error"] == "shell_rejected"


def test_good_markdown_ok():
    r = detect_shell(GOOD_MD)
    assert r["ok"] is True


def test_thin_content():
    r = detect_shell("short")
    assert r["ok"] is False
    assert r["error"] == "thin_content"


def test_nav_heavy_portal_rejected():
    noisy = (
        "开放平台\n"
        "[首页](https://a/1) [我的平台](https://a/2) [产品大厅](https://a/3) "
        "[API中心](https://a/4) [体验中心](https://a/5) [登录](https://a/6)\n"
        "[注册](https://a/7)\n"
        "[补丁下载](https://a/8)\n"
        "[更多](https://a/9)\n"
        "[链接A](https://a/10)\n"
        "[链接B](https://a/11)\n"
        "[链接C](https://a/12)\n"
    )
    r = detect_shell(noisy)
    assert r["ok"] is False
    assert r["error"] == "nav_heavy"
