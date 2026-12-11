# -*- coding: utf-8 -*-
"""有价值外链扩抓单测（无浏览器）。"""
from __future__ import annotations


def test_extract_valuable_kingdee_related():
    from app.features.projects.prior_expand import extract_valuable_links

    md = """
## 相关资料
* [金蝶云星空 API 文档](https://openapi.open.kingdee.com/ApiDoc)
* [金蝶云星空 Wiki](https://help.open.kingdee.com)
* [金蝶云星空 社区](https://vip.kingdee.com/?productId=1)
* [无关首页](https://example.com/)
"""
    links = extract_valuable_links(md, base_url="https://github.com/x/y")
    urls = [x["url"] for x in links]
    assert any("openapi.open.kingdee.com/ApiDoc" in u for u in urls)
    assert any("help.open.kingdee.com" in u for u in urls)
    assert any("vip.kingdee.com" in u for u in urls)
    assert not any(u.rstrip("/").endswith("example.com") for u in urls)


def test_expand_fetches_and_merges():
    from app.features.projects.prior_expand import expand_valuable_documents

    seed = "demo\n[API 文档](https://openapi.open.kingdee.com/ApiDoc)\n"

    def fetch_one(url, **kwargs):
        return {"ok": True, "markdown": f"# Body for {url}\n\n接口说明。"}

    out = expand_valuable_documents(
        seed,
        seed_url="https://github.com/a/b",
        fetch_one=fetch_one,
    )
    assert "扩抓索引" in out["markdown"]
    assert "openapi.open.kingdee.com/ApiDoc" in out["markdown"]
    assert out["followed_ok"] >= 1
    assert "Body for https://openapi.open.kingdee.com/ApiDoc" in out["markdown"]


def test_extract_next_page():
    from app.features.projects.prior_expand import extract_next_page_url

    md = "内容\n[下一页](https://help.example.com/p?page=2)\n"
    assert extract_next_page_url(md) == "https://help.example.com/p?page=2"


def test_expand_skips_duplicate_wiki_body():
    """种子已含 doku 全文时，再跟 TOC→doku.php 不得二次并入。"""
    from app.features.projects.prior_expand import expand_valuable_documents

    body = (
        "# 1 综述\n\n欢迎使用金蝶AI星空产品！\n\n"
        "## 2 产品特性\n\n### 2.1 产品适用性\n\naaa\n\n"
        "### 2.2 产品理念\n\nbbb\n\n"
        "### 2.3 特性\n\nccc\n"
    )
    seed = (
        body
        + "\n[1 综述](https://help.open.kingdee.com/dokuwiki/doku.php#%E7%BB%BC%E8%BF%B0)\n"
        + "[2 产品特性](https://help.open.kingdee.com/dokuwiki/doku.php#feat)\n"
    )

    def fetch_one(url, **kwargs):
        return {"ok": True, "markdown": body}

    out = expand_valuable_documents(
        seed,
        seed_url="https://help.open.kingdee.com/",
        fetch_one=fetch_one,
    )
    # 索引可记跳过；正文不得出现两份「欢迎使用」
    assert out["markdown"].count("欢迎使用金蝶AI星空产品") == 1
    assert any(f.get("skipped") == "duplicate_content" for f in out["followed"])


def test_fragment_links_dedupe_to_one_url():
    from app.features.projects.prior_expand import extract_valuable_links

    md = """
[1 综述](https://help.open.kingdee.com/dokuwiki/doku.php#a)
[2 特性](https://help.open.kingdee.com/dokuwiki/doku.php#b)
[帮助手册](https://help.open.kingdee.com/dokuwiki/doku.php#c)
"""
    links = extract_valuable_links(md, base_url="https://help.open.kingdee.com/")
    assert len(links) == 1
    assert links[0]["url"].endswith("/dokuwiki/doku.php")
