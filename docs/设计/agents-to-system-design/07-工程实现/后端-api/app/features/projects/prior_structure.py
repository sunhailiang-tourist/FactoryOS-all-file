# -*- coding: utf-8 -*-
"""
先验资料台 · E3 P1 结构化 + P2 叶投影。

作用：对已批准 library 文档 dry-run/apply 写入三硬表；dispatch 到叶 先验/假设.json。
业务关联：锁定 §3 · §4.2 · §7.5。
上游：controller。
下游：tables/*.json · 系统模块/.../先验/假设.json。
门禁：主 source_ref 仅 core/secondary；幂等按 content_sha256；单写者。
"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.projects import prior_config
from app.features.projects.prior_paths import (
    TABLES_DIRNAME,
    ensure_prior_scaffold,
    flags_json_path,
    library_root,
    prior_root_for_label,
    resolve_system_label,
    resolve_under_library,
)
from app.features.projects.prior_writer import PriorWriter
from app.platform.errors import ArwError
from app.platform.workspace import (
    capability_function_dir,
    leaf_hypotheses_path,
    leaf_prior_dir,
    leaf_promotion_log_path,
)

# 平台通用 API 语义启发（不含厂商专属 path / RPC 名）
_API_HINT = re.compile(r"(api|openapi|webapi|/v\d+/)", re.I)
_OP_HINT = re.compile(r"(状态|闭环|保存|提交|审核|workflow|lifecycle)", re.I)
_RULE_HINT = re.compile(r"(禁止|不可|必须|前置|校验|权限|鉴权)", re.I)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _disabled() -> dict[str, Any]:
    return {"enabled": False, "reason": "prior_disabled", "diff": []}


def _ctx(project_id: str) -> tuple[Path, PriorWriter, dict[str, Any]]:
    label = resolve_system_label(project_id)
    flags_path = flags_json_path(prior_root_for_label(label, create=False))
    if not prior_config.is_prior_enabled(flags_path=flags_path):
        raise ArwError("ARW_GATE_BLOCKED", "prior_disabled")
    root = prior_root_for_label(label, create=True)
    ensure_prior_scaffold(root)
    writer = PriorWriter(root)
    with writer.locked():
        index = writer.read_index()
    return root, writer, index


def _read_table(root: Path, name: str) -> list[dict[str, Any]]:
    path = root / TABLES_DIRNAME / name
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _write_table(writer: PriorWriter, name: str, rows: list[dict[str, Any]]) -> None:
    path = writer.prior_root / TABLES_DIRNAME / name
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _extract_from_doc(doc: dict[str, Any], body: str) -> dict[str, list[dict[str, Any]]]:
    """
    功能：启发式从文档抽三表候选行（MVP；非 LLM）。
    业务含义：仅 core/secondary 可作主 source_ref。
    """
    tier = doc.get("tier")
    if tier not in {"core", "secondary"}:
        return {"api_catalog": [], "domain_ops": [], "rules_bounds": []}
    sha = str(doc.get("content_sha256") or "")
    ref = {
        "doc_id": doc.get("id"),
        "content_sha256": sha,
        "source_url": doc.get("source_url"),
        "tier": tier,
    }
    api_rows: list[dict[str, Any]] = []
    op_rows: list[dict[str, Any]] = []
    rule_rows: list[dict[str, Any]] = []
    if _API_HINT.search(body) or _API_HINT.search(str(doc.get("name") or "")):
        api_rows.append(
            {
                "api_id": f"api_{sha[:10] or uuid.uuid4().hex[:10]}",
                "method": "POST",
                "path_or_pattern": "heuristic",
                "object": str(doc.get("name") or ""),
                "operation": "observed",
                "auth_scope": "unknown",
                "system_version": "",
                "source_ref": ref,
                "content_sha256": sha,
                "status": "hypothesis",
                "confidence": "med" if tier == "core" else "low",
            }
        )
    if _OP_HINT.search(body):
        op_rows.append(
            {
                "op_id": f"op_{sha[:10] or uuid.uuid4().hex[:10]}",
                "module_name": "",
                "closed_loop_hint": True,
                "op_name": str(doc.get("name") or ""),
                "kind": "lifecycle",
                "state_from": "",
                "state_to": "",
                "selector_hints": [],
                "confuse_with": [],
                "source_ref": ref,
                "status": "hypothesis",
                "confidence": "med",
            }
        )
    if _RULE_HINT.search(body):
        rule_rows.append(
            {
                "rule_id": f"rule_{sha[:10] or uuid.uuid4().hex[:10]}",
                "scope": "doc",
                "kind": "validation",
                "statement": body.strip().splitlines()[0][:200] if body.strip() else "",
                "negative_example": "",
                "probe_hint": "",
                "source_ref": ref,
                "status": "hypothesis",
                "confidence": "low",
            }
        )
    # 若无启发命中，至少落一条 observed_doc 到 rules 便于追踪
    if not api_rows and not op_rows and not rule_rows:
        rule_rows.append(
            {
                "rule_id": f"rule_obs_{sha[:10] or uuid.uuid4().hex[:10]}",
                "scope": "doc",
                "kind": "precondition",
                "statement": f"observed_doc:{doc.get('name')}",
                "negative_example": "",
                "probe_hint": "",
                "source_ref": ref,
                "status": "observed_doc",
                "confidence": "low",
            }
        )
    return {
        "api_catalog": api_rows,
        "domain_ops": op_rows,
        "rules_bounds": rule_rows,
    }


def structure_dry_run(project_id: str) -> dict[str, Any]:
    """
    功能：对 library 已批文档做结构化 diff（不写盘）。
    """
    try:
        root, writer, index = _ctx(project_id)
    except ArwError as e:
        if e.code == "ARW_GATE_BLOCKED":
            return _disabled()
        raise
    lib = library_root(root)
    existing = {
        "api_catalog": _read_table(root, "api_catalog.json"),
        "domain_ops": _read_table(root, "domain_ops.json"),
        "rules_bounds": _read_table(root, "rules_bounds.json"),
    }
    existing_sha = {
        name: {
            str(r.get("content_sha256") or "")
            for r in rows
            if isinstance(r, dict)
        }
        for name, rows in existing.items()
    }
    proposed: dict[str, list[dict[str, Any]]] = {
        "api_catalog": [],
        "domain_ops": [],
        "rules_bounds": [],
    }
    skipped_aux = 0
    for doc in index.get("docs") or []:
        if not isinstance(doc, dict) or not doc.get("approved"):
            continue
        if doc.get("tier") not in {"core", "secondary"}:
            skipped_aux += 1
            continue
        try:
            path = resolve_under_library(lib, str(doc.get("rel_path") or ""))
            body = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
        except ArwError:
            body = ""
        extracted = _extract_from_doc(doc, body)
        for table, rows in extracted.items():
            for row in rows:
                sha = str(row.get("content_sha256") or "")
                if sha and sha in existing_sha[table]:
                    continue  # 幂等跳过
                proposed[table].append(row)
    return {
        "enabled": True,
        "diff": proposed,
        "skipped_non_core_secondary": skipped_aux,
        "existing_counts": {k: len(v) for k, v in existing.items()},
    }


def structure_apply(project_id: str, *, actor_id: str) -> dict[str, Any]:
    """
    功能：人确认后合并写入三表。
    """
    dry = structure_dry_run(project_id)
    if not dry.get("enabled"):
        return dry
    root, writer, _ = _ctx(project_id)
    with writer.locked():
        applied = {}
        for name in ("api_catalog", "domain_ops", "rules_bounds"):
            fname = f"{name}.json"
            cur = _read_table(root, fname)
            add = list((dry.get("diff") or {}).get(name) or [])
            # 按 sha 去重合并
            have = {str(r.get("content_sha256") or "") for r in cur if isinstance(r, dict)}
            for row in add:
                sha = str(row.get("content_sha256") or "")
                if sha and sha in have:
                    continue
                cur.append(row)
                if sha:
                    have.add(sha)
            _write_table(writer, fname, cur)
            applied[name] = len(add)
        writer.append_approval(
            {
                "action": "structure_apply",
                "actor_id": actor_id,
                "applied": applied,
                "at": _utc_now_iso(),
            }
        )
    return {"enabled": True, "applied": applied, "diff": dry.get("diff")}


def dispatch_to_leaf(
    project_id: str,
    *,
    actor_id: str,
    project_name: str,
    module_name: str,
    function_name: str,
) -> dict[str, Any]:
    """
    功能：P2 将三表 hypothesis 行投影到叶 先验/假设.json。
    """
    try:
        root, writer, _ = _ctx(project_id)
    except ArwError as e:
        if e.code == "ARW_GATE_BLOCKED":
            return _disabled()
        raise
    rows: list[dict[str, Any]] = []
    for name in ("api_catalog.json", "domain_ops.json", "rules_bounds.json"):
        for r in _read_table(root, name):
            if isinstance(r, dict):
                item = dict(r)
                item["_table"] = name.replace(".json", "")
                rows.append(item)
    leaf = capability_function_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
    )
    prior_dir = leaf_prior_dir(leaf)
    prior_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "arw.prior.hypotheses.v1",
        "project_id": project_id,
        "updated_at": _utc_now_iso(),
        "hypotheses": rows,
    }
    path = leaf_hypotheses_path(leaf)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log_path = leaf_promotion_log_path(leaf)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "action": "dispatch",
                    "actor_id": actor_id,
                    "count": len(rows),
                    "at": _utc_now_iso(),
                },
                ensure_ascii=False,
            )
            + "\n"
        )
    with writer.locked():
        writer.append_approval(
            {
                "action": "dispatch_leaf",
                "actor_id": actor_id,
                "leaf": str(path),
                "count": len(rows),
            }
        )
    return {"enabled": True, "path": str(path), "count": len(rows)}


def promote_hypothesis(
    project_id: str,
    hypothesis_id: str,
    *,
    actor_id: str,
    status: str,
    project_name: str,
    module_name: str,
    function_name: str,
) -> dict[str, Any]:
    """
    功能：E5 升格 hypothesis→confirmed|rejected（改叶 hypotheses + 记 log）。
    """
    if status not in {"confirmed", "rejected", "rea_supported", "hypothesis"}:
        raise ArwError("ARW_VALIDATION_ERROR", f"非法升格状态: {status}")
    try:
        _ctx(project_id)
    except ArwError as e:
        if e.code == "ARW_GATE_BLOCKED":
            return _disabled()
        raise
    leaf = capability_function_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
    )
    path = leaf_hypotheses_path(leaf)
    if not path.is_file():
        raise ArwError("ARW_NOT_FOUND", "假设.json 不存在，请先 dispatch")
    data = json.loads(path.read_text(encoding="utf-8"))
    found = False
    for h in data.get("hypotheses") or []:
        if not isinstance(h, dict):
            continue
        hid = str(
            h.get("api_id")
            or h.get("op_id")
            or h.get("rule_id")
            or h.get("id")
            or ""
        )
        if hid == hypothesis_id:
            h["status"] = status
            h["promoted_at"] = _utc_now_iso()
            h["promoted_by"] = actor_id
            found = True
            break
    if not found:
        raise ArwError("ARW_NOT_FOUND", f"hypothesis 不存在: {hypothesis_id}")
    data["updated_at"] = _utc_now_iso()
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log_path = leaf_promotion_log_path(leaf)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "action": "promote",
                    "hypothesis_id": hypothesis_id,
                    "status": status,
                    "actor_id": actor_id,
                    "at": _utc_now_iso(),
                },
                ensure_ascii=False,
            )
            + "\n"
        )
    return {"enabled": True, "hypothesis_id": hypothesis_id, "status": status}
