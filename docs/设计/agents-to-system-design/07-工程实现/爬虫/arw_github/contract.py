# -*- coding: utf-8 -*-
"""
GitHub 仓资产 JSON 合同。

作用：GitHubBundleResult / 读文件结果的稳定序列化。
业务关联：方案 §3.1 · §3.5。
上游：fetch_bundle · adapter。
下游：PriorDesk preview.github_bundle。
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class TreeNode:
    """功能：仓内一个文件或目录节点。"""

    name: str
    path: str
    type: str  # file | dir
    size: int = 0
    sha: str = ""
    previewable: bool = True
    language: str = ""
    children: list[TreeNode] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "name": self.name,
            "path": self.path,
            "type": self.type,
            "size": self.size,
            "sha": self.sha,
            "previewable": self.previewable,
            "language": self.language,
        }
        if self.type == "dir":
            d["children"] = [c.to_dict() for c in self.children]
        return d


@dataclass
class GitHubBundleResult:
    """功能：一次仓资产抓取的完整合同。"""

    ok: bool
    engine: str = "arw_github"
    provider: str = "github"
    source_url: str = ""
    resolved_url: str = ""
    owner: str = ""
    repo: str = ""
    default_branch: str = ""
    eligible_full_bundle: bool = False
    bundle_mode: str = "skipped"  # full | skipped
    skip_reason: str | None = None
    cache_rel_path: str = ""
    library_rel_path: str = ""
    commit_sha: str = ""
    tree: dict[str, Any] = field(default_factory=dict)
    files_materialized: list[dict[str, Any]] = field(default_factory=list)
    zipball: dict[str, Any] = field(default_factory=dict)
    markdown_summary: str = ""
    error: str | None = None
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def language_for_path(path: str) -> str:
    """功能：按扩展名猜语言标签。"""
    lower = path.lower()
    mapping = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".tsx": "tsx",
        ".jsx": "jsx",
        ".java": "java",
        ".go": "go",
        ".rs": "rust",
        ".md": "markdown",
        ".json": "json",
        ".yaml": "yaml",
        ".yml": "yaml",
        ".xml": "xml",
        ".html": "html",
        ".css": "css",
        ".sql": "sql",
        ".sh": "shell",
        ".cs": "csharp",
    }
    for ext, lang in mapping.items():
        if lower.endswith(ext):
            return lang
    return "text"


_IMAGE_EXT = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".bmp",
    ".ico",
}


def is_previewable_image(path: str) -> bool:
    """功能：是否适合图片预览（查/库两侧共用）。"""
    lower = str(path or "").lower()
    return any(lower.endswith(ext) for ext in _IMAGE_EXT)


def image_mime_for_path(path: str) -> str:
    """功能：图片 path → MIME。"""
    lower = str(path or "").lower()
    if lower.endswith(".png"):
        return "image/png"
    if lower.endswith(".jpg") or lower.endswith(".jpeg"):
        return "image/jpeg"
    if lower.endswith(".gif"):
        return "image/gif"
    if lower.endswith(".webp"):
        return "image/webp"
    if lower.endswith(".svg"):
        return "image/svg+xml"
    if lower.endswith(".bmp"):
        return "image/bmp"
    if lower.endswith(".ico"):
        return "image/x-icon"
    return "application/octet-stream"


def is_probably_text(path: str) -> bool:
    """功能：是否适合当文本预览。"""
    lower = path.lower()
    binary_ext = {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".pdf",
        ".zip",
        ".gz",
        ".tar",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".class",
        ".jar",
        ".wasm",
    }
    return not any(lower.endswith(e) for e in binary_ext)
