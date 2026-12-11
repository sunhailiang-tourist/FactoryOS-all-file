# -*- coding: utf-8 -*-
"""
GitHub 仓资产配额常量。

作用：集中可调上限，禁止散落魔法数。
业务关联：GITHUB-仓资产全量落地方案 §4.1 · D3。
上游：fetch_bundle · read_file。
下游：无。
"""
from __future__ import annotations

import os

MAX_ZIP_BYTES = int(os.environ.get("ARW_GITHUB_MAX_ZIP_BYTES", str(512 * 1024 * 1024)))
MAX_TREE_ENTRIES = int(os.environ.get("ARW_GITHUB_MAX_TREE_ENTRIES", "8000"))
MAX_PREVIEW_FILE_BYTES = int(os.environ.get("ARW_GITHUB_MAX_PREVIEW_FILE_BYTES", str(2 * 1024 * 1024)))
MAX_MATERIALIZE_FILES = int(os.environ.get("ARW_GITHUB_MAX_MATERIALIZE_FILES", "80"))
HTTP_TIMEOUT_SEC = float(os.environ.get("ARW_GITHUB_HTTP_TIMEOUT_SEC", "60"))
ZIP_DOWNLOAD_TIMEOUT_SEC = float(os.environ.get("ARW_GITHUB_ZIP_TIMEOUT_SEC", "600"))
