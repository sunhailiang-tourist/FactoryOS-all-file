"""
项目 / 地图 HITL / 按叶开拆服务。

功能：双验通建项、草案树、准入编辑、确认门、leaf reverse Job。
业务含义：业务人签发地图后才可按闭环叶逆向；精度靠结构化字段而非对话。
上游：controller · Web。下游：secret_store · web_probe · db_readonly · map_discover。
关联文档：产品设计-V1-项目地图HITL.md。
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any

from adapters import db_readonly
from adapters.map_discover import discover_candidate_tree
from adapters.web_probe import probe_web
from app.features.projects import catalog_jobs
from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.secret_store import get_secret, put_secret
from app.platform.catalog_lock import catalog_job_lock
from app.platform.sqlite_meta import connect
from app.platform.workspace import catalog_dir, standby_dir

_NODE_STATUSES = {"draft", "suspect", "confirmed", "rejected"}
_LIFECYCLES = {"draft", "suspect", "standby", "rejected"}


def _project_public(row: dict[str, Any]) -> dict[str, Any]:
    """对外投影：不含密钥明文。"""
    out = dict(row)
    for k in ("web_probe_json", "sql_probe_json"):
        raw = out.get(k)
        if isinstance(raw, str) and raw:
            try:
                out[k.replace("_json", "")] = json.loads(raw)
            except json.JSONDecodeError:
                out[k.replace("_json", "")] = None
        out.pop(k, None)
    out["probe_ok"] = bool(out.get("probe_ok"))
    return out


def _node_public(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    out["closed_loop"] = bool(out.get("closed_loop"))
    out["candidate_closed_loop"] = bool(out.get("candidate_closed_loop"))
    out["lifecycle"] = out.get("lifecycle") or "draft"
    out["sop_grade"] = out.get("sop_grade") or "catalog_only"
    for jk, key in (
        ("inputs_json", "inputs"),
        ("outputs_json", "outputs"),
        ("gold_samples_json", "gold_samples"),
        ("provenance_json", "provenance"),
        ("probe_json", "probe"),
        ("reconcile_json", "reconcile"),
        ("structure_json", "structure"),
    ):
        raw = out.pop(jk, None)
        if raw:
            try:
                out[key] = json.loads(raw)
            except json.JSONDecodeError:
                out[key] = [] if key == "gold_samples" else {}
        else:
            out[key] = [] if key == "gold_samples" else ({} if key != "gold_samples" else [])
    return out


def _form_id_from_node(node: dict[str, Any]) -> str:
    inputs = node.get("inputs") or {}
    if isinstance(inputs, dict):
        return str(inputs.get("form_id") or "").strip()
    return ""


def create_project(
    *,
    name: str,
    system_label: str,
    web_url: str,
    web_user: str,
    web_password: str,
    sql_host: str,
    sql_port: int,
    sql_user: str,
    sql_password: str,
    sql_database: str,
    actor_id: str,
    skip_live_sql: bool = False,
) -> dict[str, Any]:
    """
    创建项目并执行双通道探测。

    功能：写 secret_ref、跑 web/sql probe，仅双绿置 probe_ok。
    业务含义：初始化锁定目标系统，未验通不可梳理/开拆。
    参数：skip_live_sql=True 时 SQL 仅校验字段并做写禁自检（单测用）。
    """
    if not (name or "").strip():
        raise ArwError("ARW_VALIDATION_ERROR", "name 必填")
    if not (system_label or "").strip():
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "系统标签必填：用作工作区目录名「项目组/{标签}/」（先验资料、规则文档、连接配置）；可与项目名称相同",
        )

    web_ref = put_secret(
        "web",
        {"url": web_url, "username": web_user, "password": web_password},
    )
    sql_ref = put_secret(
        "sql",
        {
            "host": sql_host,
            "port": int(sql_port or 1433),
            "user": sql_user,
            "password": sql_password,
            "database": sql_database or "master",
        },
    )

    web_probe = probe_web(url=web_url, username=web_user, password=web_password)
    sql_probe = _probe_sql(
        host=sql_host,
        port=int(sql_port or 1433),
        user=sql_user,
        password=sql_password,
        database=sql_database or "master",
        skip_live=skip_live_sql,
    )

    web_ok = bool(web_probe.get("reachable") and web_probe.get("credentials_present"))
    sql_ok = bool(sql_probe.get("reachable"))
    probe_ok = 1 if (web_ok and sql_ok) else 0

    # 未双绿不落库，避免列表堆「未就绪」垃圾项目
    if not probe_ok:
        raise ArwError(
            "ARW_TARGET_UNREACHABLE",
            "双通道探测未绿，未创建项目",
            data={"web_probe": web_probe, "sql_probe": sql_probe, "web_ok": web_ok, "sql_ok": sql_ok},
        )

    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO projects(
              id, name, system_label, map_status,
              web_probe_json, sql_probe_json,
              web_secret_ref, sql_secret_ref, probe_ok
            ) VALUES (?,?,?,?,?,?,?,?,?)
            """,
            (
                pid,
                name.strip(),
                system_label.strip(),
                "empty",
                json.dumps(web_probe, ensure_ascii=False),
                json.dumps(sql_probe, ensure_ascii=False),
                web_ref,
                sql_ref,
                probe_ok,
            ),
        )
        conn.commit()
    finally:
        conn.close()

    row = get_project(pid)
    append_event(
        "project.created",
        {"project_id": pid, "probe_ok": True, "web_ok": web_ok, "sql_ok": sql_ok},
        actor_id=actor_id,
    )
    return {**row, "ready": True}


def delete_project(project_id: str, actor_id: str) -> dict[str, Any]:
    """
    删除项目及其地图节点。

    功能：清理 Meta 中的 project + map_nodes。
    业务含义：去掉试探失败或无用的项目行。
    """
    get_project(project_id)
    conn = connect()
    try:
        conn.execute("DELETE FROM map_nodes WHERE project_id=?", (project_id,))
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
        conn.commit()
    finally:
        conn.close()
    append_event("project.deleted", {"project_id": project_id}, actor_id=actor_id)
    return {"deleted": True, "id": project_id}


