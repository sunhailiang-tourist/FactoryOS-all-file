# -*- coding: utf-8 -*-
"""
Web-REA · HAR/网络库存投影（§13.E2）。

作用：按 method × origin × path_template 分组；声明观察面≠完整服务端合同。
业务关联：FD-v1.2.2 §13.2；禁止 inventory.path → verified binding。
上游：web_orchestrate；inspect-web-network-capture 输出或本地 HAR。
下游：R1/web_rea/v1/inventory/*.json；ledger.inventory_ref（可选）。
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCHEMA = "arw.web_rea.har_inventory.v1"
_ID_RE = re.compile(
    r"^(?:[0-9]+|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[0-9A-F]{16,})$"
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _path_template(path: str) -> str:
    parts = [p for p in (path or "/").split("/") if p != ""]
    out: list[str] = []
    for p in parts:
        if _ID_RE.match(p) or (p.isdigit() and len(p) >= 3):
            out.append("{id}")
        else:
            out.append(p)
    return "/" + "/".join(out)


def _entries_from_har(har_path: Path) -> list[dict[str, Any]]:
    try:
        doc = json.loads(har_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(doc, dict):
        return []
    log = doc.get("log") if isinstance(doc.get("log"), dict) else {}
    return [e for e in (log.get("entries") or []) if isinstance(e, dict)]


def build_har_inventory(
    har_paths: list[Path],
    *,
    op_id: str | None = None,
) -> dict:
    """
    功能：本地 HAR 浅解析投影；含 limitations。
    schema=arw.web_rea.har_inventory.v1
    """
    groups: dict[tuple[str, str, str], dict[str, Any]] = {}
    ordinal = 0
    limitations = [
        "observational_client_surface_not_full_server_contract",
        "path_templates_are_heuristic",
    ]
    unknowns: list[str] = []
    for har in har_paths:
        if not Path(har).is_file():
            unknowns.append(f"missing:{har}")
            continue
        for ent in _entries_from_har(Path(har)):
            req = ent.get("request") if isinstance(ent.get("request"), dict) else {}
            resp = ent.get("response") if isinstance(ent.get("response"), dict) else {}
            method = str(req.get("method") or "GET").upper()
            url = str(req.get("url") or "")
            try:
                parsed = urlparse(url)
                origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else ""
                path = parsed.path or "/"
            except Exception:
                origin = ""
                path = url or "/"
            if not origin:
                unknowns.append(f"no_origin:{ordinal}")
                ordinal += 1
                continue
            tmpl = _path_template(path)
            key = (method, origin, tmpl)
            row = groups.get(key)
            status = resp.get("status")
            mime = None
            content = resp.get("content") if isinstance(resp.get("content"), dict) else {}
            if content.get("mimeType"):
                mime = str(content.get("mimeType"))
            if row is None:
                groups[key] = {
                    "method": method,
                    "origin": origin,
                    "path_template": tmpl,
                    "record_ordinals": [ordinal],
                    "status_codes": [status] if status is not None else [],
                    "mime_types": [mime] if mime else [],
                    "count": 1,
                    "sources": [str(har)],
                }
            else:
                row["record_ordinals"].append(ordinal)
                row["count"] += 1
                if status is not None and status not in row["status_codes"]:
                    row["status_codes"].append(status)
                if mime and mime not in row["mime_types"]:
                    row["mime_types"].append(mime)
                if str(har) not in row["sources"]:
                    row["sources"].append(str(har))
            ordinal += 1

    operations = sorted(
        groups.values(),
        key=lambda x: (x["method"], x["origin"], x["path_template"]),
    )
    return {
        "schema": SCHEMA,
        "updated_at": _utc_now(),
        "op_id": op_id,
        "operations": operations,
        "limitations": limitations,
        "unknowns": unknowns[:50],
        "note": "客户端观察面库存；不得直接升格为 unit verified binding",
    }


__all__ = ["SCHEMA", "build_har_inventory"]
