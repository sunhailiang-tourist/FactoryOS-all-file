"""
Capability 服务。

功能：JSON Schema 校验、F2/F3 保真规则、DOMAIN_TEMPLATE 预填、draft 可改。
关联：能力元模型.schema.json · 产品 §C · S3 DoD。
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

import jsonschema

from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect

_SCHEMA = (
    Path(__file__).resolve().parents[5] / "03-机读契约" / "能力元模型.schema.json"
)
_TEMPLATES = Path(__file__).resolve().parent / "domain_templates"


def _load_schema() -> dict:
    return json.loads(_SCHEMA.read_text(encoding="utf-8"))


def validate_capability_doc(doc: dict[str, Any]) -> None:
    """Schema + 保真附加规则（保真码优先于泛化 VALIDATION）。"""
    fid = doc.get("fidelity")
    rules = doc.get("rule_sources") or []
    # 产品 §C：F2/F3 证据规则 → ARW_FIDELITY_MISMATCH（先于 schema，避免被 allOf 吞成 VALIDATION）
    if fid == "F2":
        if not rules:
            raise ArwError("ARW_FIDELITY_MISMATCH", "F2 必须含 rule_sources")
        kinds = {r.get("kind") for r in rules}
        if not (kinds & {"document", "human_signoff"}):
            raise ArwError(
                "ARW_FIDELITY_MISMATCH",
                "F2 的 rule_sources 须含 document 或 human_signoff",
            )
    if fid == "F3":
        if not rules or not any(r.get("kind") == "rea" for r in rules):
            raise ArwError("ARW_FIDELITY_MISMATCH", "F3 必须含 kind=rea 的 rule_sources")

    try:
        jsonschema.validate(instance=doc, schema=_load_schema())
    except jsonschema.ValidationError as exc:
        msg = exc.message
        # 仅看 validator 路径末级，避免 schema 全文含 rule_sources 误伤
        abs_path = list(exc.absolute_path)
        schema_path = list(exc.absolute_schema_path)
        if abs_path and abs_path[-1] == "rule_sources":
            raise ArwError("ARW_FIDELITY_MISMATCH", f"保真与 rule_sources 不匹配: {msg}") from exc
        if "eval_suite_ref" in abs_path or (
            "eval_suite_ref" in msg and "required" in schema_path
        ):
            raise ArwError("ARW_VALIDATION_ERROR", f"缺 eval_suite_ref 或非法: {msg}") from exc
        if "eval_suite_ref" in msg and doc.get("fidelity") == "F1":
            raise ArwError("ARW_VALIDATION_ERROR", f"缺 eval_suite_ref 或非法: {msg}") from exc
        raise ArwError("ARW_VALIDATION_ERROR", f"capability schema 失败: {msg}") from exc


def list_templates() -> list[str]:
    return sorted(p.stem for p in _TEMPLATES.glob("*.json"))


def get_template(name: str) -> dict[str, Any]:
    path = _TEMPLATES / f"{name}.json"
    if not path.is_file():
        raise ArwError("ARW_NOT_FOUND", f"模板不存在: {name}")
    return json.loads(path.read_text(encoding="utf-8"))


def create_capability(doc: dict[str, Any], actor_id: str) -> dict[str, Any]:
    validate_capability_doc(doc)
    cid = doc["capability_id"]
    conn = connect()
    try:
        exists = conn.execute("SELECT id FROM capabilities WHERE id=?", (cid,)).fetchone()
        if exists:
            raise ArwError("ARW_CONFLICT", f"capability 已存在: {cid}")
        conn.execute(
            """
            INSERT INTO capabilities(id, json_doc, status, fidelity, version)
            VALUES (?,?,?,?,?)
            """,
            (
                cid,
                json.dumps(doc, ensure_ascii=False),
                doc.get("status", "draft"),
                doc["fidelity"],
                doc["version"],
            ),
        )
        conn.commit()
    finally:
        conn.close()
    append_event("capability.created", {"id": cid}, actor_id=actor_id)
    if doc.get("status") == "in_review":
        from app.features.pipeline.stages import advance_capability_work_items

        advance_capability_work_items(cid, 4)
    return get_capability(cid)


def get_capability(cid: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM capabilities WHERE id=?", (cid,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"capability 不存在: {cid}")
        doc = json.loads(r["json_doc"])
        return {
            "id": r["id"],
            "status": r["status"],
            "fidelity": r["fidelity"],
            "version": r["version"],
            "capability": doc,
        }
    finally:
        conn.close()


def patch_capability(cid: str, patch: dict[str, Any], actor_id: str) -> dict[str, Any]:
    cur = get_capability(cid)
    if cur["status"] == "published":
        raise ArwError("ARW_PUBLISH_FROZEN", "已发布不可 PATCH，须升版")
    if cur["status"] not in {"draft", "in_review"}:
        raise ArwError("ARW_CONFLICT", f"状态 {cur['status']} 不可 PATCH")
    doc = {**cur["capability"], **patch}
    validate_capability_doc(doc)
    conn = connect()
    try:
        conn.execute(
            """
            UPDATE capabilities
            SET json_doc=?, status=?, fidelity=?, version=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (
                json.dumps(doc, ensure_ascii=False),
                doc.get("status", cur["status"]),
                doc["fidelity"],
                doc["version"],
                cid,
            ),
        )
        conn.commit()
    finally:
        conn.close()
    append_event("capability.patched", {"id": cid}, actor_id=actor_id)
    # 架构：capability 提交审核 → stage 3→4
    if doc.get("status") == "in_review":
        from app.features.pipeline.stages import advance_capability_work_items

        advance_capability_work_items(cid, 4)
    return get_capability(cid)


def list_capabilities() -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, status, fidelity, version FROM capabilities ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def set_status(cid: str, status: str) -> None:
    conn = connect()
    try:
        conn.execute(
            "UPDATE capabilities SET status=?, updated_at=datetime('now') WHERE id=?",
            (status, cid),
        )
        conn.commit()
    finally:
        conn.close()
