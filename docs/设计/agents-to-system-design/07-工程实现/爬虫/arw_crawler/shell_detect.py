# -*- coding: utf-8 -*-
"""
壳页 / 过短正文检测。

作用：拒绝跳转壳、GitHub HTML 壳、过短内容冒充可读文档。
业务关联：落地方案 §5；先验预览禁止 raw HTML 成功。
上游：fetch.py。
下游：FetchResult.error。
"""
from __future__ import annotations

import re
from typing import Any

# 默认最短可读正文
MIN_CHARS_DEFAULT = 80

# 前 N 行链接占比超阈 → 导航墙（门户 chrome）
_NAV_HEAD_LINES = 24
_NAV_LINK_RATIO = 0.62
_NAV_PHRASE_MIN = 4
_NAV_PHRASES = (
    "首页",
    "我的平台",
    "产品大厅",
    "API中心",
    "体验中心",
    "控制台",
    "登录",
    "注册",
    "补丁下载",
)

_DOCTYPE_RE = re.compile(r"<!DOCTYPE\s+html", re.I)
_IMPORTMAP_RE = re.compile(r"<script[^>]*type=[\"']importmap[\"']", re.I)
_LOCATION_RE = re.compile(
    r"document\.location|location\.href\s*=",
    re.I,
)
_BODY_TAG_RE = re.compile(r"<body\b", re.I)
_MD_LINK_RE = re.compile(r"\[[^\]]*\]\([^)]+\)")


def _nav_heavy(markdown: str) -> dict[str, Any] | None:
    """
    功能：检测门户导航墙（高链接密度 / 顶栏词堆叠）。
    返回：失败 dict 或 None=通过。
    """
    lines = [ln.strip() for ln in (markdown or "").splitlines() if ln.strip()]
    head = lines[:_NAV_HEAD_LINES]
    if len(head) < 4:
        return None
    link_lines = 0
    for ln in head:
        if _MD_LINK_RE.search(ln):
            plain = _MD_LINK_RE.sub("", ln).strip()
            if len(plain) < 24:
                link_lines += 1
    ratio = link_lines / max(len(head), 1)
    blob = "\n".join(head)
    phrase_hits = sum(1 for p in _NAV_PHRASES if p in blob)
    # 须同时偏高链接密度 + 顶栏词，避免误杀「产品列表」类正文
    if phrase_hits >= _NAV_PHRASE_MIN and ratio >= _NAV_LINK_RATIO:
        return {
            "ok": False,
            "error": "nav_heavy",
            "detail": f"link_line_ratio={ratio:.2f} nav_phrases={phrase_hits}",
        }
    return None


def detect_shell(
    markdown: str,
    *,
    raw_html: str | None = None,
    min_chars: int = MIN_CHARS_DEFAULT,
) -> dict[str, Any]:
    """
    功能：判定正文是否为壳页/过短/导航墙。
    返回：{"ok": True} 或 {"ok": False, "error": "...", "detail": "..."}。
    注意：raw_html 几乎总有 doctype，不能单凭 doctype 判失败；
    仅当 markdown 仍残留壳标记，或跳转壳+极短正文时拒绝。
    """
    md = markdown or ""
    html = raw_html or ""
    chars = len(md.strip())

    # S1：抽取后的 markdown 仍是 HTML 壳（DOCTYPE / importmap / 高密度标签）
    if _DOCTYPE_RE.search(md) or _IMPORTMAP_RE.search(md):
        return {
            "ok": False,
            "error": "shell_rejected",
            "detail": "markdown still contains html shell markers",
        }
    tag_density = len(re.findall(r"<[a-zA-Z][^>]*>", md))
    if tag_density > 20 and chars < max(min_chars * 4, 400):
        return {
            "ok": False,
            "error": "shell_rejected",
            "detail": f"markdown html tag_density={tag_density}",
        }

    # S2：raw_html 跳转壳 + markdown 极短
    if html and _LOCATION_RE.search(html) and chars < max(min_chars, 200):
        if (
            _BODY_TAG_RE.search(html)
            or chars < min_chars
            or "loadnc" in html.lower()
        ):
            return {
                "ok": False,
                "error": "shell_rejected",
                "detail": "redirect/location shell with thin body",
            }

    # S3：过短
    if chars < min_chars:
        return {
            "ok": False,
            "error": "thin_content",
            "detail": f"chars={chars} < min_chars={min_chars}",
        }

    # S4：门户导航墙（未洗净的 raw 顶栏）
    heavy = _nav_heavy(md)
    if heavy is not None:
        return heavy

    return {"ok": True}
