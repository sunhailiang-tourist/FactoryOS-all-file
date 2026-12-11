# -*- coding: utf-8 -*-
"""
仓树忽略规则。

作用：过滤无先验价值的路径（node_modules/.git 等）。
业务关联：方案 §4 ignore。
上游：fetch_bundle。
下游：tree_index。
"""
from __future__ import annotations

import re

_IGNORE_DIR_NAMES = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".idea",
    ".vscode",
    "target",
    "vendor",
}
_IGNORE_FILE_RE = re.compile(
    r"(?:^|/)"
    r"(?:\.DS_Store|Thumbs\.db|.*\.(?:pyc|pyo|class|o|obj|exe|dll|so|dylib))$",
    re.I,
)


def should_ignore_path(path: str) -> bool:
    """功能：路径是否应排除出可浏览树。"""
    parts = [p for p in str(path or "").replace("\\", "/").split("/") if p]
    if any(p in _IGNORE_DIR_NAMES for p in parts):
        return True
    if _IGNORE_FILE_RE.search("/".join(parts)):
        return True
    return False
