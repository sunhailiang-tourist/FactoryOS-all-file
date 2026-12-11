# -*- coding: utf-8 -*-
"""
全量资格闸。

作用：人点爬取即全量；仅拒 noise / official_pending（D2）。
业务关联：方案 §0.3 · §0.4。
上游：fetch_bundle。
下游：无。
"""
from __future__ import annotations

from typing import Any


def evaluate_eligible(
    *,
    kind: str | None = None,
    official_pending: bool = False,
) -> dict[str, Any]:
    """
    功能：判定是否允许全量 bundle。
    返回：{eligible: bool, skip_reason: str|None}
    """
    if str(kind or "").strip().lower() == "noise":
        return {"eligible": False, "skip_reason": "noise_forbidden"}
    if official_pending:
        return {"eligible": False, "skip_reason": "official_pending"}
    return {"eligible": True, "skip_reason": None}