def purge_unready_projects(actor_id: str) -> dict[str, Any]:
    """
    批量删除 probe_ok=0 的项目。

    功能：一键清列表垃圾数据。
    """
    conn = connect()
    try:
        ids = [
            r["id"]
            for r in conn.execute("SELECT id FROM projects WHERE probe_ok=0").fetchall()
        ]
        for pid in ids:
            conn.execute("DELETE FROM map_nodes WHERE project_id=?", (pid,))
        conn.execute("DELETE FROM projects WHERE probe_ok=0")
        conn.commit()
    finally:
        conn.close()
    append_event("project.purge_unready", {"count": len(ids), "ids": ids}, actor_id=actor_id)
    return {"deleted_count": len(ids), "ids": ids}


def _probe_sql(
    *,
    host: str,
    port: int,
    user: str,
    password: str,
    database: str,
    skip_live: bool,
) -> dict[str, Any]:
    if not (host or "").strip() or not (user or "").strip() or not password:
        return {"reachable": False, "error": "sql_fields_incomplete"}
    try:
        # 写禁自检始终执行
        db_readonly.assert_write_forbidden("UPDATE t SET x=1")
    except db_readonly.ReadOnlyViolation:
        pass
    except Exception as exc:  # noqa: BLE001
        return {"reachable": False, "error": f"readonly_guard:{exc}"}

    if skip_live:
        return {
            "reachable": True,
            "latency_ms": 0,
            "mode": "fields_only",
            "write_guard_ok": True,
        }
    try:
        cfg = db_readonly.config_from_fields(
            host=host, port=port, user=user, password=password, database=database
        )
        result = db_readonly.probe_readonly(cfg)
        return {**result, "mode": "live", "write_guard_ok": True}
    except db_readonly.ReadOnlyViolation as exc:
        return {"reachable": False, "error": "readonly_violation", "detail": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"reachable": False, "error": type(exc).__name__, "detail": str(exc)[:200]}


def get_project(pid: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"project 不存在: {pid}")
        return _project_public(dict(r))
    finally:
        conn.close()


def list_projects() -> list[dict[str, Any]]:
    conn = connect()
    try:
        rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
        return [_project_public(dict(r)) for r in rows]
    finally:
        conn.close()


def _require_probe_ok(project: dict[str, Any]) -> None:
    if not project.get("probe_ok"):
        raise ArwError("ARW_GATE_BLOCKED", "双通道探测未绿，禁止地图/开拆操作")


