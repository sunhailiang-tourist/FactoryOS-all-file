# -*- coding: utf-8 -*-
"""
arw_github — GitHub 仓资产引擎（文档树 + zipball + 真实读文件）。

作用：先验 GitHub 渠道独立模块；与 arw_crawler 并列。
业务关联：GITHUB-仓资产全量落地方案.md。
上游：prior_github_adapter。
下游：GitHub API / 项目 .cache|library/GitHub。
"""
from arw_github.contract import GitHubBundleResult
from arw_github.fetch_bundle import (
    fetch_repo_bundle,
    read_file_from_bundle,
    repo_dir_name,
    try_load_cached_bundle,
)

__all__ = [
    "GitHubBundleResult",
    "fetch_repo_bundle",
    "read_file_from_bundle",
    "repo_dir_name",
    "try_load_cached_bundle",
]
