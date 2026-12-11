# -*- coding: utf-8 -*-
"""
RepoAssetProvider 协议。

作用：GitHub / Gitee 可替换实现的统一接口（扩展在线）。
业务关联：方案 §7。
上游：fetch_bundle。
下游：具体 Provider。
"""
from __future__ import annotations

from typing import Any, Protocol


class RepoAssetProvider(Protocol):
    """功能：仓元数据 / 树 / 原始文件 / zipball。"""

    name: str

    def parse_repo_url(self, url: str) -> dict[str, str] | None:
        """返回 {owner, repo, kind: repo|blob, path?, ref?} 或 None。"""
        ...

    def get_repo_meta(self, owner: str, repo: str) -> dict[str, Any]:
        ...

    def get_tree(self, owner: str, repo: str, *, ref: str) -> list[dict[str, Any]]:
        ...

    def get_raw(
        self, owner: str, repo: str, path: str, *, ref: str
    ) -> bytes:
        ...

    def download_zipball(
        self, owner: str, repo: str, *, ref: str, dest_path: str, max_bytes: int
    ) -> dict[str, Any]:
        """流式下载到 dest_path；返回 {ok, bytes, detail?}。"""
        ...