def discover_map(project_id: str, actor_id: str) -> dict[str, Any]:
    """
    全量抓取目标系统功能目录（覆盖旧草案）。

    功能：用项目 SQL Secret 读目标系统菜单元数据 → map_nodes；map_status→draft。
    业务含义：先真实目录，再点选开拆；禁止夹具冒充（除非单测 fixture 模式）。
    """
    project = get_project(project_id)
    _require_probe_ok(project)
    if project.get("map_status") == "confirmed":
        raise ArwError("ARW_CONFLICT", "地图已确认，禁止重新 discover；请新建项目或先废止确认（V1 不支持）")

    # 从 Meta 再取 secret_ref（public 投影里仍有）
    conn0 = connect()
    try:
        raw = conn0.execute(
            "SELECT sql_secret_ref FROM projects WHERE id=?", (project_id,)
        ).fetchone()
    finally:
        conn0.close()
    if not raw or not raw["sql_secret_ref"]:
        raise ArwError("ARW_VALIDATION_ERROR", "项目缺少 sql_secret_ref")
    sec = get_secret(raw["sql_secret_ref"])
    sql_cfg = db_readonly.config_from_fields(
        host=str(sec.get("host") or ""),
        port=int(sec.get("port") or 1433),
        user=str(sec.get("user") or ""),
        password=str(sec.get("password") or ""),
        database=str(sec.get("database") or "master"),
    )

    with catalog_job_lock(project_id, "discover"):
        candidates = discover_candidate_tree(
            system_label=project["system_label"],
            sql_cfg=sql_cfg,
        )
        fn_count = sum(1 for c in candidates if c.get("kind") == "function")
        mod_count = sum(1 for c in candidates if c.get("kind") == "module")
        # 绝对门禁：空树不得 DELETE，否则目录被掏空且难自愈
        if not candidates or fn_count <= 0:
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                "抓取结果为空或无功能叶，拒绝覆盖本地目录（保护已有 Meta）",
                data={"node_count": len(candidates), "function_count": fn_count},
            )

        # 再抓取前：对象级只留 sop_grade；菜单级用「模块名+菜单名+FormId」留整份档案。
        grade_by_fid: dict[str, str] = {}
        menu_archive: dict[tuple[str, str, str], dict[str, Any]] = {}
        rank = {"rea_reachable": 3, "sop_ready": 2, "blocked": 1}
        conn0 = connect()
        try:
            old_rows = conn0.execute(
                """
                SELECT id, parent_id, kind, name, inputs_json, sop_grade, structure_json,
                       verb, closed_loop, lifecycle, confuse_with, gold_samples_json, status
                FROM map_nodes
                WHERE project_id=?
                """,
                (project_id,),
            ).fetchall()
            name_by_id = {str(r["id"]): str(r["name"] or "") for r in old_rows}
            for r in old_rows:
                if r["kind"] != "function":
                    continue
                try:
                    inputs = json.loads(r["inputs_json"] or "{}")
                except json.JSONDecodeError:
                    inputs = {}
                fid = str(inputs.get("form_id") or "").strip()
                if not fid:
                    continue
                grade = (r["sop_grade"] or "catalog_only").strip()
                if grade in ("catalog_only", ""):
                    continue
                prev_grade = grade_by_fid.get(fid)
                if prev_grade is None or rank.get(grade, 0) >= rank.get(prev_grade, 0):
                    grade_by_fid[fid] = grade
                module_name = name_by_id.get(str(r["parent_id"] or ""), "")
                menu_name = str(r["name"] or "")
                key = (module_name, menu_name, fid)
                prev_menu = menu_archive.get(key)
                if prev_menu is None or rank.get(grade, 0) >= rank.get(str(prev_menu.get("sop_grade") or ""), 0):
                    menu_archive[key] = {
                        "sop_grade": grade,
                        "structure_json": r["structure_json"],
                        "verb": r["verb"] or "",
                        "closed_loop": int(r["closed_loop"] or 0),
                        "lifecycle": r["lifecycle"] or "draft",
                        "confuse_with": r["confuse_with"] or "",
                        "gold_samples_json": r["gold_samples_json"],
                        "status": r["status"] or "draft",
                    }
        finally:
            conn0.close()

        key_to_id: dict[str, str] = {}
        cand_by_temp = {c["temp_key"]: c for c in candidates}
        restored = 0
        conn = connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM map_nodes WHERE project_id=?", (project_id,))
            for c in candidates:
                key_to_id[c["temp_key"]] = str(uuid.uuid4())
            for c in candidates:
                nid = key_to_id[c["temp_key"]]
                parent_id = key_to_id.get(c["parent_key"]) if c.get("parent_key") else None
                path_parts = _build_path_names(candidates, c["temp_key"], key_to_id)
                path = "/".join(path_parts)
                cand = 1 if c.get("closed_loop") else 0
                life = "suspect" if (c.get("status") == "suspect") else "draft"
                provenance = {
                    "source": c.get("source_hint") or "sql:T_META_CONSOLEDETAIL",
                    "confidence": "catalog_metadata",
                    "candidate_closed_loop": bool(cand),
                    "note": "candidates≠truth；须人工升待命",
                }
                inputs = c.get("inputs") or {}
                form_id = (
                    str(inputs.get("form_id") or "").strip()
                    if isinstance(inputs, dict)
                    else ""
                )
                grade = grade_by_fid.get(form_id) if form_id else None
                parent = cand_by_temp.get(c.get("parent_key")) if c.get("parent_key") else None
                module_name = str(parent.get("name") or "") if isinstance(parent, dict) else ""
                menu_snap = (
                    menu_archive.get((module_name, str(c.get("name") or ""), form_id))
                    if form_id
                    else None
                )
                sop_grade = "catalog_only"
                structure_json = None
                verb = c.get("verb") or ""
                closed_loop = 0
                confuse = c.get("confuse_with") or ""
                gold = json.dumps(c.get("gold_samples") or [], ensure_ascii=False)
                status = c.get("status") or "draft"
                if grade:
                    sop_grade = grade
                    restored += 1
                    provenance["precheck_restored"] = True
                    provenance["restored_grade"] = sop_grade
                if menu_snap:
                    structure_json = menu_snap["structure_json"]
                    verb = menu_snap["verb"] or verb
                    closed_loop = int(menu_snap["closed_loop"] or 0)
                    life = menu_snap["lifecycle"] or life
                    confuse = menu_snap["confuse_with"] or confuse
                    if menu_snap.get("gold_samples_json"):
                        gold = menu_snap["gold_samples_json"]
                    status = menu_snap["status"] or status
                conn.execute(
                    """
                    INSERT INTO map_nodes(
                      id, project_id, parent_id, kind, name, path, status, lifecycle,
                      closed_loop, candidate_closed_loop, verb, inputs_json, outputs_json,
                      confuse_with, gold_samples_json, source_hint, provenance_json,
                      sop_grade, structure_json
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        nid,
                        project_id,
                        parent_id,
                        c["kind"],
                        c["name"],
                        path,
                        status,
                        life,
                        closed_loop,
                        cand,
                        verb,
                        json.dumps(
                            inputs if isinstance(inputs, dict) else {}, ensure_ascii=False
                        ),
                        json.dumps(c.get("outputs") or {}, ensure_ascii=False),
                        confuse,
                        gold,
                        c.get("source_hint") or "",
                        json.dumps(provenance, ensure_ascii=False),
                        sop_grade,
                        structure_json,
                    ),
                )
            conn.execute(
                """
                UPDATE projects SET map_status='draft', updated_at=datetime('now')
                WHERE id=?
                """,
                (project_id,),
            )
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:  # noqa: BLE001
                pass
            raise
        finally:
            conn.close()

        phase = "structure_prechecked" if restored > 0 else "catalog_only"
        cdir = catalog_dir(project_id)
        report_path = cdir / "structure_precheck_report.json"
        if restored == 0 and report_path.exists():
            stale = cdir / "structure_precheck_report.json.stale"
            report_path.replace(stale)
        elif restored > 0:
            sm = map_summary(project_id)
            fresh = {
                "project_id": project_id,
                "functions": fn_count,
                "modules": mod_count,
                "sop_ready": sm["totals"]["sop_ready"],
                "blocked": sm["totals"]["blocked"],
                "sop_ready_leaves": restored,
                "mode": "restored_after_rediscover",
                "dedupe_policy": "form_id_within_module",
                "catalog_phase": "structure_prechecked",
                "restored_leaves": restored,
            }
            report_path.write_text(
                json.dumps(fresh, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        (cdir / "catalog_phase.json").write_text(
            json.dumps(
                {
                    "phase": phase,
                    "functions": fn_count,
                    "modules": mod_count,
                    "precheck_restored_leaves": restored,
                    "note": (
                        "再抓取已按 FormId 恢复预核"
                        if restored
                        else "仅目录；须跑 L1 才有独立 SOP 数"
                    ),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        append_event(
            "project.map.discover",
            {
                "project_id": project_id,
                "node_count": len(candidates),
                "function_count": fn_count,
                "module_count": mod_count,
                "precheck_restored_leaves": restored,
                "catalog_phase": phase,
                "source": "sql:T_META_CONSOLEDETAIL",
            },
            actor_id=actor_id,
        )
        out = get_map(project_id)
        out["discover_meta"] = {
            "precheck_restored_leaves": restored,
            "catalog_phase": phase,
            "function_count": fn_count,
            "module_count": mod_count,
        }
        return out


def _build_path_names(candidates: list[dict[str, Any]], temp_key: str, _ids: dict[str, str]) -> list[str]:
    by_key = {c["temp_key"]: c for c in candidates}
    names: list[str] = []
    cur: str | None = temp_key
    seen = set()
    while cur and cur not in seen:
        seen.add(cur)
        node = by_key[cur]
        names.append(node["name"])
        cur = node.get("parent_key")
    names.reverse()
    return names


def get_map(project_id: str) -> dict[str, Any]:
    project = get_project(project_id)
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT * FROM map_nodes WHERE project_id=? ORDER BY kind, name",
            (project_id,),
        ).fetchall()
        nodes = [_node_public(dict(r)) for r in rows]
    finally:
        conn.close()
    suspects = [n for n in nodes if n.get("status") == "suspect" or n.get("lifecycle") == "suspect"]
    fns = [n for n in nodes if n.get("kind") == "function"]
    return {
        "project": project,
        "nodes": nodes,
        "suspect_count": len(suspects),
        "function_count": len(fns),
        "standby_count": sum(1 for n in fns if n.get("lifecycle") == "standby"),
        "candidate_count": sum(1 for n in fns if n.get("candidate_closed_loop")),
        "sop_ready_menu_leaves": sum(
            1 for n in fns if catalog_jobs.is_sop_openable(n.get("sop_grade"))
        ),
    }


def get_node(project_id: str, node_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute(
            "SELECT * FROM map_nodes WHERE id=? AND project_id=?",
            (node_id, project_id),
        ).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"map node 不存在: {node_id}")
        return _node_public(dict(r))
    finally:
        conn.close()


def update_node(
    project_id: str,
    node_id: str,
    *,
    actor_id: str,
    name: str | None = None,
    parent_id: str | None = None,
    status: str | None = None,
    closed_loop: bool | None = None,
    verb: str | None = None,
    inputs: dict[str, Any] | None = None,
    outputs: dict[str, Any] | None = None,
    confuse_with: str | None = None,
    gold_samples: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    业务人调整精度：改准入表 / 易混 / 黄金 / 状态。

    功能：PATCH 节点字段；已确认地图上改叶会打回 draft（需重新 confirm）。
    """
    project = get_project(project_id)
    _require_probe_ok(project)
    node = get_node(project_id, node_id)
    if status is not None and status not in _NODE_STATUSES:
        raise ArwError("ARW_VALIDATION_ERROR", f"status 须为 {_NODE_STATUSES}")

    fields: dict[str, Any] = {}
    if name is not None:
        fields["name"] = name.strip()
    if parent_id is not None:
        fields["parent_id"] = parent_id or None
    if status is not None:
        fields["status"] = status
    if closed_loop is not None:
        fields["closed_loop"] = 1 if closed_loop else 0
    if verb is not None:
        fields["verb"] = verb
    if inputs is not None:
        fields["inputs_json"] = json.dumps(inputs, ensure_ascii=False)
    if outputs is not None:
        fields["outputs_json"] = json.dumps(outputs, ensure_ascii=False)
    if confuse_with is not None:
        fields["confuse_with"] = confuse_with
    if gold_samples is not None:
        fields["gold_samples_json"] = json.dumps(gold_samples, ensure_ascii=False)

    if not fields:
        return node

    sets = ", ".join(f"{k}=?" for k in fields)
    vals = list(fields.values()) + [node_id, project_id]
    conn = connect()
    try:
        conn.execute(
            f"UPDATE map_nodes SET {sets}, updated_at=datetime('now') WHERE id=? AND project_id=?",
            vals,
        )
        if project.get("map_status") == "confirmed":
            conn.execute(
                "UPDATE projects SET map_status='draft', confirmed_at=NULL, confirmed_by=NULL, updated_at=datetime('now') WHERE id=?",
                (project_id,),
            )
        conn.commit()
    finally:
        conn.close()

    append_event(
        "project.map.node_update",
        {"project_id": project_id, "node_id": node_id, "fields": list(fields.keys())},
        actor_id=actor_id,
    )
    return get_node(project_id, node_id)


def _write_structure_json(project_id: str, node_id: str, structure: dict[str, Any]) -> None:
    conn = connect()
    try:
        conn.execute(
            """
            UPDATE map_nodes
            SET structure_json=?, updated_at=datetime('now')
            WHERE id=? AND project_id=?
            """,
            (json.dumps(structure, ensure_ascii=False), node_id, project_id),
        )
        conn.commit()
    finally:
        conn.close()


def put_business_flow(
    project_id: str,
    node_id: str,
    actor_id: str,
    flow: dict[str, Any],
) -> dict[str, Any]:
    """
    人编辑业务流（「+」增节点等）。标 human_edited，清空通过态，须再核查。
    """
    from copy import deepcopy

    project = get_project(project_id)
    _require_probe_ok(project)
    node = get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可编辑业务流")
    structure = dict(node.get("structure") or {})
    profile = dict(structure.get("profile") or {})
    body = deepcopy(flow) if isinstance(flow, dict) else {}
    stored = profile.get("business_flow") if isinstance(profile.get("business_flow"), dict) else {}
    for key in ("shape", "coverage"):
        raw = body.get(key, None)
        blank = raw is None or (isinstance(raw, str) and not str(raw).strip())
        if not blank:
            continue
        prev = stored.get(key)
        if isinstance(prev, str) and prev.strip():
            body[key] = prev.strip()
        else:
            body.pop(key, None)
    body["schema"] = "arw.business_flow.v1"
    body["status"] = "human_edited"
    body["verify"] = {
        "engine": "deterministic_v1",
        "last_result": "pending",
        "reasons": [],
        "checked_at": None,
    }
    profile["business_flow"] = body
    structure["profile"] = profile
    _write_structure_json(project_id, node_id, structure)
    append_event(
        "project.node.flow_put",
        {"project_id": project_id, "node_id": node_id},
        actor_id=actor_id,
    )
    return get_node(project_id, node_id)


def ensure_business_flow_node(
    project_id: str,
    node_id: str,
    actor_id: str,
) -> dict[str, Any]:
    """
    从元数据重生业务流。

    有 form_id 时始终单叶重拉 FKERNELXML 再抽 ops（让抽取修复立刻生效，
    不必整库 L1）；无 form_id 时回落已有 profile.ops。零 LLM。
    """
    from adapters.function_profile import build_profile, extract_ops
    from adapters.function_profile.business_flow import build_business_flow, is_injectable
    from app.features.projects.catalog_jobs import _live_structure_raw

    project = get_project(project_id)
    _require_probe_ok(project)
    node = get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可生成业务流")
    structure = dict(node.get("structure") or {})
    profile = dict(structure.get("profile") or {})
    ops = list(profile.get("ops") or [])
    refreshed = False
    form_id = ""
    if isinstance(node.get("inputs"), dict):
        form_id = str(node["inputs"].get("form_id") or "").strip()
    form_id = form_id or str(structure.get("form_id") or profile.get("identity", {}).get("form_id") or "").strip()

    if form_id:
        # 始终重拉：旧 profile 可能只有 Edit/Delete（未读 ClassName 后缀）
        try:
            cfg = _project_sql_cfg(project_id)
            raw, object_name, xml = _live_structure_raw(form_id, cfg)
            new_ops = extract_ops(xml or "", limit=None)
            if new_ops:
                refreshed = True
                main = str(raw.get("main_table") or structure.get("main_table") or "")
                phys = bool(raw.get("physical_table_ok") or structure.get("physical_table_ok"))
                profile = build_profile(
                    menu_name=str(node.get("name") or ""),
                    path=str(node.get("path") or ""),
                    form_id=form_id,
                    object_name=object_name
                    or str((profile.get("identity") or {}).get("object_name") or ""),
                    xml=xml or "",
                    main_table=main,
                    physical_table_ok=phys,
                )
                gate_keys = (
                    "ok",
                    "reason",
                    "form_id",
                    "main_table",
                    "physical_table_ok",
                    "objecttype_hit",
                )
                structure = {
                    **structure,
                    **{k: raw[k] for k in gate_keys if k in raw},
                    "profile": profile,
                    "mode": structure.get("mode") or "live_sql",
                }
                ops = list(profile.get("ops") or [])
        except ArwError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                f"单叶补抽 FormOperation 失败：{type(exc).__name__}",
                data={"form_id": form_id},
            ) from exc

    if not ops:
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "该对象元数据中未解析到 FormOperation；可点「本功能预核」/「模块预核」或全量 L1",
            data={"hint": "function_module_or_full_precheck", "form_id": form_id or None},
        )
    classify = profile.get("classify") if isinstance(profile.get("classify"), dict) else {}
    kind = str(classify.get("kind") or "")
    flow = build_business_flow(
        ops,
        sources_absent=["convert_rules", "bf_process", "har_event_log"],
        auto_verify=True,
        classify_kind=kind or None,
    )
    profile["business_flow"] = flow
    profile["ops"] = ops
    profile["ops_coverage"] = "full"
    structure["profile"] = profile
    _write_structure_json(project_id, node_id, structure)
    append_event(
        "project.node.flow_ensure",
        {
            "project_id": project_id,
            "node_id": node_id,
            "status": flow.get("status"),
            "node_count": len(flow.get("nodes") or []),
            "ops_refreshed": refreshed,
        },
        actor_id=actor_id,
    )
    return {
        "node_id": node_id,
        "business_flow": flow,
        "injectable": is_injectable(flow),
        "ops_refreshed": refreshed,
        "ops_count": len(ops),
        "node": get_node(project_id, node_id),
    }

