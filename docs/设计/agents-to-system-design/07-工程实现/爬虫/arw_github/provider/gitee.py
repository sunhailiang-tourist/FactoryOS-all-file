# -*- coding: utf-8 -*-
"""
Gitee Provider stub（接口在线 · 一期未实现）。

作用：占位，保证扩展点存在；调用即明确 NotImplemented。
业务关联：方案 §7。
"""
from __future__ import annotations

from typing import Any


class GiteeApiProvider:
    """功能：二期实现；一期拒绝。"""

    name = "gitee"

    def parse_repo_url(self, url: str) -> dict[str, str] | None:
        raise NotImplementedError("Gitee provider 二期实现")

    def get_repo_meta(self, owner: str, repo: str) -> dict[str, Any]:
        raise NotImplementedError("Gitee provider 二期实现")

    def get_tree(self, owner: str, repo: str, *, ref: str) -> list[dict[str, Any]]:
        raise NotImplementedError("Gitee provider 二期实现")

    def get_raw(self, owner: str, repo: str, path: str, *, ref: str) -> bytes:
        raise NotImplementedError("Gitee provider 二期实现")

    def download_zipball(
        self, owner: str, repo: str, *, ref: str, dest_path: str, max_bytes: int
    ) -> dict[str, Any]:
        raise NotImplementedError("Gitee provider 二期实现")
