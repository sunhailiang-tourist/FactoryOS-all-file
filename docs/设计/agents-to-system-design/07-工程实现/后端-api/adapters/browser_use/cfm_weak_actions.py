"""
CFM 弱动作词表（WP0）。

作用：识别「打开菜单/仅查看入口」等弱动作，禁止单独升 verified_ok。
业务关联：FD-BU-CFM §7.7 · AC-CFM-09。
上游：cfm_align 证据升降。
下游：FunctionMap evidence≤seen/attempted。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

# 平台通用弱动作子串（非业务专名）
WEAK_ACTION_SUBSTRINGS: tuple[str, ...] = (
    "打开菜单",
    "查看入口",
    "展开∨",
    "展开下拉",
    "切页签",
    "切换页签",
    "切回",
    "枚举 工具栏",
    "枚举工具栏",
    "打开系统入口",
    "点击顶部应用中心",
    "确认仍在",
    "验证tab",
    "验证 是否",
    "仅查看",
    "打开列表视图",
)


def is_weak_action(text: str | None) -> bool:
    """
    功能：判断 step intent/note 是否为弱动作。

    业务含义：弱动作最多 seen/attempted，不得 verified_ok。
    上游：Align。
    下游：bool。
    """
    raw = str(text or "").strip()
    if not raw:
        return False
    return any(s in raw for s in WEAK_ACTION_SUBSTRINGS)