def suggest_flow_mapping(
    project_id: str,
    node_id: str,
    actor_id: str,
    *,
    user_description: str,
) -> dict[str, Any]:
    """
    业务描述 → 本叶 FormOperation 候选（本刀仅 heuristic_v1）。

    不写 profile、不标 verified。
    """
    from adapters.flow_suggest import suggest_from_description

    project = get_project(project_id)
    _require_probe_ok(project)
    node = get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可建议业务流映射")
    structure = node.get("structure") if isinstance(node.get("structure"), dict) else {}
    profile = structure.get("profile") if isinstance(structure.get("profile"), dict) else {}
    ops = list(profile.get("ops") or [])
    if not ops:
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "本叶尚无 FormOperation；请先结构预核或「从元数据重新生成」",
        )
    result = suggest_from_description(user_description or "", ops)
    append_event(
        "project.node.flow_suggest",
        {
            "project_id": project_id,
            "node_id": node_id,
            "engine": result.get("engine"),
            "candidate_count": len(result.get("candidates") or []),
        },
        actor_id=actor_id,
    )
    return result


def verify_business_flow_node(
    project_id: str,
    node_id: str,
    actor_id: str,
    flow: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    核查确认：先按业务意图匹配本叶元数据（本刀启发式），再确定性规则核查。

    通过则回写 verified；失败写 rejected+reasons。匹配不单独绿灯。
    """
    from copy import deepcopy

    from adapters.function_profile.business_flow import is_injectable, verify_business_flow

    project = get_project(project_id)
    _require_probe_ok(project)
    node = get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可核查业务流")
    structure = dict(node.get("structure") or {})
    profile = dict(structure.get("profile") or {})
    ops = list(profile.get("ops") or [])
    current = deepcopy(flow) if isinstance(flow, dict) else deepcopy(profile.get("business_flow") or {})
    if not current:
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "无业务流可核查；请点「生成业务流」或再跑结构预核",
        )
    result = verify_business_flow(current, ops=ops, write_back=True, match_intents=True)
    verify = result.get("verify") if isinstance(result.get("verify"), dict) else {}
    verify["confirmed_by"] = "human"
    result["verify"] = verify
    profile["business_flow"] = result
    structure["profile"] = profile
    _write_structure_json(project_id, node_id, structure)
    matched = sum(
        1
        for n in (result.get("nodes") or [])
        if isinstance(n, dict) and n.get("origin") == "human" and n.get("mapped_op_id")
    )
    append_event(
        "project.node.flow_verify",
        {
            "project_id": project_id,
            "node_id": node_id,
            "result": result.get("verify", {}).get("last_result"),
            "status": result.get("status"),
            "intent_matched": matched,
        },
        actor_id=actor_id,
    )
    return {
        "node_id": node_id,
        "business_flow": result,
        "injectable": is_injectable(result),
    }


def confirm_map(project_id: str, actor_id: str) -> dict[str, Any]:
    """
    签发功能地图。

    功能：无 suspect 时将 draft 功能叶升 confirmed，map_status→confirmed。
    业务含义：人确认后才允许逆向。
    """
    project = get_project(project_id)
    _require_probe_ok(project)
    m = get_map(project_id)
    if not m["nodes"]:
        raise ArwError("ARW_VALIDATION_ERROR", "地图为空，请先 discover")
    if m["suspect_count"] > 0:
        raise ArwError(
            "ARW_GATE_BLOCKED",
            f"仍有 {m['suspect_count']} 个存疑节点，请先在存疑队列处理",
            data={"suspect_count": m["suspect_count"]},
        )

    conn = connect()
    try:
        conn.execute(
            """
            UPDATE map_nodes SET status='confirmed', updated_at=datetime('now')
            WHERE project_id=? AND status='draft'
            """,
            (project_id,),
        )
        conn.execute(
            """
            UPDATE projects SET map_status='confirmed', confirmed_at=datetime('now'),
              confirmed_by=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (actor_id, project_id),
        )
        conn.commit()
    finally:
        conn.close()

    append_event("project.map.confirm", {"project_id": project_id}, actor_id=actor_id)
    return get_map(project_id)


