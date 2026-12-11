# -*- coding: utf-8 -*-
"""
抓取结果合同。

作用：FetchResult 稳定字段；与落地方案 §4 对齐。
上游：fetch / CLI。
下游：先验 prior_library.fetch_url。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


ENGINE = "crawl4ai+playwright"


@dataclass
class FetchResult:
    """对外抓取结果。"""

    ok: bool
    url: str
    final_url: str | None
    markdown: str
    engine: str = ENGINE
    chars: int = 0
    error: str | None = None
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """转为 JSON 合同 dict。"""
        d = asdict(self)
        d["chars"] = int(len(self.markdown) if self.markdown else 0)
        return d


def fail(
    url: str,
    *,
    error: str,
    detail: str | None = None,
    final_url: str | None = None,
) -> dict[str, Any]:
    """构造失败载荷。"""
    return FetchResult(
        ok=False,
        url=url,
        final_url=final_url,
        markdown="",
        chars=0,
        error=error,
        detail=(detail or "")[:300] or None,
    ).to_dict()


def ok_result(
    url: str,
    *,
    markdown: str,
    final_url: str | None = None,
) -> dict[str, Any]:
    """构造成功载荷。"""
    md = markdown or ""
    return FetchResult(
        ok=True,
        url=url,
        final_url=final_url or url,
        markdown=md,
        chars=len(md),
        error=None,
        detail=None,
    ).to_dict()
