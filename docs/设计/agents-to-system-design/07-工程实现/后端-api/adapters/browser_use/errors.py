"""
browser_use 诚实错误码。

作用：与 PLAT-BU ExploreTrace.error_code 对齐。
业务关联：BrowserExplore 失败不得假绿。
上游：infra_gate / phase_runner / port。
下游：TraceWriter · HTTP 信封。
关联文档：browser-use-Chrome自主摸路平台落地方案-2026-11-12.md §4.3。
"""

from __future__ import annotations

# 平台契约错误码（字符串钉死）
INFRA_CDP_UNAVAILABLE = "infra_cdp_unavailable"
INFRA_BROWSER_ATTACH_FAILED = "infra_browser_attach_failed"
LLM_UNAVAILABLE = "llm_unavailable"
EXPLORE_BUDGET_EXHAUSTED = "explore_budget_exhausted"
EXPLORE_PAGE_UNRESOLVED = "explore_page_unresolved"
EXPLORE_NO_CONTROLS = "explore_no_controls"
EXPLORE_AGENT_FAILED = "explore_agent_failed"
EXPLORE_CANCELLED = "explore_cancelled"
EXPLORE_DISABLED = "explore_disabled"
EXPLORE_CDP_BUSY = "explore_cdp_busy"
EXPLORE_LEAF_UNRESOLVED = "explore_leaf_unresolved"
EXPLORE_FEATURE_OFF = "explore_feature_off"


class ExploreError(Exception):
    """
    摸路可预期失败。

    功能：携带 error_code 供 TraceWriter / Port 落盘。
    参数：code · message · data。
    """

    def __init__(self, code: str, message: str, data: dict | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data or {}


_CODE_ZH: dict[str, str] = {
    INFRA_CDP_UNAVAILABLE: "本机调试浏览器（CDP）连不上，请确认 Chrome 已开远程调试端口",
    INFRA_BROWSER_ATTACH_FAILED: "已探测到 CDP，但未能附着到浏览器会话",
    LLM_UNAVAILABLE: "大模型不可用：请检查 adapters/browser_use/.env 的模型、地址与 API Key",
    EXPLORE_BUDGET_EXHAUSTED: "摸路步数/时限用尽，未跑完全部相位",
    EXPLORE_PAGE_UNRESOLVED: "未能打开或定位到目标功能页",
    EXPLORE_NO_CONTROLS: "页面控件枚举为空，摸路未拿到可用控件",
    EXPLORE_AGENT_FAILED: "摸路 Agent 执行失败",
    EXPLORE_CANCELLED: "摸路任务已取消",
    EXPLORE_DISABLED: "Browser-use 摸路功能已关闭",
    EXPLORE_CDP_BUSY: "调试浏览器正被其它摸路任务占用，请稍后再试",
    EXPLORE_LEAF_UNRESOLVED: "无法解析功能叶目录，请检查项目/模块/功能路径",
    EXPLORE_FEATURE_OFF: "Browser-use 摸路已显式关闭（ENABLED=0）",
}


def humanize_explore_error(code: str | None, note: str | None = None) -> str:
    """
    功能：把 error_code + note 转成界面可读中文。

    业务含义：禁止只甩英文码；限流等场景优先提炼 note 里的中文原话。
    """
    raw_note = str(note or "").strip()
    code_s = str(code or "").strip() or EXPLORE_AGENT_FAILED
    # 限流：智谱等会在 note 里带中文「使用上限」
    low = raw_note.lower()
    if (
        "modelratelimiterror" in low
        or "status_code: 429" in low
        or "rate limit" in low
        or "使用上限" in raw_note
        or "1308" in raw_note
    ):
        # 尽量抽出 message 原文
        tip = raw_note
        if "message" in raw_note and "使用上限" in raw_note:
            tip = raw_note[raw_note.find("已达到") :] if "已达到" in raw_note else raw_note
            tip = tip.rstrip("}'\") ")
        tip = tip.rstrip("。.")
        return f"大模型限流：{tip}。请等待额度重置，或更换模型/密钥后再点「启动真机摸路」。"
    base = _CODE_ZH.get(code_s) or f"摸路失败（{code_s}）"
    if raw_note and raw_note not in base:
        # note 过长截断
        short = raw_note if len(raw_note) <= 360 else raw_note[:360] + "…"
        return f"{base}。详情：{short}"
    return base