def list_suspects(project_id: str) -> list[dict[str, Any]]:
    m = get_map(project_id)
    return [n for n in m["nodes"] if n.get("status") == "suspect"]


def map_summary(project_id: str) -> dict[str, Any]:
    """
    按模块汇总：菜单叶 / 独立 SOP / 阻断 / REA 可达 / 待命。

    去重策略：form_id_within_module（同模块多菜单同 FormId 计 1）。
    绝对门禁：sop_ready 与 blocked 必须同口径（均为模块内 FormId 去重），
    禁止「SOP 去重 + 阻断按叶」混加导致顶栏对不上。
    叶级原数另出 sop_ready_leaves / blocked_leaves，供对照。
    """
    m = get_map(project_id)
    nodes = m["nodes"]
    # 只计 SUBFUNC 模块；旧数据曾把子系统写成 kind=module，须排除
    modules = [
        n
        for n in nodes
        if n.get("kind") == "module"
        and "T_META_SUBSYSTEM" not in str(n.get("source_hint") or "")
    ]
    rows: list[dict[str, Any]] = []
    for mod in modules:
        children = [
            n
            for n in nodes
            if n.get("kind") == "function" and n.get("parent_id") == mod["id"]
        ]
        ready_fids: set[str] = set()
        rea_fids: set[str] = set()
        blocked_fids: set[str] = set()
        ready_leaves = 0
        blocked_leaves = 0
        for n in children:
            fid = _form_id_from_node(n)
            grade = n.get("sop_grade") or "catalog_only"
            key = fid if fid else f"__node:{n['id']}"
            if grade == "blocked":
                blocked_leaves += 1
                blocked_fids.add(key)
            if grade == "rea_reachable":
                ready_leaves += 1
                rea_fids.add(key)
                ready_fids.add(key)
            elif grade == "sop_ready":
                ready_leaves += 1
                ready_fids.add(key)
        rows.append(
            {
                "module_id": mod["id"],
                "module_name": mod["name"],
                "path": mod.get("path"),
                "menu_leaves": len(children),
                "function_total": len(children),
                "sop_ready": len(ready_fids),
                "sop_ready_leaves": ready_leaves,
                "rea_ok": len(rea_fids),
                "blocked": len(blocked_fids),
                "blocked_leaves": blocked_leaves,
                "standby": sum(1 for n in children if n.get("lifecycle") == "standby"),
                "suspect": sum(
                    1
                    for n in children
                    if n.get("status") == "suspect" or n.get("lifecycle") == "suspect"
                ),
                "candidate_closed_loop": sum(
                    1 for n in children if n.get("candidate_closed_loop")
                ),
            }
        )
    rows.sort(key=lambda r: (-r["sop_ready"], -r["menu_leaves"], r["module_name"] or ""))
    with_leaves = [r for r in rows if r["menu_leaves"] > 0]
    sop_total = sum(r["sop_ready"] for r in with_leaves)
    blocked_total = sum(r["blocked"] for r in with_leaves)
    sop_leaves_total = sum(r["sop_ready_leaves"] for r in with_leaves)
    blocked_leaves_total = sum(r["blocked_leaves"] for r in with_leaves)
    prechecked = sop_leaves_total + blocked_leaves_total > 0
    phase = "structure_prechecked" if prechecked else (
        "catalog_only" if m["function_count"] > 0 else "empty"
    )
    return {
        "project": m["project"],
        "dedupe_policy": "form_id_within_module",
        "catalog_phase": phase,
        "precheck_needed": m["function_count"] > 0 and not prechecked,
        "totals": {
            "modules": len(with_leaves),
            "menu_leaves": m["function_count"],
            "functions": m["function_count"],
            "sop_ready": sop_total,
            "sop_ready_leaves": sop_leaves_total,
            "rea_ok": sum(r["rea_ok"] for r in with_leaves),
            "blocked": blocked_total,
            "blocked_leaves": blocked_leaves_total,
            "standby": m.get("standby_count", 0),
            "suspects": m["suspect_count"],
            "candidates_legacy": m.get("candidate_count", 0),
            "modules_listed": len(rows),
        },
        "modules": rows,
    }


