# -*- coding: utf-8 -*-
"""
resource_map · 叶级 Corroboration Pack（资料切片弹药）。

作用：生成 先验/印证包/v1.json（OpenAPI/SQL/规则 candidate；不定案 binding）。
业务关联：FD-CORR WP-A；整改-v1.1。
上游：reverse_jobs（骨架 units 后）；ensure 可次刷。
下游：web_orchestrate 采前对照；corroborate 采后打分。
关联文档：REA-资料切片与活证印证闭环-功能开发技术文档-FD。
绝对门禁：禁止虚构 path；禁 假设.json 作印证包文件名；永不 raise。
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.resource_map import openapi_index, sql_index
from app.features.resource_map.pack import atomic_write_json, out_dir_for_leaf
from app.platform.workspace import (
    LEAF_PACK_FILENAME,
    PRIOR_DATA_DIRNAME,
    leaf_corroboration_pack_path,
    leaf_prior_dir,
)

SCHEMA = "arw.corroboration.pack.v1"


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _corroboration_enabled() -> bool:
    raw = str(os.environ.get("ARW_CORROBORATION", "1") or "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def pack_path_for_leaf(leaf_dir: Path) -> Path:
    """功能：叶级 Pack 唯一路径。"""
    return leaf_corroboration_pack_path(leaf_dir)


def _scan_rules(project_dir: Path, leaf_dir: Path) -> tuple[str, list[dict[str, Any]]]:
    excerpts: list[dict[str, Any]] = []
    patterns = [
        (leaf_prior_dir(leaf_dir), ("rules*.md", "*规则*")),
        (project_dir / PRIOR_DATA_DIRNAME, ("rules*.md",)),
    ]
    for root, globs in patterns:
        if not root.is_dir():
            continue
        for g in globs:
            for path in root.rglob(g):
                if not path.is_file():
                    continue
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                snippet = text.strip()[:400]
                if not snippet:
                    continue
                scope = "leaf" if str(leaf_dir) in str(path) else "project"
                excerpts.append(
                    {
                        "text": snippet,
                        "source_ref": {"path": str(path)},
                        "scope": scope,
                    }
                )
                if len(excerpts) >= 8:
                    return "hit", excerpts
    rules_root = project_dir / "先验资料数据"
    if rules_root.is_dir():
        for path in rules_root.rglob("*.md"):
            if "规则" not in path.name and "rule" not in path.name.lower():
                # 仍允许业务规则子目录
                if "业务规则" not in str(path):
                    continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            snippet = text.strip()[:400]
            if snippet:
                excerpts.append(
                    {
                        "text": snippet,
                        "source_ref": {"path": str(path)},
                        "scope": "project",
                    }
                )
            if len(excerpts) >= 8:
                break
    return ("hit", excerpts) if excerpts else ("miss", [])


def _openapi_block(project_dir: Path, form_id: str, titles: list[str]) -> dict[str, Any]:
    apis = openapi_index.load_apis(project_dir)
    fid = str(form_id or "").strip()
    candidates: list[dict[str, Any]] = []
    if fid and openapi_index.has_exact_form(apis, fid):
        for op in openapi_index.iter_ops_for_form(apis, fid):
            candidates.append(
                {
                    "method": str(op.get("method") or ""),
                    "path": str(op.get("path") or op.get("meta_path") or ""),
                    "summary": str(op.get("summary") or op.get("title") or ""),
                    "source_ref": {"channel": "openapi", "form_id": fid, "id": op.get("id")},
                }
            )
        return {"status": "exact", "candidates": candidates, "reason": ""}
    # fuzzy：标题关键词落在 summary（不得写入 binding）
    title_l = [t.lower() for t in titles if t]
    for api in apis:
        if not isinstance(api, dict):
            continue
        blob = " ".join(
            str(api.get(k) or "") for k in ("summary", "title", "path", "id", "form_id")
        ).lower()
        if title_l and any(t and t in blob for t in title_l):
            candidates.append(
                {
                    "method": str(api.get("method") or ""),
                    "path": str(api.get("path") or ""),
                    "summary": str(api.get("summary") or api.get("title") or ""),
                    "source_ref": {"channel": "openapi_fuzzy", "id": api.get("id")},
                }
            )
        if len(candidates) >= 12:
            break
    if candidates:
        return {"status": "fuzzy", "candidates": candidates, "reason": "no_exact_form"}
    return {
        "status": "miss",
        "candidates": [],
        "reason": f"no_openapi_for_form:{fid or 'empty'}",
    }


def _sql_block(project_dir: Path, form_id: str, object_keys: dict[str, str]) -> dict[str, Any]:
    fid = str(form_id or object_keys.get("form_id") or "").strip()
    tabs = sql_index.load_table_names(project_dir)
    hit: list[str] = []
    for cand in (f"T_{fid}" if fid else "", fid, *(object_keys.values() if object_keys else [])):
        c = str(cand or "").strip()
        if not c:
            continue
        resolved = sql_index.resolve_existing(project_dir, c, index=tabs)
        if resolved and resolved not in hit:
            hit.append(resolved)
        # 常见 T_ 前缀再试
        if not c.upper().startswith("T_"):
            resolved2 = sql_index.resolve_existing(project_dir, f"T_{c}", index=tabs)
            if resolved2 and resolved2 not in hit:
                hit.append(resolved2)
    if hit:
        return {
            "status": "hit",
            "tables_hit": hit,
            "fields_hint": [],
            "source_ref": {"channel": "sql_schema"},
            "reason": "",
        }
    return {
        "status": "miss",
        "tables_hit": [],
        "fields_hint": [],
        "source_ref": {},
        "reason": f"sql_resolve_miss:{fid or 'empty'}",
    }


def sync_pack_sql_hit(leaf_dir: Path, project_dir: Path, object_keys: dict[str, str]) -> None:
    """
    功能：把 resolve 命中的表写入 先验/资源图/v1/包.json.sql_match（A2）。
    业务含义：修「索引能中、叶 pack hit 空」断点；软失败。
    """
    try:
        pack_p = out_dir_for_leaf(leaf_dir) / LEAF_PACK_FILENAME
        if not pack_p.is_file():
            return
        pack = json.loads(pack_p.read_text(encoding="utf-8"))
        if not isinstance(pack, dict):
            return
        sql_b = _sql_block(project_dir, str(object_keys.get("form_id") or ""), object_keys)
        sm = pack.get("sql_match") if isinstance(pack.get("sql_match"), dict) else {}
        tables = list(sm.get("tables_hit") or [])
        for t in sql_b.get("tables_hit") or []:
            if t not in tables:
                tables.append(t)
        pack["sql_match"] = {
            **sm,
            "strategy": sm.get("strategy") or "form_resolve",
            "tables_hit": tables,
            "status": sql_b.get("status"),
            "reason": sql_b.get("reason") or sm.get("reason"),
        }
        # coverage 轻量回写
        cov = pack.get("coverage") if isinstance(pack.get("coverage"), dict) else {}
        miss = list(cov.get("channels_miss") or [])
        hit_ch = list(cov.get("channels_hit") or [])
        if tables:
            miss = [m for m in miss if str(m) != "sql_schema"]
            if "sql_schema" not in hit_ch:
                hit_ch.append("sql_schema")
            cov["channels_miss"] = miss
            cov["channels_hit"] = hit_ch
            pack["coverage"] = cov
        atomic_write_json(pack_p, pack)
    except Exception:
        return


def build_corroboration_pack(
    *,
    project_dir: Path,
    leaf_dir: Path,
    object_keys: dict[str, str],
    form_id: str | None = None,
    titles: list[str] | None = None,
) -> dict[str, Any]:
    """
    功能：生成 先验/印证包/v1.json；永不 raise；失败返回 ok=False+reason。
    """
    try:
        if not _corroboration_enabled():
            return {"ok": True, "skipped": True, "reason": "ARW_CORROBORATION=0"}
        leaf = Path(leaf_dir)
        proj = Path(project_dir)
        keys = dict(object_keys or {})
        fid = str(form_id or keys.get("form_id") or "").strip()
        title_list = [str(t) for t in (titles or []) if str(t).strip()]
        openapi = _openapi_block(proj, fid, title_list)
        sql_b = _sql_block(proj, fid, keys)
        rules_status, rules_excerpt = _scan_rules(proj, leaf)
        sync_pack_sql_hit(leaf, proj, keys)
        doc = {
            "schema": SCHEMA,
            "form_id": fid,
            "object_keys": keys,
            "openapi": openapi,
            "sql": sql_b,
            "rules_status": rules_status,
            "rules_excerpt": rules_excerpt,
            "generated_at": _utc_now(),
        }
        out = pack_path_for_leaf(leaf)
        out.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(out, doc)
        doc["path"] = str(out)
        doc["ok"] = True
        return doc
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"corroboration_pack_error:{type(exc).__name__}"}


__all__ = [
    "SCHEMA",
    "build_corroboration_pack",
    "pack_path_for_leaf",
    "sync_pack_sql_hit",
]
