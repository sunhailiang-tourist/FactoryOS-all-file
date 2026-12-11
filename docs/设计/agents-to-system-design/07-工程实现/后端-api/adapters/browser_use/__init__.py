"""
adapters.browser_use — BrowserExplorePort 真适配（PLAT-BU-v1.0.2）。

作用：Chrome/CDP 自主摸路；结构化轨迹；REA 中转建仓。
业务关联：平台级 Job browser_explore；叶逆向默认介入。
上游：app.features.browser_explore · reverse_jobs。
下游：browser-use==1.0.2 · 叶盘 browser_use/v1/。
关联文档：02-技术架构/browser-use-Chrome自主摸路平台落地方案-2026-11-12.md。
"""

from __future__ import annotations

from adapters.browser_use.config import PINNED_BROWSER_USE_VERSION, feature_enabled
from adapters.browser_use.port import (
    cancel,
    fetch_artifact,
    kick_for_leaf,
    reap_stale_running_jobs,
    start,
    status,
    stop_all_running_on_shutdown,
)

__all__ = [
    "PINNED_BROWSER_USE_VERSION",
    "feature_enabled",
    "kick_for_leaf",
    "reap_stale_running_jobs",
    "start",
    "status",
    "cancel",
    "fetch_artifact",
    "stop_all_running_on_shutdown",
]
