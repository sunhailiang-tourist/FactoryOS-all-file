# -*- coding: utf-8 -*-
"""
先验预览磁盘缓存（未入库）。

作用：人点爬取成功后写入 .cache/preview/；刷新/重启后可回填预览，无需重爬。
业务关联：library/ 仍只放确认入库；本目录可清、可覆盖。
上游：prior_library.fetch_url · GET preview-cache。
下游：前端选中候选恢复预览（全渠道：官网/OpenAPI/GitHub/Gitee…）。
门禁：键按「请求 URL」存；门户改写后的 resolved 作别名键，避免 open→help 对不上。
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from app.features.projects.prior_paths import prior_root_for_label, resolve_system_label


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def preview_cache_dir(project_id: str) -> Path:
    root = prior_root_for_label(resolve_system_label(project_id), create=True)
    d = root / ".cache" / "preview"
    d.mkdir(parents=True, exist_ok=True)
    return d


def normalize_preview_url(url: str) -> str:
    """功能：缓存键用 URL 规范化（小写、去尾 /、去 .git）。"""
    u = str(url or "").strip().lower().rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    return u


def cache_key_for(url: str, *, channel: str | None = None) -> str:
    u = normalize_preview_url(url)
    ch = str(channel or "").strip().lower()
    raw = f"{ch}|{u}" if ch else u
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _safe_name(key: str) -> str:
    return re.sub(r"[^a-f0-9]", "", key)[:32] or "unknown"


def _write_one(
    project_id: str,
    *,
    url: str,
    channel: str | None,
    payload: dict[str, Any],
) -> Path:
    key = cache_key_for(url, channel=channel)
    path = preview_cache_dir(project_id) / f"{_safe_name(key)}.json"
    if path.is_file():
        try:
            path.unlink()
        except OSError:
            pass
    doc = {
        "version": 1,
        "cached_at": _utc_now(),
        "url": str(url or "").strip(),
        "channel": str(channel or "").strip().lower() or None,
        "payload": payload,
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def save_preview_cache(
    project_id: str,
    *,
    url: str,
    channel: str | None,
    payload: dict[str, Any],
    alias_urls: Iterable[str] | None = None,
) -> Path:
    """
    功能：把整份 fetch-url 预览响应落到 .cache/preview/{key}.json（同 URL 覆盖写）。
    业务含义：未入库产物；重启服务仍在；重新爬取不另生文件。
    alias_urls：门户改写后的 docs_url 等，与请求 URL 各写一份，刷新后 inbox 原链也能命中。
    """
    primary = _write_one(project_id, url=url, channel=channel, payload=payload)
    seen = {normalize_preview_url(url)}
    for raw in alias_urls or ():
        alt = str(raw or "").strip()
        if not alt:
            continue
        n = normalize_preview_url(alt)
        if not n or n in seen:
            continue
        seen.add(n)
        _write_one(project_id, url=alt, channel=channel, payload=payload)
    return primary


def _annotate_github_pack_on_disk(project_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """功能：GitHub 预览回填时核对盘上 zip，避免 tree 在、仓包已丢仍显示 present。"""
    ch = str(payload.get("channel") or "").strip().lower()
    bundle = payload.get("github_bundle")
    preview = payload.get("preview") if isinstance(payload.get("preview"), dict) else None
    if not isinstance(bundle, dict) and isinstance(preview, dict):
        bundle = preview.get("github_bundle")
    if ch != "github" and not (isinstance(bundle, dict) and bundle.get("bundle_mode") == "full"):
        return payload
    if not isinstance(bundle, dict):
        return payload
    try:
        from app.features.projects.prior_github_adapter import annotate_bundle_disk
        from app.features.projects.prior_paths import prior_root_for_label, resolve_system_label

        root = prior_root_for_label(resolve_system_label(project_id), create=False)
        annotated = annotate_bundle_disk(root, bundle)
    except Exception:  # noqa: BLE001
        return payload
    out = dict(payload)
    out["github_bundle"] = annotated
    if isinstance(preview, dict):
        prev = dict(preview)
        prev["github_bundle"] = annotated
        out["preview"] = prev
    if annotated.get("cache_pack_missing"):
        # 元数据还在但仓包丢了：预览可看 tree，入库须重爬；不把整份标 fetch_failed
        out["cache_pack_missing"] = True
    return out


def _payload_from_file(path: Path, *, project_id: str | None = None) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(raw, dict):
        return None
    payload = raw.get("payload")
    if not isinstance(payload, dict) or not payload.get("ok"):
        return None
    out = dict(payload)
    out["from_cache"] = True
    out["cached_at"] = raw.get("cached_at")
    out["_cache_file_url"] = raw.get("url")
    if project_id:
        out = _annotate_github_pack_on_disk(project_id, out)
    return out


def _load_by_key(
    project_id: str, *, url: str, channel: str | None
) -> dict[str, Any] | None:
    key = cache_key_for(url, channel=channel)
    path = preview_cache_dir(project_id) / f"{_safe_name(key)}.json"
    hit = _payload_from_file(path, project_id=project_id)
    if hit:
        return hit
    if channel:
        alt = preview_cache_dir(project_id) / f"{_safe_name(cache_key_for(url))}.json"
        return _payload_from_file(alt, project_id=project_id)
    return None


def _urls_in_payload(payload: dict[str, Any], file_url: str | None) -> set[str]:
    found: set[str] = set()
    if file_url:
        found.add(normalize_preview_url(file_url))
    for key in ("source_url", "resolved_url"):
        v = payload.get(key)
        if v:
            found.add(normalize_preview_url(str(v)))
    preview = payload.get("preview")
    if isinstance(preview, dict):
        for key in ("source_url", "resolved_url"):
            v = preview.get(key)
            if v:
                found.add(normalize_preview_url(str(v)))
    return {u for u in found if u}


def update_preview_cache_body(
    project_id: str,
    *,
    url: str,
    body: str,
    channel: str | None = None,
    alias_urls: Iterable[str] | None = None,
) -> dict[str, Any]:
    """
    功能：把查找步人改正文写回 .cache/preview（原档），供入库迁移。
    业务含义：爬取核对后的修改必须以缓存为准；无缓存则新建最小预览壳。
    """
    request_url = str(url or "").strip()
    if not request_url:
        return {"enabled": True, "ok": False, "error": "url_required"}
    text = str(body or "")
    aliases = [str(a).strip() for a in (alias_urls or ()) if str(a or "").strip()]
    existing = load_preview_cache(
        project_id,
        url=request_url,
        channel=channel,
        alias_urls=aliases,
    )
    ch = str(channel or "").strip().lower() or None
    if existing and existing.get("ok"):
        payload = dict(existing)
        payload.pop("from_cache", None)
        payload.pop("cached_at", None)
        preview = dict(payload.get("preview") or {}) if isinstance(payload.get("preview"), dict) else {}
        preview["body_excerpt"] = text
        preview["bytes"] = len(text.encode("utf-8"))
        if ch and not preview.get("channel"):
            preview["channel"] = ch
        payload["preview"] = preview
        payload["ok"] = True
        payload["edited"] = True
    else:
        # 尚未爬取就改稿：仍落缓存原档，入库可迁（禁止空缓存直写库旁路）
        payload = {
            "enabled": True,
            "ok": True,
            "fetch_failed": False,
            "committed": False,
            "edited": True,
            "channel": ch,
            "fetch_mode": "manual_edit",
            "source_url": request_url,
            "resolved_url": request_url,
            "preview": {
                "name": "edited.md",
                "folder": "笔记",
                "mime": "text/markdown",
                "preview_kind": "markdown",
                "bytes": len(text.encode("utf-8")),
                "body_excerpt": text,
                "source_url": request_url,
                "resolved_url": request_url,
                "channel": ch,
                "fetch_mode": "manual_edit",
            },
        }
    path = save_preview_cache(
        project_id,
        url=request_url,
        channel=ch,
        payload=payload,
        alias_urls=aliases or None,
    )
    out = dict(payload)
    out["from_cache"] = True
    out["ok"] = True
    out["saved"] = True
    out["cache_path"] = str(path.name)
    return out


def load_preview_cache(
    project_id: str,
    *,
    url: str,
    channel: str | None = None,
    alias_urls: Iterable[str] | None = None,
) -> dict[str, Any] | None:
    """
    功能：读磁盘预览缓存；命中返回 payload（已标 from_cache）。
    业务含义：全渠道通用；请求 URL + 别名 URL（如门户→docs）任一命中即可。
    """
    tried: list[str] = []
    for u in (url, *(alias_urls or ())):
        s = str(u or "").strip()
        if not s or s in tried:
            continue
        tried.append(s)
        hit = _load_by_key(project_id, url=s, channel=channel)
        if hit:
            hit.pop("_cache_file_url", None)
            return hit

    # 扫描兜底：历史只按 resolved 存键时，用 source/resolved 集合对齐
    targets = {normalize_preview_url(u) for u in tried if u}
    targets.discard("")
    if not targets:
        return None
    root = preview_cache_dir(project_id)
    for path in sorted(root.glob("*.json")):
        hit = _payload_from_file(path, project_id=project_id)
        if not hit:
            continue
        file_url = hit.pop("_cache_file_url", None)
        urls = _urls_in_payload(hit, str(file_url) if file_url else None)
        if targets & urls:
            # channel 若指定：优先同 channel；否则也放行（避免旧文件无 channel）
            if channel:
                ch = str(hit.get("channel") or "").strip().lower()
                if ch and ch != str(channel).strip().lower():
                    continue
            return hit
    return None
