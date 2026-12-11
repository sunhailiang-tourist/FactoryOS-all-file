# -*- coding: utf-8 -*-
"""
GitHub 全局配置适配（Token · 限流探测）。

作用：先验台 GitHub 查找/爬取共用的工作区级凭证。
上游：settings API。下游：prior_github_adapter · prior_agent_search。
"""
from adapters.github.local_config import (
    clear_github_token,
    load_github_public,
    probe_github_token,
    resolve_github_token,
    save_github_local,
)

__all__ = [
    "clear_github_token",
    "load_github_public",
    "probe_github_token",
    "resolve_github_token",
    "save_github_local",
]
