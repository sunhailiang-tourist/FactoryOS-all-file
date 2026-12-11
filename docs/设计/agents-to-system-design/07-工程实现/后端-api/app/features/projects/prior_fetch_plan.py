# -*- coding: utf-8 -*-
"""
先验 · 渠道感知抓取计划（Resolve-then-Fetch）。

作用：按 channel 把候选 URL 解析为可精准抓取的 resolved_url + fetch_mode。
业务关联：架构落地-优化步骤-先验Agent渠道分类与爬虫结合方案.md。
上游：prior_library.fetch_url · prior_inbox.approve。
下游：raw HTTP / GitHub API / arw_crawler（browser_md）。
门禁：不内嵌三档 classify；official_pending 拒绝；noise 拒绝。
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

_GH_REPO_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/#?]+)/?$",
    re.I,
)
_GH_BLOB_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$",
    re.I,
)
_GT_REPO_RE = re.compile(
    r"^https?://(?:www\.)?gitee\.com/([^/]+)/([^/#?]+)/?$",
    re.I,
)
_GT_BLOB_RE = re.compile(
    r"^https?://(?:www\.)?gitee\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$",
    re.I,
)
_OPENAPI_NAME_RE = re.compile(
    r"(?:^|/)(openapi|swagger)\.(ya?ml|json)$",
    re.I,
)
_DOMAIN_MODEL_RE = re.compile(
    r"对象模型|domain[\s_-]?model|entity[\s_-]?model|主数据|单据模型",
    re.I,
)


@dataclass
class FetchPlan:
    """单次抓取计划。"""

    ok: bool
    source_url: str
    resolved_url: str
    channel: str
    fetch_mode: str  # raw_http | api_json | browser_md | rejected
    crawler_profile: str  # prune | bm25 | wait | none
    folder: str
    error: str | None = None
    detail: str | None = None
    needs_browser: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def infer_channel(url: str, channel: str | None = None) -> str:
    """功能：显式 channel 优先；否则按 host 推断。"""
    ch = str(channel or "").strip().lower()
    if ch in {"github", "gitee", "official", "openapi", "forum"}:
        return ch
    host = (urlparse(url).hostname or "").lower()
    if host in {"github.com", "www.github.com", "raw.githubusercontent.com", "api.github.com"}:
        return "github"
    if host in {"gitee.com", "www.gitee.com"}:
        return "gitee"
    return "official" if host else "unknown"


def folder_for_channel(
    channel: str | None, *, tier: str | None = None
) -> str:
    """
    功能：channel → 归档夹名（与 PriorDesk 渠道 Tab 1:1）。
    业务含义：GitHub 永远进 GitHub，不因 tier=aux 改道「辅助资料」。
    仅 channel=aux（或显式辅助）进「辅助资料」；tier 不再改夹名。
    """
    _ = tier  # 档位只影响默认可批，不改 Tab/夹映射
    ch = str(channel or "").strip().lower()
    return {
        "github": "GitHub",
        "gitee": "Gitee",
        "official": "官网",
        "openapi": "OpenAPI",
        "forum": "社区",
        "aux": "辅助资料",
    }.get(ch, "官网")


def folder_for_kind(kind: str | None) -> str:
    """兼容旧调用：kind 不再决定归档夹（请用 folder_for_channel）。"""
    _ = kind
    return "笔记"


def suggest_kind_from_text(*parts: str) -> str | None:
    """功能：标题/摘要启发 domain_model；否则 None。"""
    blob = " ".join(str(p or "") for p in parts)
    if _DOMAIN_MODEL_RE.search(blob):
        return "domain_model"
    return None


def resolve_fetch_plan(
    *,
    url: str,
    channel: str | None = None,
    tier: str | None = None,
    kind: str | None = None,
    search_keyword: str | None = None,
    official_pending: bool = False,
    candidate_kind: str | None = None,
) -> FetchPlan:
    """
    功能：生成 FetchPlan；不做实际网络抓取正文（api_json 解析 download_url 除外）。
    业务含义：预览/入库前唯一 Resolve 入口。
    """
    url_s = str(url or "").strip()
    kind_s = str(kind or candidate_kind or "").strip().lower() or "api_doc"
    ch_s = infer_channel(url_s, channel)
    folder = folder_for_channel(ch_s, tier=tier)
    kw = str(search_keyword or "").strip()

    if not re.match(r"^https?://", url_s, re.I):
        return FetchPlan(
            ok=False,
            source_url=url_s,
            resolved_url=url_s,
            channel=ch_s,
            fetch_mode="rejected",
            crawler_profile="none",
            folder=folder,
            error="invalid_url",
            detail="url 须为 http(s)",
            needs_browser=False,
        )

    if str(kind_s) == "noise" or str(candidate_kind or "").lower() == "noise":
        return FetchPlan(
            ok=False,
            source_url=url_s,
            resolved_url=url_s,
            channel=infer_channel(url_s, channel),
            fetch_mode="rejected",
            crawler_profile="none",
            folder=folder,
            error="noise_forbidden",
            detail="noise 禁止抓取",
            needs_browser=False,
        )

    if official_pending:
        return FetchPlan(
            ok=False,
            source_url=url_s,
            resolved_url=url_s,
            channel="official",
            fetch_mode="rejected",
            crawler_profile="none",
            folder=folder,
            error="official_pending",
            detail="官网域待确认：请先 confirm_official 后再抓取",
            needs_browser=False,
        )

    ch = infer_channel(url_s, channel)
    if ch == "openapi":
        return _resolve_openapi(url_s, folder=folder, keyword=kw)
    if ch == "github":
        return _resolve_github(url_s, folder=folder, as_openapi=False)
    if ch == "gitee":
        return _resolve_gitee(url_s, folder=folder)
    if ch == "forum":
        return FetchPlan(
            ok=True,
            source_url=url_s,
            resolved_url=url_s,
            channel="forum",
            fetch_mode="browser_md",
            crawler_profile="bm25" if kw else "prune",
            folder=folder,
            needs_browser=True,
        )
    # official / unknown
    return FetchPlan(
        ok=True,
        source_url=url_s,
        resolved_url=url_s,
        channel=ch if ch != "unknown" else "official",
        fetch_mode="browser_md",
        crawler_profile="bm25" if kw else "wait",
        folder=folder,
        needs_browser=True,
    )


def _resolve_github(url_s: str, *, folder: str, as_openapi: bool) -> FetchPlan:
    host = (urlparse(url_s).hostname or "").lower()
    if host == "raw.githubusercontent.com":
        return FetchPlan(
            ok=True,
            source_url=url_s,
            resolved_url=url_s,
            channel="openapi" if as_openapi else "github",
            fetch_mode="raw_http",
            crawler_profile="none",
            folder=folder,
            needs_browser=False,
        )

    m_blob = _GH_BLOB_RE.match(url_s)
    if m_blob:
        owner, repo, ref, path = m_blob.groups()
        repo = repo.removesuffix(".git")
        raw = f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}"
        return FetchPlan(
            ok=True,
            source_url=url_s,
            resolved_url=raw,
            channel="openapi" if as_openapi else "github",
            fetch_mode="raw_http",
            crawler_profile="none",
            folder=folder,
            needs_browser=False,
        )

    m_repo = _GH_REPO_RE.match(url_s.rstrip("/"))
    if m_repo:
        owner, repo = m_repo.groups()
        repo = repo.removesuffix(".git")
        if as_openapi:
            spec = _github_find_openapi_raw(owner, repo)
            if spec:
                return FetchPlan(
                    ok=True,
                    source_url=url_s,
                    resolved_url=spec,
                    channel="openapi",
                    fetch_mode="raw_http",
                    crawler_profile="none",
                    folder=folder,
                    needs_browser=False,
                )
        readme = _github_readme_download_url(owner, repo)
        if readme:
            return FetchPlan(
                ok=True,
                source_url=url_s,
                resolved_url=readme,
                channel="openapi" if as_openapi else "github",
                fetch_mode="raw_http",
                crawler_profile="none",
                folder=folder,
                needs_browser=False,
            )
        # API 失败：仍给出 HEAD README 猜测，raw_http 试；失败由执行层回退
        guess = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/README.md"
        return FetchPlan(
            ok=True,
            source_url=url_s,
            resolved_url=guess,
            channel="openapi" if as_openapi else "github",
            fetch_mode="raw_http",
            crawler_profile="none",
            folder=folder,
            needs_browser=False,
            detail="readme_api_miss_used_HEAD_guess",
        )

    # 其它 github URL（issues 等）→ browser 兜底
    return FetchPlan(
        ok=True,
        source_url=url_s,
        resolved_url=url_s,
        channel="github",
        fetch_mode="browser_md",
        crawler_profile="prune",
        folder=folder,
        needs_browser=True,
    )


def _resolve_gitee(url_s: str, *, folder: str) -> FetchPlan:
    m_blob = _GT_BLOB_RE.match(url_s)
    if m_blob:
        owner, repo, ref, path = m_blob.groups()
        repo = repo.removesuffix(".git")
        raw = f"https://gitee.com/{owner}/{repo}/raw/{ref}/{path}"
        return FetchPlan(
            ok=True,
            source_url=url_s,
            resolved_url=raw,
            channel="gitee",
            fetch_mode="raw_http",
            crawler_profile="none",
            folder=folder,
            needs_browser=False,
        )
    m_repo = _GT_REPO_RE.match(url_s.rstrip("/"))
    if m_repo:
        owner, repo = m_repo.groups()
        repo = repo.removesuffix(".git")
        # Gitee raw README 常见路径
        raw = f"https://gitee.com/{owner}/{repo}/raw/master/README.md"
        return FetchPlan(
            ok=True,
            source_url=url_s,
            resolved_url=raw,
            channel="gitee",
            fetch_mode="raw_http",
            crawler_profile="none",
            folder=folder,
            needs_browser=False,
            detail="gitee_master_readme_guess",
        )
    return FetchPlan(
        ok=True,
        source_url=url_s,
        resolved_url=url_s,
        channel="gitee",
        fetch_mode="browser_md",
        crawler_profile="prune",
        folder=folder,
        needs_browser=True,
    )


def _resolve_openapi(url_s: str, *, folder: str, keyword: str) -> FetchPlan:
    host = (urlparse(url_s).hostname or "").lower()
    if host in {"github.com", "www.github.com", "raw.githubusercontent.com"}:
        plan = _resolve_github(url_s, folder=folder, as_openapi=True)
        plan.channel = "openapi"
        return plan
    return FetchPlan(
        ok=True,
        source_url=url_s,
        resolved_url=url_s,
        channel="openapi",
        fetch_mode="browser_md",
        crawler_profile="bm25" if keyword else "prune",
        folder=folder,
        needs_browser=True,
    )


def _http_json(url: str, *, timeout: float = 20.0) -> Any:
    headers = {
        "User-Agent": "FactoryOS-ARW-PriorResolve/1.0",
        "Accept": "application/vnd.github+json",
    }
    if "api.github.com" in str(url):
        try:
            from adapters.github import resolve_github_token

            tok = resolve_github_token(project_id=None)
            if tok:
                headers["Authorization"] = f"Bearer {tok}"
        except Exception:  # noqa: BLE001
            pass
    req = Request(url, headers=headers, method="GET")
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read(2 * 1024 * 1024).decode("utf-8", errors="replace"))


def _github_readme_download_url(owner: str, repo: str) -> str | None:
    try:
        data = _http_json(f"https://api.github.com/repos/{owner}/{repo}/readme")
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict):
        return None
    dl = str(data.get("download_url") or "").strip()
    return dl or None


def _github_find_openapi_raw(owner: str, repo: str) -> str | None:
    """在默认分支根/常见路径找 openapi/swagger 文件。"""
    candidates = [
        "openapi.yaml",
        "openapi.yml",
        "openapi.json",
        "swagger.yaml",
        "swagger.yml",
        "swagger.json",
        "docs/openapi.yaml",
        "docs/swagger.json",
    ]
    # 先读 README API 拿 default branch
    ref = "HEAD"
    try:
        data = _http_json(f"https://api.github.com/repos/{owner}/{repo}/readme")
        if isinstance(data, dict):
            # download_url: .../raw/{ref}/README.md
            dl = str(data.get("download_url") or "")
            m = re.search(r"raw\.githubusercontent\.com/[^/]+/[^/]+/([^/]+)/", dl)
            if m:
                ref = m.group(1)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError):
        pass
    for path in candidates:
        raw = f"https://raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}"
        try:
            req = Request(raw, headers={"User-Agent": "FactoryOS-ARW-PriorResolve/1.0"}, method="GET")
            with urlopen(req, timeout=12) as resp:  # noqa: S310
                if resp.status == 200:
                    chunk = resp.read(64)
                    if chunk:
                        return raw
        except (HTTPError, URLError, TimeoutError, OSError):
            continue
    # tree 浅扫根目录
    try:
        tree = _http_json(
            f"https://api.github.com/repos/{owner}/{repo}/contents?ref={ref}"
        )
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
    if not isinstance(tree, list):
        return None
    for item in tree:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "")
        if _OPENAPI_NAME_RE.search(name) and item.get("download_url"):
            return str(item["download_url"])
    return None


def fetch_raw_text(url: str, *, timeout_sec: float = 30.0) -> dict[str, Any]:
    """
    功能：轻量 GET 文本（raw_http 模式）；成功返回 markdown 字段。
    """
    try:
        req = Request(
            url,
            headers={"User-Agent": "FactoryOS-ARW-PriorResolve/1.0", "Accept": "*/*"},
            method="GET",
        )
        with urlopen(req, timeout=float(timeout_sec)) as resp:  # noqa: S310
            raw = resp.read(2 * 1024 * 1024)
            ctype = (resp.headers.get("Content-Type") or "").lower()
        text = raw.decode("utf-8", errors="replace")
        if "html" in ctype and "<!DOCTYPE" in text[:200].upper():
            return {
                "ok": False,
                "url": url,
                "markdown": "",
                "error": "shell_rejected",
                "detail": "raw_http got html document",
                "engine": "raw_http",
            }
        if len(text.strip()) < 80:
            return {
                "ok": False,
                "url": url,
                "markdown": "",
                "error": "thin_content",
                "detail": f"chars={len(text.strip())}",
                "engine": "raw_http",
            }
        return {
            "ok": True,
            "url": url,
            "final_url": url,
            "markdown": text,
            "chars": len(text),
            "engine": "raw_http",
            "error": None,
            "detail": None,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "url": url,
            "markdown": "",
            "error": "crawl_failed",
            "detail": str(exc)[:300],
            "engine": "raw_http",
        }
