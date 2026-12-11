# -*- coding: utf-8 -*-
"""
先验抓取 · 有价值外链扩抓 + 轻量分页。

作用：种子页正文里出现 API/Wiki/帮助/文档等链时，强制跟进抓取并拼进同一文档。
业务关联：应取尽取；禁止只留「相关资料」地址列表。
上游：prior_library.fetch_url（单次扩抓，禁止递归再扩）。
下游：_execute_fetch_plan（单页抓取）。
"""
from __future__ import annotations

import re
from typing import Any, Callable
from urllib.parse import urljoin, urlparse, urlunparse

# 正文/锚文命中则视为有价值、必须跟进
_VALUABLE_RE = re.compile(
    r"(?:"
    r"api|openapi|swagger|webapi|接口|文档|developer|devdocs|"
    r"wiki|help\.|帮助|/doc|ApiDoc|ApiHome|sdk|"
    r"手册|指南|reference|教程"
    r")",
    re.I,
)
# 社区类：可跟但优先级低于文档
_COMMUNITY_RE = re.compile(r"社区|forum|vip\.|community|bbs", re.I)
_MD_LINK_RE = re.compile(r"\[([^\]]{0,120})\]\((https?://[^)\s]+)\)")
_NEXT_RE = re.compile(
    r"(?:下一页|下页|next\s*page|\bnext\b|›|»)",
    re.I,
)

MAX_FOLLOW = 5
MAX_PAGES_PER_SEED = 3
PREVIEW_BODY_CHARS = 200_000


def _norm_url(url: str) -> str:
    """去 fragment，统一小写 host。"""
    try:
        p = urlparse(str(url or "").strip())
    except Exception:  # noqa: BLE001
        return str(url or "").strip()
    if not p.scheme or not p.netloc:
        return str(url or "").strip()
    host = p.hostname or p.netloc
    netloc = host.lower()
    if p.port and p.port not in (80, 443):
        netloc = f"{netloc}:{p.port}"
    path = p.path or "/"
    return urlunparse((p.scheme.lower(), netloc, path, "", p.query, ""))


