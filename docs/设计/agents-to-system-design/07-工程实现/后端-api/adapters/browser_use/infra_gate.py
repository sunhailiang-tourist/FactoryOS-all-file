"""
BrowserExplore InfraGate。

作用：CDP 可达性 + LLM HTTP 配置预检；失败直接诚实码。
业务关联：D1/D6 禁止空跑假绿。
上游：Port.start。
下游：SessionBroker（仅预检通过后）。
关联文档：PLAT-BU-v1.0.2 §5 M1。
"""

from __future__ import annotations

import os
from typing import Any
from urllib.request import Request, urlopen

from adapters.browser_use.config import CURSOR_PROVIDERS, DEFAULT_CURSOR_SHARED_MODEL
from adapters.browser_use.errors import (
    ExploreError,
    INFRA_CDP_UNAVAILABLE,
    LLM_UNAVAILABLE,
)


def _http_get(url: str, timeout: float = 1.5) -> bytes:
    req = Request(url, method="GET")
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return resp.read(256)


def check_cdp(cdp_url: str) -> dict[str, Any]:
    """
    功能：探测 CDP /json/version。

    失败：抛 ExploreError(infra_cdp_unavailable)。
    """
    ep = (cdp_url or "").strip().rstrip("/")
    if not ep:
        raise ExploreError(INFRA_CDP_UNAVAILABLE, "cdp_url 为空")
    try:
        body = _http_get(f"{ep}/json/version")
    except Exception as exc:  # noqa: BLE001
        raise ExploreError(
            INFRA_CDP_UNAVAILABLE,
            f"CDP 不可达: {ep}",
            data={"cdp_url": ep, "detail": str(exc)},
        ) from exc
    return {"cdp_url": ep, "probe_ok": True, "probe_bytes": len(body)}


def check_llm(llm: dict[str, Any]) -> dict[str, Any]:
    """
    功能：校验与 Cursor 共用的 BYOK / OpenAI 兼容端点。

    业务含义：provider=cursor 表示与 Cursor Settings 同一套 OPENAI_API_KEY；
    缺 key → llm_unavailable（Cursor 订阅私有模型不可直连）。
    """
    if not isinstance(llm, dict):
        raise ExploreError(LLM_UNAVAILABLE, "llm 配置不是对象")
    provider = str(llm.get("provider") or "cursor").strip().lower() or "cursor"
    if provider not in CURSOR_PROVIDERS:
        raise ExploreError(
            LLM_UNAVAILABLE,
            f"不支持的 llm.provider={provider!r}（须 cursor / openai_compatible，与 Cursor BYOK 共用）",
        )
    model = str(llm.get("model") or DEFAULT_CURSOR_SHARED_MODEL).strip() or DEFAULT_CURSOR_SHARED_MODEL
    api_key_env = str(llm.get("api_key_env") or "OPENAI_API_KEY").strip()
    api_key = str(llm.get("api_key") or os.environ.get(api_key_env) or "").strip()
    if not api_key:
        raise ExploreError(
            LLM_UNAVAILABLE,
            "缺少与 Cursor 共用的 BYOK：请设置 OPENAI_API_KEY"
            "（与 Cursor Settings → Models → OpenAI API Key 同一把）",
            data={"api_key_env": api_key_env, "provider": provider},
        )
    return {
        "provider": provider,
        "model": model,
        "api_key_env": api_key_env,
        "base_url": llm.get("base_url"),
        "reasoning": llm.get("reasoning") or "high",
        "has_api_key": True,
        "shared_with_cursor_byok": True,
    }


def preflight(spec: dict[str, Any]) -> dict[str, Any]:
    """
    功能：合并 CDP + LLM 预检。

    返回：infra 摘要 dict。
    """
    browser = spec.get("browser") or {}
    cdp = check_cdp(str(browser.get("cdp_url") or ""))
    llm = check_llm(dict(spec.get("llm") or {}))
    return {"cdp": cdp, "llm": llm}
