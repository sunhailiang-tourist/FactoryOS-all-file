# -*- coding: utf-8 -*-
"""
GitHub REST + codeload Provider。

作用：解析仓 URL、拉 meta/tree/raw/zipball。
业务关联：方案 §4 · GH-G3。
上游：fetch_bundle。
下游：api.github.com / codeload.github.com。
"""
from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from arw_github.limits import HTTP_TIMEOUT_SEC, ZIP_DOWNLOAD_TIMEOUT_SEC

_REPO_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/#?]+)/?$",
    re.I,
)
_BLOB_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$",
    re.I,
)
_TREE_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/]+)/tree/([^/]+)(?:/(.+))?$",
    re.I,
)


class GitHubApiProvider:
    """功能：GitHub 公开 API 仓资产访问。"""

    name = "github"

    def __init__(self, *, token: str | None = None, timeout_sec: float = HTTP_TIMEOUT_SEC):
        self.token = (token or os.environ.get("GITHUB_TOKEN") or "").strip() or None
        self.timeout_sec = float(timeout_sec)

    def parse_repo_url(self, url: str) -> dict[str, str] | None:
        """功能：仓/blob/tree URL → 结构化。"""
        u = str(url or "").strip()
        m = _BLOB_RE.match(u)
        if m:
            owner, repo, ref, path = m.groups()
            return {
                "owner": owner,
                "repo": repo.removesuffix(".git"),
                "kind": "blob",
                "ref": ref,
                "path": path,
            }
        m = _TREE_RE.match(u)
        if m:
            owner, repo, ref, path = m.groups()
            return {
                "owner": owner,
                "repo": repo.removesuffix(".git"),
                "kind": "repo",
                "ref": ref,
                "path": path or "",
            }
        m = _REPO_RE.match(u.rstrip("/"))
        if m:
            owner, repo = m.groups()
            return {
                "owner": owner,
                "repo": repo.removesuffix(".git"),
                "kind": "repo",
                "ref": "",
                "path": "",
            }
        return None

    def _headers(self, *, accept: str = "application/vnd.github+json") -> dict[str, str]:
        h = {
            "User-Agent": "FactoryOS-ARW-GitHubBundle/1.0",
            "Accept": accept,
        }
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def _get_json(self, url: str) -> Any:
        req = Request(url, headers=self._headers(), method="GET")
        with urlopen(req, timeout=self.timeout_sec) as resp:  # noqa: S310
            return json.loads(resp.read(8 * 1024 * 1024).decode("utf-8", errors="replace"))

    def get_repo_meta(self, owner: str, repo: str) -> dict[str, Any]:
        """功能：仓库元数据（default_branch 等）。"""
        data = self._get_json(f"https://api.github.com/repos/{owner}/{repo}")
        if not isinstance(data, dict):
            raise RuntimeError("repo_meta_invalid")
        return {
            "default_branch": str(data.get("default_branch") or "main"),
            "full_name": str(data.get("full_name") or f"{owner}/{repo}"),
            "description": str(data.get("description") or ""),
            "html_url": str(data.get("html_url") or f"https://github.com/{owner}/{repo}"),
            "size_kb": int(data.get("size") or 0),
        }

    def get_tree(self, owner: str, repo: str, *, ref: str) -> list[dict[str, Any]]:
        """功能：recursive git tree。"""
        qref = quote(ref, safe="")
        data = self._get_json(
            f"https://api.github.com/repos/{owner}/{repo}/git/trees/{qref}?recursive=1"
        )
        if not isinstance(data, dict):
            return []
        tree = data.get("tree")
        if not isinstance(tree, list):
            return []
        out: list[dict[str, Any]] = []
        for it in tree:
            if not isinstance(it, dict):
                continue
            out.append(
                {
                    "path": str(it.get("path") or ""),
                    "type": str(it.get("type") or ""),
                    "size": int(it.get("size") or 0),
                    "sha": str(it.get("sha") or ""),
                }
            )
        # commit sha：若 ref 是分支名，用 commit API
        return out

    def resolve_commit_sha(self, owner: str, repo: str, *, ref: str) -> str:
        """功能：分支/tag → commit sha。"""
        qref = quote(ref, safe="")
        try:
            data = self._get_json(
                f"https://api.github.com/repos/{owner}/{repo}/commits/{qref}"
            )
            if isinstance(data, dict) and data.get("sha"):
                return str(data["sha"])
        except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError):
            pass
        return ref

    def get_raw(self, owner: str, repo: str, path: str, *, ref: str) -> bytes:
        """功能：raw.githubusercontent.com 取文件字节。"""
        url = (
            f"https://raw.githubusercontent.com/{owner}/{repo}/"
            f"{quote(ref, safe='')}/{quote(path, safe='/')}"
        )
        req = Request(url, headers=self._headers(accept="*/*"), method="GET")
        with urlopen(req, timeout=self.timeout_sec) as resp:  # noqa: S310
            return resp.read(4 * 1024 * 1024)

    def download_zipball(
        self,
        owner: str,
        repo: str,
        *,
        ref: str,
        dest_path: str,
        max_bytes: int,
    ) -> dict[str, Any]:
        """功能：codeload zipball 流式落盘。"""
        url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{quote(ref, safe='')}"
        # 若 ref 已是 sha，改用 /zip/{sha}
        if re.fullmatch(r"[0-9a-f]{7,40}", ref, re.I):
            url = f"https://codeload.github.com/{owner}/{repo}/zip/{ref}"
        req = Request(url, headers=self._headers(accept="application/zip"), method="GET")
        total = 0
        try:
            with urlopen(req, timeout=ZIP_DOWNLOAD_TIMEOUT_SEC) as resp:  # noqa: S310
                with open(dest_path, "wb") as f:
                    while True:
                        chunk = resp.read(1024 * 256)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            f.close()
                            try:
                                os.remove(dest_path)
                            except OSError:
                                pass
                            return {
                                "ok": False,
                                "bytes": total,
                                "detail": f"zip 超过上限 {max_bytes} bytes",
                                "error": "zip_too_large",
                            }
                        f.write(chunk)
        except HTTPError as exc:
            # 回退：api zipball_url
            if exc.code in {404, 400}:
                return self._download_zipball_api(
                    owner, repo, ref=ref, dest_path=dest_path, max_bytes=max_bytes
                )
            return {"ok": False, "bytes": 0, "error": "http_error", "detail": str(exc)}
        except (URLError, TimeoutError, OSError) as exc:
            return {"ok": False, "bytes": 0, "error": "download_failed", "detail": str(exc)[:300]}
        return {"ok": True, "bytes": total}

    def _download_zipball_api(
        self,
        owner: str,
        repo: str,
        *,
        ref: str,
        dest_path: str,
        max_bytes: int,
    ) -> dict[str, Any]:
        url = f"https://api.github.com/repos/{owner}/{repo}/zipball/{quote(ref, safe='')}"
        req = Request(url, headers=self._headers(accept="application/vnd.github+json"), method="GET")
        total = 0
        try:
            with urlopen(req, timeout=ZIP_DOWNLOAD_TIMEOUT_SEC) as resp:  # noqa: S310
                with open(dest_path, "wb") as f:
                    while True:
                        chunk = resp.read(1024 * 256)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > max_bytes:
                            f.close()
                            try:
                                os.remove(dest_path)
                            except OSError:
                                pass
                            return {
                                "ok": False,
                                "bytes": total,
                                "detail": f"zip 超过上限 {max_bytes} bytes",
                                "error": "zip_too_large",
                            }
                        f.write(chunk)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            return {"ok": False, "bytes": 0, "error": "download_failed", "detail": str(exc)[:300]}
        return {"ok": True, "bytes": total}
