# -*- coding: utf-8 -*-
"""
resource_map · Autofill P-1（确定性补料旁路）。

作用：P-1a SQL export；P-1b 配置驱动 DOC_FETCH 替键采；软失败不打穿 R1。
业务关联：能补则补；禁硬编码厂商 URL；无键跳过对象采（P-1c/G10）。
上游：ensure；下游：proposer 读补料后的仓。
关联文档：FD §4；策略 §1.4。
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request

from app.features.resource_map import openapi_index, reasons
from app.platform.workspace import PRIOR_DATA_DIRNAME, SQL_SCHEMA_DIRNAME


def _primary_key(object_keys: dict[str, str]) -> str:
    for k in ("form_id", "object_code", "object_key"):
        v = str((object_keys or {}).get(k) or "").strip()
        if v:
            return v
    vals = [str(v).strip() for v in (object_keys or {}).values() if str(v).strip()]
    return vals[0] if vals else ""


def _meta_template_items(env: dict[str, str]) -> list[dict[str, Any]]:
    """
    功能：从 DOC_FETCH 选出可替键的元数据模板。
    业务含义：path 含 querybusinessinfo / dynamicformservice，或 RESOURCE_MAP_META_PATH_SUBSTR。
    """
    raw = str(env.get("DOC_FETCH") or env.get("DOC_FETCH_JSON") or "").strip()
    if not raw:
        return []
    try:
        arr = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(arr, list):
        return []
    extra = str(os.environ.get("RESOURCE_MAP_META_PATH_SUBSTR", "") or "").strip().lower()
    out: list[dict[str, Any]] = []
    for it in arr:
        if not isinstance(it, dict):
            continue
        path = str(it.get("path") or it.get("url") or "").lower()
        if "querybusinessinfo" in path or "dynamicformservice" in path:
            out.append(it)
        elif extra and extra in path:
            out.append(it)
    return out


def _replace_object_key_in_body(body: Any, object_key: str) -> Any:
    """功能：克隆 body，替换 FormId/form_id/object 键为叶键。"""
    if isinstance(body, dict):
        new = {}
        for k, v in body.items():
            lk = str(k).lower()
            if lk in {"formid", "form_id", "object", "objectid", "object_key", "object_code"} and isinstance(v, str):
                new[k] = object_key
            else:
                new[k] = _replace_object_key_in_body(v, object_key)
        return new
    if isinstance(body, list):
        return [_replace_object_key_in_body(x, object_key) for x in body]
    return body


def _merge_webapi_catalog(project_root: Path, catalog: dict[str, Any]) -> Path:
    """
    功能：按 api.id 并集合并写入 library/OpenAPI/fetch.webapi.json。
    业务含义：保留旧条目；幂等。
    """
    out_dir = Path(project_root) / PRIOR_DATA_DIRNAME / "library" / "OpenAPI"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "fetch.webapi.json"
    existing: list[dict[str, Any]] = []
    if path.is_file():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(old, dict) and isinstance(old.get("apis"), list):
                existing = [a for a in old["apis"] if isinstance(a, dict)]
        except (OSError, json.JSONDecodeError):
            existing = []
    by_id: dict[str, dict[str, Any]] = {}
    for a in existing:
        aid = str(a.get("id") or "")
        if aid:
            by_id[aid] = a
    for a in catalog.get("apis") or []:
        if not isinstance(a, dict):
            continue
        aid = str(a.get("id") or "")
        if not aid:
            continue
        if aid not in by_id:
            by_id[aid] = a
    merged = {
        "version": 1,
        "style": "foxapi",
        "api_count": len(by_id),
        "apis": list(by_id.values()),
    }
    path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def run_autofill(
    *,
    project_id: str,
    actor_id: str,
    project_root: Path,
    object_keys: dict[str, str],
    enabled: bool,
) -> list[dict]:
    """
    功能：执行 P-1a/P-1b；返回步骤记录列表。
    业务含义：失败只记 reason，不 raise。
    """
    steps: list[dict[str, Any]] = []
    if not enabled:
        steps.append({"step": "P-1", "skipped": True, "reason": reasons.AUTOFILL_SKIPPED})
        return steps

    project_root = Path(project_root)
    # P-1a
    manifest = project_root / SQL_SCHEMA_DIRNAME / "manifest.json"
    if manifest.is_file():
        steps.append(
            {
                "step": "P-1a",
                "skipped": True,
                "reason": f"{reasons.AUTOFILL_SKIPPED}|{reasons.MANIFEST_PRESENT}",
            }
        )
    else:
        try:
            from app.features.warehouse.sql_schema_export import export_full_schema

            export_full_schema(project_id, actor_id=actor_id or "system")
            steps.append({"step": "P-1a", "ok": True, "via": "auto_export"})
        except Exception:  # noqa: BLE001
            steps.append({"step": "P-1a", "ok": False, "reason": reasons.SQL_EXPORT_FAILED})

    # P-1b / P-1c
    key = _primary_key(object_keys)
    if not key:
        steps.append({"step": "P-1b", "skipped": True, "reason": reasons.NO_OBJECT_KEY})
        return steps

    apis = openapi_index.load_apis(project_root)
    if openapi_index.has_exact_form(apis, key):
        steps.append(
            {
                "step": "P-1b",
                "skipped": True,
                "reason": f"{reasons.AUTOFILL_SKIPPED}|{reasons.OPENAPI_ALREADY_HIT}",
            }
        )
        return steps

    try:
        from app.features.projects.prior_connect import load_connect_env
        from app.features.projects.connect_auth_fetch import login_session, _base
        from app.features.projects.webapi_catalog import build_webapi_catalog
    except Exception:  # noqa: BLE001
        steps.append({"step": "P-1b", "ok": False, "reason": reasons.OPENAPI_FETCH_FAILED})
        return steps

    env = load_connect_env(project_id)
    templates = _meta_template_items(env)
    if not templates:
        steps.append({"step": "P-1b", "skipped": True, "reason": reasons.NO_META_DOC_FETCH_TEMPLATE})
        return steps

    try:
        opener, info = login_session(env)
    except Exception:  # noqa: BLE001
        steps.append({"step": "P-1b", "ok": False, "reason": reasons.AUTH_FAILED})
        return steps
    if not info.get("ok"):
        steps.append({"step": "P-1b", "ok": False, "reason": reasons.AUTH_FAILED})
        return steps

    tpl = templates[0]
    body = _replace_object_key_in_body(copy.deepcopy(tpl.get("body") or {}), key)
    path = str(tpl.get("path") or tpl.get("url") or "").strip()
    base = _base(env)
    if path.startswith("http://") or path.startswith("https://"):
        url = path
    else:
        url = f"{base.rstrip('/')}/{path.lstrip('/')}"
    try:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        req = Request(
            url,
            data=data,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method=str(tpl.get("method") or "POST").upper(),
        )
        with opener.open(req, timeout=45) as resp:
            raw = resp.read(4 * 1024 * 1024)
        payload = json.loads(raw.decode("utf-8", errors="replace"))
        catalog = build_webapi_catalog(
            [{"title": str(tpl.get("title") or key), "source": url, "data": payload}]
        )
        _merge_webapi_catalog(project_root, catalog)
        steps.append({"step": "P-1b", "ok": True, "via": "auto_fetch", "detail": {"object_key": key}})
    except Exception as exc:  # noqa: BLE001
        reason = reasons.AUTH_FAILED if isinstance(exc, (HTTPError,)) and getattr(exc, "code", 0) in {401, 403} else reasons.OPENAPI_FETCH_FAILED
        if isinstance(exc, URLError):
            reason = reasons.OPENAPI_FETCH_FAILED
        steps.append({"step": "P-1b", "ok": False, "reason": reason})
    return steps


__all__ = ["run_autofill"]