def list_module_functions(project_id: str, module_id: str) -> dict[str, Any]:
    """模块下功能列表（钻取）。"""
    m = get_map(project_id)
    mod = next((n for n in m["nodes"] if n["id"] == module_id and n.get("kind") == "module"), None)
    if not mod:
        raise ArwError("ARW_NOT_FOUND", f"module 不存在: {module_id}")
    children = [
        n
        for n in m["nodes"]
        if n.get("kind") == "function" and n.get("parent_id") == module_id
    ]
    children.sort(key=lambda n: (0 if catalog_jobs.is_sop_openable(n.get("sop_grade")) else 1, n.get("name") or ""))
    return {"module": mod, "functions": children, "count": len(children)}


def promote_standby(project_id: str, node_id: str, actor_id: str) -> dict[str, Any]:
    """
    人工将功能叶升为 standby，并落待命包。

    门禁：sop_ready|rea_reachable + 人工闭环+动词；默认不自动升。
    """
    project = get_project(project_id)
    _require_probe_ok(project)
    node = get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可升待命")
    if not catalog_jobs.is_sop_openable(node.get("sop_grade")):
        raise ArwError(
            "ARW_GATE_BLOCKED",
            "须先跑结构预核且为 sop_ready/rea_reachable；关键词候选不可升待命",
            data={"sop_grade": node.get("sop_grade"), "structure": node.get("structure")},
        )
    if not node.get("closed_loop"):
        raise ArwError("ARW_GATE_BLOCKED", "请先勾选闭环叶并保存")
    if not (node.get("verb") or "").strip():
        raise ArwError("ARW_VALIDATION_ERROR", "待命须填写单一动词")
    form_id = ""
    if isinstance(node.get("inputs"), dict):
        form_id = str(node["inputs"].get("form_id") or "")

    # I1：仅 verified+full 快照进待命包；默认不因缺流拦截升待命
    from copy import deepcopy

    from adapters.function_profile.business_flow import is_injectable

    structure = node.get("structure") if isinstance(node.get("structure"), dict) else {}
    profile = structure.get("profile") if isinstance(structure.get("profile"), dict) else {}
    flow = profile.get("business_flow")
    require_flow = (os.environ.get("ARW_STANDBY_REQUIRE_FLOW") or "").strip() == "1"
    if require_flow and not is_injectable(flow):
        raise ArwError(
            "ARW_GATE_BLOCKED",
            "已开启 ARW_STANDBY_REQUIRE_FLOW：须业务流核查 verified 后方可升待命",
            data={"flow_status": (flow or {}).get("status") if isinstance(flow, dict) else None},
        )

    pkg: dict[str, Any] = {
        "project_id": project_id,
        "node_id": node_id,
        "name": node.get("name"),
        "path": node.get("path"),
        "verb": node.get("verb"),
        "form_id": form_id,
        "confuse_with": node.get("confuse_with"),
        "provenance": node.get("provenance"),
        "probe": node.get("probe"),
        "reconcile": node.get("reconcile"),
        "lifecycle": "standby",
        "promoted_by": actor_id,
    }
    if is_injectable(flow):
        pkg["business_flow"] = deepcopy(flow)
    path = standby_dir(project_id) / f"{node_id}.json"
    path.write_text(json.dumps(pkg, ensure_ascii=False, indent=2), encoding="utf-8")

    conn = connect()
    try:
        conn.execute(
            """
            UPDATE map_nodes
            SET lifecycle='standby', status='confirmed', updated_at=datetime('now')
            WHERE id=? AND project_id=?
            """,
            (node_id, project_id),
        )
        conn.commit()
    finally:
        conn.close()
    append_event(
        "project.node.standby",
        {"project_id": project_id, "node_id": node_id, "package": str(path)},
        actor_id=actor_id,
    )
    return {**get_node(project_id, node_id), "standby_package": str(path)}