def _compact_text(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def is_redundant_markdown(candidate: str, corpus: str) -> bool:
    """
    功能：扩抓正文是否与已有种子/已并入正文实质重复。
    业务含义：官网 TOC 多锚点会归一成同一 doku.php；若种子页已渲染同文，禁止再贴一遍。
    """
    c = (candidate or "").strip()
    b = (corpus or "").strip()
    if len(c) < 40 or not b:
        return False
    ha = {h.strip() for h in re.findall(r"^#{1,6}\s+(.+)$", c, re.M) if h.strip()}
    hb = {h.strip() for h in re.findall(r"^#{1,6}\s+(.+)$", b, re.M) if h.strip()}
    if len(ha) >= 2 and (len(ha & hb) / len(ha)) >= 0.5:
        return True
    cc, bb = _compact_text(c), _compact_text(b)
    if len(cc) >= 40 and cc in bb:
        return True
    for win in (cc[:400], cc[max(0, len(cc) // 2) : len(cc) // 2 + 400], cc[-400:]):
        if len(win) >= 60 and win in bb:
            return True
    return False


def score_link(title: str, url: str) -> int:
    """
    功能：外链价值分；>0 才跟进。
    业务含义：API/帮助/Wiki 优先；纯社区次之；无关键词跳过。
    """
    blob = f"{title} {url}"
    if _VALUABLE_RE.search(blob):
        return 10
    if _COMMUNITY_RE.search(blob):
        return 3
    return 0


def extract_valuable_links(
    markdown: str,
    *,
    base_url: str = "",
    limit: int = MAX_FOLLOW,
) -> list[dict[str, str]]:
    """
    功能：从 Markdown 抽有价值绝对 URL（去重、按分排序）。
    返回：[{"title","url","score"}…]
    """
    seen: set[str] = set()
    ranked: list[tuple[int, str, str]] = []
    for title, raw in _MD_LINK_RE.findall(markdown or ""):
        href = (raw or "").strip()
        if href.startswith("#") or "javascript:" in href.lower():
            continue
        if base_url and not href.startswith("http"):
            href = urljoin(base_url, href)
        if not href.startswith("http"):
            continue
        sc = score_link(title, href)
        if sc <= 0:
            continue
        key = _norm_url(href)
        if not key or key in seen:
            continue
        # 跳过纯图片
        if re.search(r"\.(png|jpe?g|gif|svg|webp|ico)(?:\?|$)", key, re.I):
            continue
        seen.add(key)
        ranked.append((sc, title.strip() or key, key))
    ranked.sort(key=lambda x: (-x[0], x[2]))
    out: list[dict[str, str]] = []
    for sc, title, url in ranked[: max(int(limit), 0)]:
        out.append({"title": title, "url": url, "score": str(sc)})
    return out


def extract_next_page_url(markdown: str, *, base_url: str = "") -> str | None:
    """功能：从正文找「下一页」类链接。"""
    for title, raw in _MD_LINK_RE.findall(markdown or ""):
        if not _NEXT_RE.search(title) and not _NEXT_RE.search(raw):
            continue
        href = raw.strip()
        if base_url and not href.startswith("http"):
            href = urljoin(base_url, href)
        if href.startswith("http"):
            return _norm_url(href)
    return None


def expand_valuable_documents(
    seed_markdown: str,
    *,
    seed_url: str,
    fetch_one: Callable[..., dict[str, Any]],
    search_keyword: str | None = None,
    timeout_sec: float = 45.0,
    max_follow: int = MAX_FOLLOW,
    max_pages: int = MAX_PAGES_PER_SEED,
) -> dict[str, Any]:
    """
    功能：对种子正文做有价值外链扩抓 + 每链有限分页，拼成一份 Markdown。
    fetch_one(url, timeout_sec=..., search_keyword=...) → {ok, markdown, ...}
    返回：{markdown, followed:[{url,title,ok,chars}], pages_extra}
    """
    seed = (seed_markdown or "").strip()
    parts: list[str] = [seed] if seed else []
    followed: list[dict[str, Any]] = []
    pages_extra = 0
    seed_norm = _norm_url(seed_url)
    seen: set[str] = {seed_norm} if seed_norm else set()

    targets = extract_valuable_links(seed, base_url=seed_url, limit=max_follow)
    for item in targets:
        url = item["url"]
        title = item["title"]
        if url in seen:
            continue
        seen.add(url)
        page_url: str | None = url
        page_i = 0
        section_chunks: list[str] = []
        ok_any = False
        while page_url and page_i < max_pages:
            page_i += 1
            if page_url in seen and page_i > 1:
                break
            seen.add(page_url)
            try:
                got = fetch_one(
                    page_url,
                    timeout_sec=timeout_sec,
                    search_keyword=search_keyword,
                )
            except Exception as exc:  # noqa: BLE001
                got = {"ok": False, "detail": str(exc)[:200]}
            md = str(got.get("markdown") or "").strip()
            if got.get("ok") and md:
                # 与种子或已并入块重合 → 跳过（典型：help 首页已含 doku 全文，再跟 TOC 链）
                corpus_so_far = "\n\n".join(parts + section_chunks)
                if is_redundant_markdown(md, corpus_so_far):
                    followed.append(
                        {
                            "url": page_url,
                            "title": title,
                            "ok": True,
                            "chars": 0,
                            "skipped": "duplicate_content",
                            "detail": "与已抓正文重复，未再次并入",
                        }
                    )
                    page_url = None
                    continue
                ok_any = True
                label = title if page_i == 1 else f"{title} · 第{page_i}页"
                section_chunks.append(
                    f"## 扩抓 · {label}\n\n> 来源：{page_url}\n\n{md}"
                )
                if page_i > 1:
                    pages_extra += 1
                nxt = extract_next_page_url(md, base_url=page_url)
                page_url = nxt if nxt and nxt not in seen else None
            else:
                followed.append(
                    {
                        "url": page_url,
                        "title": title,
                        "ok": False,
                        "chars": 0,
                        "detail": str(got.get("detail") or got.get("error") or "")[:200],
                    }
                )
                page_url = None
        if section_chunks:
            block = "\n\n---\n\n".join(section_chunks)
            parts.append(block)
            followed.append(
                {
                    "url": url,
                    "title": title,
                    "ok": ok_any,
                    "chars": sum(len(c) for c in section_chunks),
                    "pages": page_i,
                }
            )

    header = ""
    if followed:
        lines = [
            f"- [{'OK' if f.get('ok') else 'FAIL'}] {f.get('title')}: {f.get('url')}"
            for f in followed
        ]
        header = (
            "## 扩抓索引（有价值外链应取尽取）\n\n"
            + "\n".join(lines)
            + "\n\n---\n\n"
        )
    body = header + ("\n\n".join(parts) if parts else seed)
    return {
        "markdown": body,
        "followed": followed,
        "pages_extra": pages_extra,
        "followed_ok": sum(1 for f in followed if f.get("ok")),
    }
