# -*- coding: utf-8 -*-
"""
仓资产编排：gate → meta → tree → zipball → 文档物化 → 读文件。

作用：人点爬取的唯一编排入口；写 .cache/github/{owner}__{repo}/。
业务关联：方案 §4 · D1/D5。
上游：prior_github_adapter / CLI。
下游：provider · tree_index · 本地 zip。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any

from arw_github.contract import (
    GitHubBundleResult,
    image_mime_for_path,
    is_previewable_image,
    is_probably_text,
    language_for_path,
)
from arw_github.gate import evaluate_eligible
from arw_github.limits import (
    MAX_MATERIALIZE_FILES,
    MAX_PREVIEW_FILE_BYTES,
    MAX_ZIP_BYTES,
)
from arw_github.provider.github import GitHubApiProvider
from arw_github.tree_index import build_tree

_DOC_NAME_RE = re.compile(
    r"(?:^|/)(?:README[^/]*|LICENSE[^/]*|CHANGELOG[^/]*|CONTRIBUTING[^/]*)$",
    re.I,
)
_DOC_PATH_RE = re.compile(
    r"(?:^|/)(?:docs?/|documentation/).*|/(?:openapi|swagger)\.(?:ya?ml|json)$",
    re.I,
)


def repo_dir_name(owner: str, repo: str) -> str:
    """功能：磁盘目录名 owner__repo。"""
    safe = lambda s: re.sub(r"[^\w.\-]+", "_", s)[:64]
    return f"{safe(owner)}__{safe(repo)}"


def _dest_dir(cache_root: Path, owner: str, repo: str) -> Path:
    root = Path(cache_root)
    if root.name == "github" and root.parent.name == ".cache":
        return root / repo_dir_name(owner, repo)
    if (root / ".cache" / "github").exists() or root.name == "先验资料数据":
        return root / ".cache" / "github" / repo_dir_name(owner, repo)
    return root / repo_dir_name(owner, repo)


def try_load_cached_bundle(
    url: str,
    *,
    cache_root: str | Path,
    cache_rel_prefix: str = ".cache/github",
) -> dict[str, Any] | None:
    """
    功能：若 .cache 已有完整仓包（_meta.json + _repo.zip）则直接回填，不访问网络。
    """
    provider = GitHubApiProvider(token=None)
    parsed = provider.parse_repo_url(url)
    if not parsed:
        return None
    owner, repo = parsed["owner"], parsed["repo"]
    dest = _dest_dir(Path(cache_root), owner, repo)
    meta_path = dest / "_meta.json"
    zip_path = dest / "_repo.zip"
    if not meta_path.is_file() or not zip_path.is_file():
        return None
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or not data.get("ok"):
        return None
    out = dict(data)
    out["from_cache"] = True
    out["cache_rel_path"] = (
        f"{cache_rel_prefix.rstrip('/')}/{repo_dir_name(owner, repo)}"
    )
    if isinstance(out.get("zipball"), dict):
        z = dict(out["zipball"])
        z["present"] = True
        z["bytes"] = zip_path.stat().st_size
        z["rel_path"] = f"{out['cache_rel_path']}/_repo.zip"
        out["zipball"] = z
    return out


def fetch_repo_bundle(
    url: str,
    *,
    cache_root: str | Path,
    kind: str | None = None,
    official_pending: bool = False,
    token: str | None = None,
    cache_rel_prefix: str = ".cache/github",
    force_refresh: bool = False,
) -> dict[str, Any]:
    """
    功能：抓取仓资产到 cache_root/{owner}__{repo}/，返回 GitHubBundleResult dict。
    cache_root：通常为 先验资料数据/.cache/github 的父级（先验资料数据根）或直接 .cache/github。
    force_refresh=False 时优先复用已有 zip+_meta。
    """
    if not force_refresh:
        hit = try_load_cached_bundle(
            url, cache_root=cache_root, cache_rel_prefix=cache_rel_prefix
        )
        if hit:
            return hit

    provider = GitHubApiProvider(token=token)
    parsed = provider.parse_repo_url(url)
    if not parsed:
        return GitHubBundleResult(
            ok=False,
            source_url=url,
            error="invalid_github_url",
            detail="无法解析为 github.com owner/repo",
            bundle_mode="skipped",
        ).to_dict()

    owner, repo = parsed["owner"], parsed["repo"]
    gate = evaluate_eligible(kind=kind, official_pending=official_pending)
    cache_rel = f"{cache_rel_prefix.rstrip('/')}/{repo_dir_name(owner, repo)}"
    library_rel = f"library/GitHub/{repo_dir_name(owner, repo)}"

    if not gate["eligible"]:
        return GitHubBundleResult(
            ok=False,
            source_url=url,
            owner=owner,
            repo=repo,
            eligible_full_bundle=False,
            bundle_mode="skipped",
            skip_reason=str(gate.get("skip_reason") or "gated"),
            cache_rel_path=cache_rel,
            library_rel_path=library_rel,
            error="bundle_skipped",
            detail=str(gate.get("skip_reason")),
        ).to_dict()

    # blob 单文件：仍拉仓全量（人点即全量）；path 记入 summary
    blob_hint = parsed.get("path") if parsed.get("kind") == "blob" else ""

    try:
        meta = provider.get_repo_meta(owner, repo)
    except Exception as exc:  # noqa: BLE001
        return GitHubBundleResult(
            ok=False,
            source_url=url,
            owner=owner,
            repo=repo,
            error="repo_meta_failed",
            detail=str(exc)[:300],
            bundle_mode="skipped",
            cache_rel_path=cache_rel,
            library_rel_path=library_rel,
        ).to_dict()

    branch = str(parsed.get("ref") or meta.get("default_branch") or "main")
    if parsed.get("kind") == "blob" and parsed.get("ref"):
        branch = parsed["ref"]
    try:
        commit_sha = provider.resolve_commit_sha(owner, repo, ref=branch)
    except Exception:  # noqa: BLE001
        commit_sha = branch

    try:
        flat = provider.get_tree(owner, repo, ref=commit_sha)
    except Exception as exc:  # noqa: BLE001
        return GitHubBundleResult(
            ok=False,
            source_url=url,
            owner=owner,
            repo=repo,
            default_branch=branch,
            commit_sha=commit_sha,
            error="tree_failed",
            detail=str(exc)[:300],
            bundle_mode="skipped",
            cache_rel_path=cache_rel,
            library_rel_path=library_rel,
        ).to_dict()

    tree = build_tree(flat)

    dest = _dest_dir(Path(cache_root), owner, repo)
    # 重新爬取：整目录覆盖，禁止残留旧物化文件/额外副本
    if force_refresh and dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)

    zip_path = dest / "_repo.zip"
    z = provider.download_zipball(
        owner,
        repo,
        ref=commit_sha if re.fullmatch(r"[0-9a-f]{7,40}", commit_sha, re.I) else branch,
        dest_path=str(zip_path),
        max_bytes=MAX_ZIP_BYTES,
    )
    if not z.get("ok"):
        return GitHubBundleResult(
            ok=False,
            source_url=url,
            resolved_url=meta.get("html_url") or url,
            owner=owner,
            repo=repo,
            default_branch=branch,
            commit_sha=commit_sha,
            eligible_full_bundle=True,
            bundle_mode="skipped",
            skip_reason=str(z.get("error") or "zip_failed"),
            cache_rel_path=cache_rel,
            library_rel_path=library_rel,
            tree=tree,
            error=str(z.get("error") or "zip_failed"),
            detail=str(z.get("detail") or "")[:500],
        ).to_dict()

    materialized = _materialize_docs(
        provider, owner, repo, ref=commit_sha, flat=flat, dest=dest
    )

    summary_lines = [
        f"# {owner}/{repo}",
        "",
        f"- branch: `{branch}`",
        f"- commit: `{commit_sha[:12]}`",
        f"- files(in tree): {tree.get('file_count')}",
        f"- zip_bytes: {z.get('bytes')}",
        f"- description: {meta.get('description') or '—'}",
    ]
    if blob_hint:
        summary_lines.append(f"- focus_blob: `{blob_hint}`")
    summary_lines.append("")
    readme_body = ""
    for m in materialized:
        if str(m.get("path") or "").upper().startswith("README"):
            p = dest / str(m["path"])
            if p.is_file():
                readme_body = p.read_text(encoding="utf-8", errors="replace")[:8000]
            break
    if readme_body:
        summary_lines.extend(["## README", "", readme_body])

    result = GitHubBundleResult(
        ok=True,
        source_url=url,
        resolved_url=str(meta.get("html_url") or f"https://github.com/{owner}/{repo}"),
        owner=owner,
        repo=repo,
        default_branch=branch,
        eligible_full_bundle=True,
        bundle_mode="full",
        cache_rel_path=cache_rel,
        library_rel_path=library_rel,
        commit_sha=commit_sha,
        tree=tree,
        files_materialized=materialized,
        zipball={
            "present": True,
            "rel_path": f"{cache_rel}/_repo.zip",
            "bytes": int(z.get("bytes") or 0),
            "content_type": "application/zip",
        },
        markdown_summary="\n".join(summary_lines),
    )
    meta_path = dest / "_meta.json"
    meta_path.write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return result.to_dict()


def _materialize_docs(
    provider: GitHubApiProvider,
    owner: str,
    repo: str,
    *,
    ref: str,
    flat: list[dict[str, Any]],
    dest: Path,
) -> list[dict[str, Any]]:
    """功能：物化 README/docs/openapi 等到 cache 目录。"""
    candidates: list[str] = []
    for ent in flat:
        if str(ent.get("type") or "") not in {"blob", "file"}:
            continue
        path = str(ent.get("path") or "")
        if not path or not is_probably_text(path):
            continue
        if _DOC_NAME_RE.search(path) or _DOC_PATH_RE.search(path) or path.lower().endswith(".md"):
            candidates.append(path)
    candidates = candidates[:MAX_MATERIALIZE_FILES]
    out: list[dict[str, Any]] = []
    for path in candidates:
        try:
            raw = provider.get_raw(owner, repo, path, ref=ref)
        except Exception:  # noqa: BLE001
            continue
        target = dest / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        out.append(
            {
                "path": path,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
        )
    return out


def read_file_from_bundle(
    *,
    bundle_dir: str | Path,
    path: str,
    owner: str = "",
    repo: str = "",
    ref: str = "",
    token: str | None = None,
    max_bytes: int = MAX_PREVIEW_FILE_BYTES,
) -> dict[str, Any]:
    """
    功能：读真实文件内容（物化 → zip → raw API）。
    bundle_dir：含 _repo.zip / _meta.json 的仓目录。
    """
    rel = str(path or "").replace("\\", "/").lstrip("/")
    if not rel or ".." in rel.split("/"):
        return {"ok": False, "error": "invalid_path", "detail": "非法 path"}

    root = Path(bundle_dir)
    allow_image = is_previewable_image(rel)
    if not is_probably_text(rel) and not allow_image:
        return {
            "ok": False,
            "path": rel,
            "error": "binary_not_previewable",
            "detail": "非文本/图片文件不提供预览",
        }

    mat = root / rel
    if mat.is_file():
        data = mat.read_bytes()
        return _file_payload(
            rel, data, source="materialized", max_bytes=max_bytes, as_image=allow_image
        )

    zip_path = root / "_repo.zip"
    if zip_path.is_file():
        data = _read_zip_member(zip_path, rel)
        if data is not None:
            return _file_payload(
                rel, data, source="zip", max_bytes=max_bytes, as_image=allow_image
            )

    if owner and repo:
        try:
            provider = GitHubApiProvider(token=token)
            meta_ref = ref
            if not meta_ref and (root / "_meta.json").is_file():
                meta = json.loads((root / "_meta.json").read_text(encoding="utf-8"))
                meta_ref = str(meta.get("commit_sha") or meta.get("default_branch") or "HEAD")
            raw = provider.get_raw(owner, repo, rel, ref=meta_ref or "HEAD")
            return _file_payload(
                rel, raw, source="raw_api", max_bytes=max_bytes, as_image=allow_image
            )
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "path": rel, "error": "raw_failed", "detail": str(exc)[:300]}

    return {"ok": False, "path": rel, "error": "not_found", "detail": "文件不在物化目录或 zip 中"}


def _read_zip_member(zip_path: Path, rel: str) -> bytes | None:
    """功能：从 codeload zip 读取 member（剥 {repo}-{sha}/ 前缀）。"""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            # 精确或后缀匹配
            candidates = [
                n
                for n in names
                if n.replace("\\", "/").endswith("/" + rel) or n.replace("\\", "/") == rel
            ]
            if not candidates:
                # 单层前缀
                for n in names:
                    parts = n.replace("\\", "/").split("/", 1)
                    if len(parts) == 2 and parts[1] == rel:
                        candidates.append(n)
                        break
            if not candidates:
                return None
            return zf.read(candidates[0])
    except (OSError, zipfile.BadZipFile, KeyError):
        return None


def _file_payload(
    path: str,
    data: bytes,
    *,
    source: str,
    max_bytes: int,
    as_image: bool = False,
) -> dict[str, Any]:
    truncated = len(data) > max_bytes
    chunk = data[:max_bytes]
    if as_image or is_previewable_image(path):
        import base64

        return {
            "ok": True,
            "path": path,
            "language": "image",
            "content": base64.b64encode(chunk).decode("ascii"),
            "encoding": "base64",
            "content_type": image_mime_for_path(path),
            "truncated": truncated,
            "bytes": len(data),
            "source": source,
            "preview_kind": "image",
        }
    try:
        text = chunk.decode("utf-8")
        encoding = "utf-8"
        content: str = text
    except UnicodeDecodeError:
        import base64

        encoding = "base64"
        content = base64.b64encode(chunk).decode("ascii")
    return {
        "ok": True,
        "path": path,
        "language": language_for_path(path),
        "content": content,
        "encoding": encoding,
        "truncated": truncated,
        "bytes": len(data),
        "source": source,
    }