def run_reconcile(project_id: str, actor_id: str) -> dict[str, Any]:
    get_project(project_id)
    _require_probe_ok(get_project(project_id))
    return catalog_jobs.run_catalog_reconcile(project_id, actor_id)


def _project_sql_cfg(project_id: str) -> db_readonly.MssqlConfig:
    conn = connect()
    try:
        raw = conn.execute(
            "SELECT sql_secret_ref FROM projects WHERE id=?", (project_id,)
        ).fetchone()
    finally:
        conn.close()
    if not raw or not raw["sql_secret_ref"]:
        raise ArwError("ARW_VALIDATION_ERROR", "项目缺少 sql_secret_ref")
    sec = get_secret(raw["sql_secret_ref"])
    return db_readonly.config_from_fields(
        host=str(sec.get("host") or ""),
        port=int(sec.get("port") or 1433),
        user=str(sec.get("user") or ""),
        password=str(sec.get("password") or ""),
        database=str(sec.get("database") or "master"),
    )


def run_probes(project_id: str, actor_id: str, limit: int = 200) -> dict[str, Any]:
    project = get_project(project_id)
    _require_probe_ok(project)
    return catalog_jobs.run_leaf_probes(
        project_id, actor_id, sql_cfg=_project_sql_cfg(project_id), limit=limit
    )


def run_structure_precheck(
    project_id: str,
    actor_id: str,
    *,
    module_id: str | None = None,
    function_id: str | None = None,
) -> dict[str, Any]:
    """L1 结构预核；可缩小到模块/单功能叶（同 SQL 判定，不降精准）。"""
    project = get_project(project_id)
    _require_probe_ok(project)
    offline = False
    # fixture 目录或显式 offline → 离线结构预核（禁止冒充 live）
    if (os.environ.get("ARW_DISCOVER_MODE") or "").strip().lower() == "fixture":
        offline = True
    if (os.environ.get("ARW_STRUCTURE_MODE") or "").strip().lower() == "offline":
        offline = True
    cfg = None if offline else _project_sql_cfg(project_id)
    return catalog_jobs.run_structure_precheck(
        project_id,
        actor_id,
        sql_cfg=cfg,
        offline=offline,
        module_id=module_id,
        function_id=function_id,
    )


