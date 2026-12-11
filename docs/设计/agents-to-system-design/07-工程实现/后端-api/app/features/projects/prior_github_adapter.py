# -*- coding: utf-8 -*-
"""
先验 · GitHub 仓资产薄适配。

作用：加载 arw_github、预览写 .cache、入库迁 library、读真实文件。
业务关联：GITHUB-仓资产全量落地方案 §3.4～§3.6；不伤其它 channel。
上游：prior_library.fetch_url · controller prior/github/file。
下游：爬虫/arw_github · prior_paths library_index。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any

from app.features.projects import prior_config
from app.features.projects.prior_paths import (
    library_root,
    prior_root_for_label,
    resolve_system_label,
)
from app.features.projects.prior_writer import PriorWriter
from app.platform.errors import ArwError


def _crawler_root() -> Path:
    return Path(__file__).resolve().parents[4] / "爬虫"


def ensure_arw_github_path() -> None:
    """功能：将 07-工程实现/爬虫 加入 sys.path（与 arw_crawler 同根）。"""
    root = _crawler_root()
    s = str(root)
    if root.is_dir() and s not in sys.path:
        sys.path.insert(0, s)


def _prior_root(project_id: str) -> Path:
    label = resolve_system_label(project_id)
    return prior_root_for_label(label, create=True)


def resolve_github_pack_dir(
    prior_root: Path, bundle: dict[str, Any]
) -> Path | None:
    """
    功能：按 bundle 自带路径解析含 `_repo.zip` 的仓包目录（入库真源）。
    业务含义：预览 JSON 里的 tree/zipball 元数据 ≠ 盘上文件；
    入库必须用 bundle.cache_rel_path / zipball.rel_path 等显式落点找齐，
    禁止只靠 owner/repo 猜一条路径就报「丢了」。
    """
    root = Path(prior_root).resolve()
    owner = str(bundle.get("owner") or "").strip()
    repo = str(bundle.get("repo") or "").strip()
    dirname = ""
    if owner and repo:
        try:
            ensure_arw_github_path()
            from arw_github import repo_dir_name  # type: ignore[import-not-found]

            dirname = repo_dir_name(owner, repo)
        except Exception:  # noqa: BLE001
            dirname = f"{owner}__{repo}"

    rels: list[str] = []
    for key in ("cache_rel_path", "library_rel_path"):
        v = str(bundle.get(key) or "").strip()
        if v:
            rels.append(v)
    zb = bundle.get("zipball") if isinstance(bundle.get("zipball"), dict) else {}
    zrel = str(zb.get("rel_path") or "").strip().replace("\\", "/")
    if zrel:
        if zrel.endswith("/_repo.zip"):
            rels.append(zrel[: -len("/_repo.zip")])
        else:
            rels.append(zrel)
    if dirname:
        # 约定落点 + 历史误写（曾落到 .cache/{dirname} 而非 .cache/github/）
        rels.extend(
            [
                f".cache/github/{dirname}",
                f"library/GitHub/{dirname}",
                f".cache/{dirname}",
            ]
        )

    seen: set[str] = set()
    for raw in rels:
        # 注意：禁止 str.lstrip("./")——会把 ".cache/..." 剥成 "cache/..."（字符集剥离）
        rel = str(raw or "").strip().replace("\\", "/")
        while rel.startswith("./"):
            rel = rel[2:]
        if rel.startswith("/"):
            rel = rel.lstrip("/")
        if not rel or rel in seen:
            continue
        seen.add(rel)
        cand = (root / rel).resolve()
        try:
            cand.relative_to(root)
        except ValueError:
            continue
        if cand.is_file() and cand.name == "_repo.zip":
            return cand.parent
        if cand.is_dir() and (cand / "_repo.zip").is_file():
            return cand
    return None


def annotate_bundle_disk(prior_root: Path, bundle: dict[str, Any]) -> dict[str, Any]:
    """
    功能：用盘上实况回写 zipball.present / cache_rel_path，避免预览谎称有仓包。
    """
    out = dict(bundle)
    hit = resolve_github_pack_dir(prior_root, out)
    zb = dict(out.get("zipball") or {}) if isinstance(out.get("zipball"), dict) else {}
    if hit is None:
        zb["present"] = False
        out["zipball"] = zb
        out["cache_pack_missing"] = True
        return out
    try:
        rel = str(hit.relative_to(Path(prior_root).resolve())).replace("\\", "/")
    except ValueError:
        rel = str(hit)
    zip_path = hit / "_repo.zip"
    zb["present"] = True
    zb["rel_path"] = f"{rel}/_repo.zip"
    zb["bytes"] = zip_path.stat().st_size if zip_path.is_file() else zb.get("bytes")
    out["zipball"] = zb
    out["cache_rel_path"] = rel
    out["cache_pack_missing"] = False
    return out


def _token_from_connect(project_id: str) -> str | None:
    """功能：项目 connect.env → 工作区 GitHub 配置 → 环境变量。"""
    try:
        from adapters.github import resolve_github_token

        return resolve_github_token(project_id=project_id)
    except Exception:  # noqa: BLE001
        try:
            from app.features.projects import prior_connect

            env = prior_connect.load_connect_env(project_id) or {}
            t = str(env.get("GITHUB_TOKEN") or env.get("GH_TOKEN") or "").strip()
            return t or None
        except Exception:  # noqa: BLE001
            return None


def _preview_payload_from_bundle(
    url: str, bundle: dict[str, Any], *, from_cache: bool = False
) -> dict[str, Any]:
    summary = str(bundle.get("markdown_summary") or "")
    preview = {
        "name": f"{bundle.get('owner')}__{bundle.get('repo')}",
        "folder": "GitHub",
        "mime": "application/x-arw-github-repo",
        "preview_kind": "github_repo",
        "bytes": int((bundle.get("zipball") or {}).get("bytes") or 0),
        "body_excerpt": summary[:200_000],
        "source_url": url,
        "resolved_url": bundle.get("resolved_url"),
        "channel": "github",
        "fetch_mode": "github_bundle",
        "github_bundle": bundle,
    }
    return {
        "enabled": True,
        "ok": True,
        "fetch_failed": False,
        "committed": False,
        "channel": "github",
        "fetch_mode": "github_bundle",
        "source_url": url,
        "resolved_url": bundle.get("resolved_url") or url,
        "github_bundle": bundle,
        "preview": preview,
        "expand": {"followed_ok": 0, "followed": [], "pages_extra": 0},
        "from_cache": bool(from_cache or bundle.get("from_cache")),
    }


def load_cached_preview_bundle(
    project_id: str,
    *,
    url: str,
) -> dict[str, Any] | None:
    """
    功能：只读已落盘 GitHub 仓包 → 预览 payload；绝不联网。
    业务含义：刷新/点列表回填专用；无 zip 返回 None（由调用方显示未爬取）。
    """
    flags = _prior_root(project_id) / "meta" / "flags.json"
    if not prior_config.library_api_enabled(flags_path=flags):
        return None
    ensure_arw_github_path()
    from arw_github import try_load_cached_bundle  # type: ignore[import-not-found]

    root = _prior_root(project_id)
    cache_github = root / ".cache" / "github"
    if not cache_github.is_dir():
        return None
    bundle = try_load_cached_bundle(
        url,
        cache_root=cache_github,
        cache_rel_prefix=".cache/github",
    )
    if not bundle or not bundle.get("ok"):
        return None
    return _preview_payload_from_bundle(url, bundle, from_cache=True)


def fetch_preview_bundle(
    project_id: str,
    *,
    url: str,
    kind: str | None = None,
    official_pending: bool = False,
    actor_id: str = "",
    force_refresh: bool = False,
) -> dict[str, Any]:
    """
    功能：人点爬取 → arw_github.fetch_repo_bundle → 项目 .cache/github。
    返回：与 fetch_url 预览对齐的 dict（含 github_bundle）。
    force_refresh=False 时优先复用已落盘仓包。
    """
    flags = _prior_root(project_id) / "meta" / "flags.json"
    if not prior_config.library_api_enabled(flags_path=flags):
        return {"enabled": False, "ok": False, "error": "prior_disabled"}

    ensure_arw_github_path()
    from arw_github import fetch_repo_bundle  # type: ignore[import-not-found]

    root = _prior_root(project_id)
    cache_github = root / ".cache" / "github"
    cache_github.mkdir(parents=True, exist_ok=True)

    token = _token_from_connect(project_id)
    bundle = fetch_repo_bundle(
        url,
        cache_root=cache_github,
        kind=kind,
        official_pending=bool(official_pending),
        token=token,
        cache_rel_prefix=".cache/github",
        force_refresh=bool(force_refresh),
    )
    # 限流提示：引导到侧栏「GitHub 配置」
    detail = str(bundle.get("detail") or "")
    if not bundle.get("ok") and "rate limit" in detail.lower():
        hint = (
            "请到侧栏「GitHub 配置」填写 Personal Access Token 后重试"
            if not token
            else "Token 仍触发限流：稍后再试或更换额度更高的 Token"
        )
        bundle = dict(bundle)
        bundle["detail"] = f"{detail} · {hint}"
    if not bundle.get("from_cache"):
        writer = PriorWriter(root)
        with writer.locked():
            writer.append_fetch_log(
                {
                    "url": url,
                    "ok": bool(bundle.get("ok")),
                    "error": bundle.get("error"),
                    "detail": bundle.get("detail"),
                    "channel": "github",
                    "fetch_mode": "github_bundle",
                    "actor_id": actor_id,
                    "owner": bundle.get("owner"),
                    "repo": bundle.get("repo"),
                }
            )

    if not bundle.get("ok"):
        return {
            "enabled": True,
            "ok": False,
            "fetch_failed": True,
            "error": bundle.get("error") or "github_bundle_failed",
            "detail": bundle.get("detail") or bundle.get("skip_reason"),
            "channel": "github",
            "fetch_mode": "github_bundle",
            "source_url": url,
            "resolved_url": bundle.get("resolved_url") or url,
            "github_bundle": bundle,
        }

    return _preview_payload_from_bundle(
        url, bundle, from_cache=bool(bundle.get("from_cache"))
    )


def commit_github_bundle(
    project_id: str,
    *,
    bundle: dict[str, Any],
    actor_id: str,
    tier: str | None = None,
    search_keyword: str | None = None,
) -> dict[str, Any]:
    """
    功能：.cache → library/GitHub/{owner}__{repo} + 单条 index（方案 §3.4）。
    """
    if not bundle.get("ok") or bundle.get("bundle_mode") != "full":
        raise ArwError("ARW_VALIDATION_ERROR", "github bundle 未就绪，无法入库")
    owner = str(bundle.get("owner") or "")
    repo = str(bundle.get("repo") or "")
    if not owner or not repo:
        raise ArwError("ARW_VALIDATION_ERROR", "bundle 缺 owner/repo")

    ensure_arw_github_path()
    from arw_github import repo_dir_name  # type: ignore[import-not-found]

    root = _prior_root(project_id)
    dirname = repo_dir_name(owner, repo)
    lib = library_root(root)
    dest = lib / "GitHub" / dirname
    dest.parent.mkdir(parents=True, exist_ok=True)

    # 1:1：用 bundle 自带路径找仓包；禁止入库时联网补抓（慢/限流/假丢）
    src_dir = resolve_github_pack_dir(root, bundle)
    if src_dir is None:
        expect = str(bundle.get("cache_rel_path") or f".cache/github/{dirname}")
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            f"勾选预览有元数据，但盘上找不到仓包 zip（期望 {expect}/_repo.zip）。"
            f"请回到查找步对该仓点「爬取数据」重新落包后再入库（入库只迁本地缓存）。",
        )

    writer = PriorWriter(root)
    with writer.locked():
        if src_dir != dest:
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(src_dir, dest)

        zip_path = dest / "_repo.zip"
        zbytes = zip_path.stat().st_size if zip_path.is_file() else 0
        zsha = hashlib.sha256(zip_path.read_bytes()).hexdigest() if zip_path.is_file() else ""

        bundle_out = dict(bundle)
        bundle_out["cache_rel_path"] = f"library/GitHub/{dirname}"
        bundle_out["library_rel_path"] = f"library/GitHub/{dirname}"
        if isinstance(bundle_out.get("zipball"), dict):
            bundle_out["zipball"] = {
                **bundle_out["zipball"],
                "rel_path": f"library/GitHub/{dirname}/_repo.zip",
                "bytes": zbytes,
            }
        doc_id = f"doc_gh_{uuid.uuid4().hex[:12]}"
        bundle_out["doc_id"] = doc_id
        from datetime import datetime, timezone

        bundle_out["committed_at"] = (
            datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        )
        (dest / "_meta.json").write_text(
            json.dumps(bundle_out, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        index = writer.read_index()
        folders = list(index.get("folders") or [])
        if not any(isinstance(f, dict) and f.get("name") == "GitHub" for f in folders):
            folders.append({"id": "f_github", "name": "GitHub", "system": False})
            index["folders"] = folders
        (lib / "GitHub").mkdir(parents=True, exist_ok=True)

        docs = [
            d
            for d in (index.get("docs") or [])
            if not (
                isinstance(d, dict)
                and d.get("folder") == "GitHub"
                and d.get("name") == dirname
            )
        ]
        doc = {
            "id": doc_id,
            "name": dirname,
            "folder": "GitHub",
            "kind": "github_repo",
            "rel_path": f"library/GitHub/{dirname}/_meta.json",
            "source_url": bundle.get("source_url") or bundle.get("resolved_url"),
            "resolved_url": bundle.get("resolved_url"),
            "channel": "github",
            "fetch_mode": "github_bundle",
            "tier": tier,
            "preview_kind": "github_repo",
            "mime": "application/x-arw-github-repo",
            "bytes": zbytes,
            "content_sha256": zsha,
            "approved": True,
            "search_keyword": search_keyword,
            "github": {
                "owner": owner,
                "repo": repo,
                "default_branch": bundle.get("default_branch"),
                "commit_sha": bundle.get("commit_sha"),
            },
            "created_at": bundle_out["committed_at"],
            "updated_at": bundle_out["committed_at"],
        }
        docs.append(doc)
        index["docs"] = docs
        writer.write_index(index)
        writer.append_approval(
            {
                "action": "approve_ingest_github_bundle",
                "doc_id": doc_id,
                "actor_id": actor_id,
                "owner": owner,
                "repo": repo,
            }
        )

    # 保留 .cache/github：查找步核对产物；重新入库只迁移、禁止因清缓存被迫重抓
    return {"enabled": True, "ok": True, "committed": True, "doc": doc, "github_bundle": bundle_out}


def read_repo_file(
    project_id: str,
    *,
    owner: str,
    repo: str,
    path: str,
    ref: str | None = None,
) -> dict[str, Any]:
    """功能：读 cache 或 library 下仓内真实文件（§3.5）。"""
    flags = _prior_root(project_id) / "meta" / "flags.json"
    if not prior_config.library_api_enabled(flags_path=flags):
        raise ArwError("ARW_VALIDATION_ERROR", "先验资料台未开启")

    ensure_arw_github_path()
    from arw_github import read_file_from_bundle, repo_dir_name  # type: ignore[import-not-found]

    root = _prior_root(project_id)
    dirname = repo_dir_name(owner, repo)
    lib_dir = root / "library" / "GitHub" / dirname
    cache_dir = root / ".cache" / "github" / dirname
    bundle_dir = lib_dir if lib_dir.is_dir() else cache_dir
    if not bundle_dir.is_dir():
        raise ArwError("ARW_NOT_FOUND", f"仓目录不存在：{owner}/{repo}")

    # 路径闸：禁止逃出 bundle_dir
    rel = str(path or "").replace("\\", "/").lstrip("/")
    if not rel or ".." in rel.split("/"):
        raise ArwError("ARW_VALIDATION_ERROR", "非法 path")

    return read_file_from_bundle(
        bundle_dir=bundle_dir,
        path=rel,
        owner=owner,
        repo=repo,
        ref=ref or "",
        token=_token_from_connect(project_id),
    )
