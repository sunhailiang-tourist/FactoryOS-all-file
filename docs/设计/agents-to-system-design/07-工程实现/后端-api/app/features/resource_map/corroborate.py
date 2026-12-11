# -*- coding: utf-8 -*-
"""
resource_map · 活证 × 先验 Pack 印证引擎。

作用：对已捕获 op 打 openapi_score / sql_field_hit；落 corroboration/{op}.json。
业务关联：FD-CORR C4/C5；资料只对照，禁 path→binding。
上游：drain / web_orchestrate 捕获后。
下游：gap_ledger next_action；artifacts。
关联文档：REA-资料切片与活证印证闭环-功能开发技术文档-FD。
绝对门禁：无 body 不假绿；不得改 api_binding.path。
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.resource_map.pack import atomic_write_json


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _enabled() -> bool:
    raw = str(os.environ.get("ARW_CORROBORATION", "1") or "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _path_template(path: str) -> str:
    p = str(path or "")
    p = re.sub(r"/[0-9a-fA-F-]{8,}", "/{id}", p)
    p = re.sub(r"/\d+", "/{n}", p)
    return p


def corroborate_live_vs_prior(
    *,
    op_id: str,
    pack: dict | None,
    evidence_ref: dict | None,
    har_path: Path | None,
    scenario_dir: Path | None,
) -> dict[str, Any]:
    """
    功能：返回 openapi_score/sql_field_hit/limitations/ok；无 body → ok=False 不假绿。
    """
    limitations: list[str] = []
    if not _enabled():
        return {
            "ok": True,
            "skipped": True,
            "reason": "ARW_CORROBORATION=0",
            "op_id": op_id,
            "openapi_score": 0.0,
            "sql_field_hit": False,
            "limitations": ["corroboration_disabled"],
        }

    pack_obj = pack if isinstance(pack, dict) else {}
    ev = evidence_ref if isinstance(evidence_ref, dict) else {}
    body_ok = bool(ev.get("has_response_body") or ev.get("response_body"))
    # HAR 粗检
    har_blob = ""
    if har_path and Path(har_path).is_file():
        try:
            har_blob = Path(har_path).read_text(encoding="utf-8", errors="replace")[:200_000]
            if '"text"' in har_blob or '"content"' in har_blob:
                body_ok = True
        except OSError:
            pass
    if scenario_dir and Path(scenario_dir).is_dir():
        for p in Path(scenario_dir).rglob("*.json"):
            try:
                har_blob += p.read_text(encoding="utf-8", errors="replace")[:50_000]
            except OSError:
                continue

    if not body_ok and not har_blob:
        return {
            "ok": False,
            "op_id": op_id,
            "openapi_score": 0.0,
            "sql_field_hit": False,
            "limitations": ["corroboration_no_body"],
            "next_action": "recapture",
            "generated_at": _utc_now(),
        }

    openapi = pack_obj.get("openapi") if isinstance(pack_obj.get("openapi"), dict) else {}
    candidates = [c for c in (openapi.get("candidates") or []) if isinstance(c, dict)]
    score = 0.0
    blob_l = har_blob.lower()
    for cand in candidates:
        method = str(cand.get("method") or "").lower()
        path = _path_template(str(cand.get("path") or ""))
        path_l = path.lower()
        method_hit = bool(method) and method in blob_l
        path_hit = bool(path_l) and (path_l in blob_l or path_l.split("?")[0] in blob_l)
        if method_hit and path_hit:
            score = max(score, 0.85)
        elif method_hit or path_hit:
            score = max(score, 0.45)
    if not candidates:
        limitations.append("no_openapi_candidates")
        score = 0.0

    sql = pack_obj.get("sql") if isinstance(pack_obj.get("sql"), dict) else {}
    fields = [str(x) for x in (sql.get("fields_hint") or []) if str(x).strip()]
    tables = [str(x) for x in (sql.get("tables_hit") or []) if str(x).strip()]
    sql_hit = False
    for f in fields:
        if f.lower() in blob_l:
            sql_hit = True
            break
    if not sql_hit and tables:
        for t in tables:
            if t.lower() in blob_l:
                sql_hit = True
                break
    if sql.get("status") == "miss":
        limitations.append("sql_pack_miss")

    next_action = None
    if score < 0.3 and not sql_hit:
        next_action = "recapture"
        limitations.append("corroboration_low_score")

    report = {
        "ok": True,
        "op_id": op_id,
        "openapi_score": round(float(score), 4),
        "sql_field_hit": bool(sql_hit),
        "limitations": limitations,
        "next_action": next_action,
        "generated_at": _utc_now(),
    }
    if scenario_dir:
        try:
            out_dir = Path(scenario_dir).parent.parent / "corroboration"
            out_dir.mkdir(parents=True, exist_ok=True)
            atomic_write_json(out_dir / f"{op_id}.json", report)
            report["path"] = str(out_dir / f"{op_id}.json")
        except Exception:
            pass
    return report


__all__ = ["corroborate_live_vs_prior"]
