# -*- coding: utf-8 -*-
"""
先验资料库 · 只读对账（缓存左轴 vs 已入库 index）。

作用：资料库步「核查仓库」弹窗数据源；扫 .cache/preview 与 library_index 做状态识别。
业务关联：架构落地-优化步骤-先验资料库步核查仓库对账进入功能地图.md。
上游：GET /prior/library/reconcile。
下游：无写盘、无爬虫、无 ingest；仅 JSON 读 + Path.stat。
门禁：create=False；禁止 mkdir；禁止调用 save_preview_cache / fetch_url / clear_library / write_index。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.features.projects import prior_config
from app.features.projects.prior_fetch_plan import folder_for_channel
from app.features.projects.prior_paths import (
    INDEX_REL,
    flags_json_path,
    prior_root_for_label,
    resolve_system_label,
)
from app.features.projects.prior_preview_cache import normalize_preview_url
from app.platform.errors import ArwError
from app.platform.workspace import SUPPLEMENT_DOCS_DIRNAME, SYSTEM_RULES_DIRNAME


def _empty_sidecar_block(*, dir_name: str) -> dict[str, Any]:
    return {"dir": dir_name, "count": 0, "items": []}


def _empty_payload(*, enabled: bool, reason: str | None = None) -> dict[str, Any]:
    return {
        "ok": True,
        "enabled": enabled,
        "reason": reason,
        "summary": {
            "cache_count": 0,
            "ingested_count": 0,
            "missing_count": 0,
            "library_doc_count": 0,
            "cache_bytes_total": 0,
            "library_matched_bytes_total": 0,
            "library_empty": True,
            "rule_docs_count": 0,
            "supplement_docs_count": 0,
        },
        "rows": [],
        "skipped_cache_files": 0,
        "rule_docs": _empty_sidecar_block(dir_name=SYSTEM_RULES_DIRNAME),
        "supplement_docs": _empty_sidecar_block(dir_name=SUPPLEMENT_DOCS_DIRNAME),
    }


def _list_project_sidecar_files(dir_path: Path, *, dir_name: str) -> dict[str, Any]:
    """
    功能：只读列举项目旁路目录真实文件（规则文档 / 补充资料）。
    门禁：目录不存在则空列表；绝不 mkdir。
    """
    items: list[dict[str, Any]] = []
    if not dir_path.is_dir():
        return _empty_sidecar_block(dir_name=dir_name)
    for p in sorted(dir_path.iterdir(), key=lambda x: x.name.lower()):
        if not p.is_file() or p.name.startswith("."):
            continue
        if p.name.upper() == "README.MD":
            continue
        try:
            size = int(p.stat().st_size)
        except OSError:
            continue
        items.append(
            {
                "name": p.name,
                "bytes": size,
                "suffix": p.suffix.lower(),
            }
        )
    return {"dir": dir_name, "count": len(items), "items": items}


def _read_index_docs(root: Path) -> list[dict[str, Any]]:
    path = root / INDEX_REL
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, dict):
        return []
    docs = data.get("docs")
    return [d for d in docs if isinstance(d, dict)] if isinstance(docs, list) else []


def _doc_url_set(doc: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    for key in ("source_url", "resolved_url"):
        v = doc.get(key)
        if v:
            n = normalize_preview_url(str(v))
            if n:
                out.add(n)
    return out


def _payload_urls(file_url: str | None, payload: dict[str, Any]) -> set[str]:
    found: set[str] = set()
    if file_url:
        n = normalize_preview_url(file_url)
        if n:
            found.add(n)
    for key in ("source_url", "resolved_url"):
        v = payload.get(key)
        if v:
            n = normalize_preview_url(str(v))
            if n:
                found.add(n)
    preview = payload.get("preview")
    if isinstance(preview, dict):
        for key in ("source_url", "resolved_url"):
            v = preview.get(key)
            if v:
                n = normalize_preview_url(str(v))
                if n:
                    found.add(n)
    return found


def _extract_github_bundle(payload: dict[str, Any]) -> dict[str, Any] | None:
    bundle = payload.get("github_bundle")
    if isinstance(bundle, dict):
        return bundle
    preview = payload.get("preview")
    if isinstance(preview, dict) and isinstance(preview.get("github_bundle"), dict):
        return preview["github_bundle"]
    return None


def _github_zip_bytes(root: Path, bundle: dict[str, Any]) -> int | None:
    owner = str(bundle.get("owner") or "").strip()
    repo = str(bundle.get("repo") or "").strip()
    if owner and repo:
        zpath = root / ".cache" / "github" / f"{owner}__{repo}" / "_repo.zip"
        if zpath.is_file():
            try:
                return int(zpath.stat().st_size)
            except OSError:
                pass
    zipball = bundle.get("zipball") if isinstance(bundle.get("zipball"), dict) else {}
    raw = zipball.get("bytes")
    if isinstance(raw, int) and raw >= 0:
        return raw
    return None


def _library_github_zip_bytes(root: Path, doc: dict[str, Any]) -> int | None:
    name = str(doc.get("name") or "").strip()
    folder = str(doc.get("folder") or "GitHub").strip() or "GitHub"
    if name:
        zpath = root / "library" / folder / name / "_repo.zip"
        if zpath.is_file():
            try:
                return int(zpath.stat().st_size)
            except OSError:
                pass
    rel = str(doc.get("rel_path") or "")
    if rel:
        # rel often .../_meta.json → sibling _repo.zip
        meta = root / rel
        zpath = meta.parent / "_repo.zip"
        if zpath.is_file():
            try:
                return int(zpath.stat().st_size)
            except OSError:
                pass
    return None


def _cache_bytes(root: Path, payload: dict[str, Any]) -> int:
    bundle = _extract_github_bundle(payload)
    if bundle:
        z = _github_zip_bytes(root, bundle)
        if z is not None:
            return z
    preview = payload.get("preview") if isinstance(payload.get("preview"), dict) else {}
    b = preview.get("bytes")
    if isinstance(b, int) and b >= 0:
        return b
    return 0


def _library_bytes(root: Path, doc: dict[str, Any]) -> int:
    raw = doc.get("bytes")
    if isinstance(raw, int) and raw >= 0:
        return raw
    kind = str(doc.get("kind") or doc.get("preview_kind") or doc.get("fetch_mode") or "")
    if "github" in kind.lower() or str(doc.get("fetch_mode") or "") == "github_bundle":
        z = _library_github_zip_bytes(root, doc)
        if z is not None:
            return z
    return 0


def _brief_from_payload(payload: dict[str, Any], *, bundle: dict[str, Any] | None) -> str:
    if bundle:
        owner = str(bundle.get("owner") or "").strip()
        repo = str(bundle.get("repo") or "").strip()
        if owner and repo:
            return f"{owner}/{repo}"
        summary = str(bundle.get("markdown_summary") or "").strip()
        if summary:
            return summary.splitlines()[0][:120]
    preview = payload.get("preview") if isinstance(payload.get("preview"), dict) else {}
    for key in ("name", "body_excerpt", "summary"):
        v = preview.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip().splitlines()[0][:120]
    title = payload.get("title")
    if isinstance(title, str) and title.strip():
        return title.strip()[:120]
    return ""


def _title_from_payload(payload: dict[str, Any], *, bundle: dict[str, Any] | None, fallback_url: str) -> str:
    brief = _brief_from_payload(payload, bundle=bundle)
    if brief:
        return brief
    preview = payload.get("preview") if isinstance(payload.get("preview"), dict) else {}
    name = preview.get("name")
    if isinstance(name, str) and name.strip():
        return name.strip()
    return fallback_url or "(untitled)"


def _cache_type(payload: dict[str, Any], *, bundle: dict[str, Any] | None) -> str:
    if bundle:
        return str(payload.get("fetch_mode") or "github_bundle")
    fm = str(payload.get("fetch_mode") or "").strip()
    if fm:
        return fm
    preview = payload.get("preview") if isinstance(payload.get("preview"), dict) else {}
    pk = str(preview.get("preview_kind") or preview.get("fetch_mode") or "").strip()
    if pk:
        return pk
    if payload.get("webapi_catalog") or (isinstance(preview, dict) and preview.get("webapi_catalog")):
        return "webapi_auth"
    return "unknown"


def _has_classified_data(payload: dict[str, Any]) -> bool:
    """有效：ok 且具备渠道分类载荷（正文摘要 / 代码仓 / webapi）。"""
    if not payload.get("ok"):
        return False
    if _extract_github_bundle(payload):
        return True
    preview = payload.get("preview") if isinstance(payload.get("preview"), dict) else {}
    if payload.get("webapi_catalog") or preview.get("webapi_catalog"):
        return True
    if isinstance(preview.get("bytes"), int) and preview["bytes"] >= 0:
        return True
    if isinstance(preview.get("body_excerpt"), str) and preview["body_excerpt"].strip():
        return True
    ch = str(payload.get("channel") or preview.get("channel") or "").strip()
    return bool(ch)


def _load_preview_entries(root: Path) -> tuple[list[dict[str, Any]], int]:
    """
    功能：只读列举 .cache/preview/*.json（目录不存在则空；绝不 mkdir）。
    返回：(原始条目列表, skipped 计数)
    """
    preview_dir = root / ".cache" / "preview"
    if not preview_dir.is_dir():
        return [], 0
    entries: list[dict[str, Any]] = []
    skipped = 0
    for path in sorted(preview_dir.glob("*.json")):
        if not path.is_file():
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            skipped += 1
            continue
        if not isinstance(raw, dict):
            skipped += 1
            continue
        payload = raw.get("payload")
        if not isinstance(payload, dict):
            skipped += 1
            continue
        file_url = str(raw.get("url") or "").strip() or None
        channel = str(raw.get("channel") or payload.get("channel") or "").strip().lower() or None
        if not _has_classified_data(payload):
            skipped += 1
            continue
        aliases = _payload_urls(file_url, payload)
        if not aliases:
            skipped += 1
            continue
        entries.append(
            {
                "file": path.name,
                "file_url": file_url,
                "channel": channel,
                "payload": payload,
                "aliases": aliases,
            }
        )
    return entries, skipped


def _cluster_entries(entries: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """按 URL 别名集合相交合并为逻辑行。"""
    used: set[int] = set()
    clusters: list[list[dict[str, Any]]] = []
    for i, a in enumerate(entries):
        if i in used:
            continue
        cluster = [a]
        used.add(i)
        aliases = set(a["aliases"])
        changed = True
        while changed:
            changed = False
            for j, b in enumerate(entries):
                if j in used:
                    continue
                if aliases & b["aliases"]:
                    cluster.append(b)
                    used.add(j)
                    aliases |= b["aliases"]
                    changed = True
        clusters.append(cluster)
    return clusters


def reconcile_library(project_id: str) -> dict[str, Any]:
    """
    功能：缓存左轴全量对账资料库 index；只读。
    业务含义：人眼确认已爬项是否成功入库；不写盘、不爬网。
    上游：controller GET library/reconcile。
    下游：无。
    """
    try:
        label = resolve_system_label(project_id)
    except ArwError:
        return _empty_payload(enabled=False, reason="invalid_project")

    root = prior_root_for_label(label, create=False)
    # 只读：不 ensure、不 mkdir；旗路径仅在文件已存在时传入
    fp = flags_json_path(root) if root.is_dir() else None
    fp_arg = fp if fp is not None and fp.is_file() else None
    if not prior_config.library_api_enabled(flags_path=fp_arg):
        return _empty_payload(enabled=False, reason="prior_disabled")

    if not root.is_dir():
        return _empty_payload(enabled=True, reason="prior_root_missing")

    docs = _read_index_docs(root)
    lib_by_url: dict[str, dict[str, Any]] = {}
    for doc in docs:
        for u in _doc_url_set(doc):
            lib_by_url.setdefault(u, doc)

    entries, skipped = _load_preview_entries(root)
    clusters = _cluster_entries(entries)

    rows: list[dict[str, Any]] = []
    cache_bytes_total = 0
    library_matched_bytes_total = 0
    ingested_count = 0
    missing_count = 0

    for cluster in clusters:
        # 代表：优先带代码仓或体积较大者
        rep = max(
            cluster,
            key=lambda e: (
                1 if _extract_github_bundle(e["payload"]) else 0,
                _cache_bytes(root, e["payload"]),
            ),
        )
        payload = rep["payload"]
        bundle = _extract_github_bundle(payload)
        aliases: set[str] = set()
        for e in cluster:
            aliases |= e["aliases"]
        channel = str(
            rep.get("channel")
            or payload.get("channel")
            or (payload.get("preview") or {}).get("channel")
            or ""
        ).strip().lower()
        folder = folder_for_channel(channel or None)
        source_url = str(rep.get("file_url") or payload.get("source_url") or next(iter(aliases), "") or "")
        title = _title_from_payload(payload, bundle=bundle, fallback_url=source_url)
        summary = _brief_from_payload(payload, bundle=bundle)
        cache_type = _cache_type(payload, bundle=bundle)
        c_bytes = _cache_bytes(root, payload)
        cache_bytes_total += c_bytes

        hit: dict[str, Any] | None = None
        for u in aliases:
            if u in lib_by_url:
                hit = lib_by_url[u]
                break

        key = sorted(aliases)[0] if aliases else source_url
        if hit:
            ingested_count += 1
            l_bytes = _library_bytes(root, hit)
            library_matched_bytes_total += l_bytes
            lib_type = str(
                hit.get("fetch_mode") or hit.get("preview_kind") or hit.get("kind") or ""
            )
            rows.append(
                {
                    "key": key,
                    "channel": channel or None,
                    "folder": folder,
                    "title": title,
                    "summary": summary,
                    "source_url": source_url,
                    "cache": {
                        "present": True,
                        "type": cache_type,
                        "bytes": c_bytes,
                        "brief": summary,
                    },
                    "library": {
                        "present": True,
                        "doc_id": hit.get("id"),
                        "type": lib_type or None,
                        "bytes": l_bytes,
                        "brief": str(hit.get("name") or "")[:120] or None,
                    },
                    "verdict": "ingested",
                }
            )
        else:
            missing_count += 1
            rows.append(
                {
                    "key": key,
                    "channel": channel or None,
                    "folder": folder,
                    "title": title,
                    "summary": summary,
                    "source_url": source_url,
                    "cache": {
                        "present": True,
                        "type": cache_type,
                        "bytes": c_bytes,
                        "brief": summary,
                    },
                    "library": {
                        "present": False,
                        "doc_id": None,
                        "type": None,
                        "bytes": None,
                        "brief": None,
                    },
                    "verdict": "missing",
                }
            )

    # 垂直追加：项目根旁路真实文件清单（规则文档 / 补充资料）；不改缓存对账语义
    project_dir = root.parent
    rule_docs_block = _list_project_sidecar_files(
        project_dir / SYSTEM_RULES_DIRNAME, dir_name=SYSTEM_RULES_DIRNAME
    )
    supplement_docs_block = _list_project_sidecar_files(
        project_dir / SUPPLEMENT_DOCS_DIRNAME, dir_name=SUPPLEMENT_DOCS_DIRNAME
    )

    return {
        "ok": True,
        "enabled": True,
        "reason": None,
        "summary": {
            "cache_count": len(rows),
            "ingested_count": ingested_count,
            "missing_count": missing_count,
            "library_doc_count": len(docs),
            "cache_bytes_total": cache_bytes_total,
            "library_matched_bytes_total": library_matched_bytes_total,
            "library_empty": len(docs) == 0,
            "rule_docs_count": int(rule_docs_block.get("count") or 0),
            "supplement_docs_count": int(supplement_docs_block.get("count") or 0),
        },
        "rows": rows,
        "skipped_cache_files": skipped,
        "rule_docs": rule_docs_block,
        "supplement_docs": supplement_docs_block,
    }