def get_structure_precheck_progress(project_id: str) -> dict[str, Any]:
    """只读 L1 预核真实进度（供蒙层展示）。"""
    get_project(project_id)
    return catalog_jobs.read_structure_precheck_progress(project_id)


def run_rea_reach(project_id: str, actor_id: str) -> dict[str, Any]:
    """L3 REA 有界可达（主粮/HAR FormId）。"""
    project = get_project(project_id)
    _require_probe_ok(project)
    return catalog_jobs.run_rea_reachability(project_id, actor_id)


def start_leaf_reverse(
    project_id: str,
    node_id: str,
    actor_id: str,
    *,
    include_edited_flow: bool = False,
    async_mode: bool = False,
    capture_mode: str = "read_only",
) -> dict[str, Any]:
    """
    对 standby 闭环叶启动真逆向 Job（R0–R1）。

    门禁不变：standby + 闭环 + 动词 + 双验通。
    禁假绿：无 R3 黄金对照时 Job 最高为 needs_human，不得 succeeded。
    async_mode：前端实时进度用；单测保持同步。
    capture_mode：full_capture|read_only（缺省 read_only）。
    """
    from app.features.projects import reverse_jobs

    project = get_project(project_id)
    _require_probe_ok(project)

    node = get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可逆向")
    if node.get("lifecycle") != "standby":
        raise ArwError("ARW_GATE_BLOCKED", "仅 standby（待命）叶可开拆；请先升待命")
    if not node.get("closed_loop"):
        raise ArwError("ARW_GATE_BLOCKED", "非闭环叶禁止逆向")
    if not (node.get("verb") or "").strip():
        raise ArwError("ARW_VALIDATION_ERROR", "闭环叶须填写单一动词")
    if not catalog_jobs.is_sop_openable(node.get("sop_grade")):
        raise ArwError(
            "ARW_GATE_BLOCKED",
            "须为 sop_ready/rea_reachable 方可逆向",
            data={"sop_grade": node.get("sop_grade")},
        )

    return reverse_jobs.create_and_run_leaf_reverse(
        project_id=project_id,
        node=node,
        actor_id=actor_id,
        include_edited_flow=include_edited_flow,
        async_mode=async_mode,
        capture_mode=capture_mode,
    )


def adjudicate_leaf_reverse(
    job_id: str,
    actor_id: str,
    *,
    form_id: str,
    field_keys: list[str] | None = None,
    banned_sources: list[str] | None = None,
    confirm_authoritative: bool = True,
) -> dict[str, Any]:
    """R2 真源裁决（人确认 FormId）；不升 succeeded。"""
    from app.features.projects import reverse_jobs

    return reverse_jobs.adjudicate_reverse_job(
        job_id=job_id,
        actor_id=actor_id,
        form_id=form_id,
        field_keys=field_keys,
        banned_sources=banned_sources,
        confirm_authoritative=confirm_authoritative,
    )


def advance_leaf_reverse(job_id: str, actor_id: str) -> dict[str, Any]:
    """R3 金样门禁 → R4 能力树草稿（项目/模块/功能）。"""
    from app.features.projects import reverse_jobs

    return reverse_jobs.advance_reverse_job(job_id=job_id, actor_id=actor_id)


def r5_leaf_reverse(
    job_id: str,
    actor_id: str,
    *,
    request_body: dict | None = None,
) -> dict[str, Any]:
    """
    R5：契约桥 + 功能叶代码包骨架 + 叶黄金字段核验。

    功能：承接 R4 awaiting_r5；仍 needs_human。
    上游：advance_leaf_reverse。下游：reverse_jobs.run_r5_code_and_live_verify。
    request_body 可选：closure_mode / slice_unit_ids（默认 slice；显式 full≡现网硬门）。
    """
    from app.features.projects import reverse_jobs

    return reverse_jobs.run_r5_code_and_live_verify(
        job_id=job_id,
        actor_id=actor_id,
        request_body=request_body if isinstance(request_body, dict) else None,
    )


def _now() -> str:
    import datetime as _dt

    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _finish_reverse_job(
    job_id: str, status: str, result: dict[str, Any], error_code: str | None
) -> None:
    conn = connect()
    try:
        conn.execute(
            """
            UPDATE jobs SET status=?, result_ref=?, error_code=?, payload=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (
                status,
                json.dumps(result, ensure_ascii=False)[:500],
                error_code,
                json.dumps(result, ensure_ascii=False),
                job_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_reverse_job(job_id: str) -> dict[str, Any]:
    """
    读逆向 Job。方案 A：若 payload 无 adjudication，尝试从 evidence 文件回填，供前端预填。
    """
    from pathlib import Path

    conn = connect()
    try:
        r = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"job 不存在: {job_id}")
        row = dict(r)
        payload: dict[str, Any] = {}
        if row.get("payload"):
            try:
                loaded = json.loads(row["payload"])
                if isinstance(loaded, dict):
                    payload = loaded
            except json.JSONDecodeError:
                payload = {}
        if not isinstance(payload.get("adjudication"), dict):
            evidence = Path(str(payload.get("evidence_dir") or ""))
            adj_path = evidence / "source_adjudication.json"
            if adj_path.is_file():
                try:
                    adj = json.loads(adj_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    adj = None
                if isinstance(adj, dict):
                    payload["adjudication"] = adj
        return {
            "id": row["id"],
            "type": row["type"],
            "status": row["status"],
            "error_code": row.get("error_code"),
            "created_at": row.get("created_at"),
            "updated_at": row.get("updated_at"),
            "result": payload,
        }
    finally:
        conn.close()
