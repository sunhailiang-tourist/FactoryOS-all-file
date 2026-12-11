"""
资料仓库 · 只读观察服务。

作用：把已落盘材料投影到总仓通道（先验三区 + SQL识库默认两份）。
业务关联：总仓观察面；Agent 后置。
上游：warehouse.controller。
下游：prior_* 只读 · projects Meta/catalog 只读；禁止写盘 Job。
门禁：本模块不得调用 upload、clear、approve、fetch_url、delete、discover。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from app.features.projects import (
    prior_github_adapter,
    prior_library,
    prior_rule_docs,
    prior_supplement_docs,
    service as projects_service,
)
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import catalog_dir

# 抓取全量功能目录常驻两份（总仓 SQL识库默认素材）
_SQL_MENU_TREE_ID = "sql_menu_tree"
_CATALOG_PHASE_ID = "catalog_phase"

# SOP功能预核只读两份（不触发 L1 Job）
_SOP_PRECHECK_REPORT_ID = "structure_precheck_report"
_SOP_PRECHECK_PROGRESS_ID = "structure_precheck_progress"


def prior_library_catalog(project_id: str) -> dict[str, Any]:
    """总仓：网络材料（library 已入库）目录。"""
    raw = prior_library.list_library(project_id)
    return {
        "channel": "warehouse.prior_library",
        "kind": "network_materials",
        "mode": "read_only",
        "enabled": bool(raw.get("enabled")),
        "reason": raw.get("reason"),
        "folders": raw.get("folders") if isinstance(raw.get("folders"), list) else [],
        "docs": raw.get("docs") if isinstance(raw.get("docs"), list) else [],
        "schema": raw.get("schema"),
        "doc_count": len(raw.get("docs") or []) if isinstance(raw.get("docs"), list) else 0,
    }


def prior_library_doc(project_id: str, doc_id: str) -> dict[str, Any]:
    """总仓：网络材料单文档正文。"""
    raw = prior_library.get_doc(project_id, doc_id)
    return {
        "channel": "warehouse.prior_library",
        "kind": "network_materials",
        "mode": "read_only",
        "enabled": bool(raw.get("enabled")),
        "reason": raw.get("reason"),
        "doc": raw.get("doc"),
        "body": raw.get("body") or "",
    }


def rule_docs_catalog(project_id: str, *, rel: str | None = None) -> dict[str, Any]:
    """总仓：规则文档目录（只读；含文件夹，rel 可下钻）。"""
    raw = prior_rule_docs.list_rule_docs(project_id, rel=rel)
    items = raw.get("items") if isinstance(raw.get("items"), list) else []
    return {
        "channel": "warehouse.rule_docs",
        "kind": "rule_docs",
        "mode": "read_only",
        "enabled": bool(raw.get("enabled", True)),
        "dir": raw.get("dir") or "系统规则文档",
        "rel": raw.get("rel") or "",
        "items": items,
        "item_count": len(items),
    }


def rule_doc_content(project_id: str, name: str) -> dict[str, Any]:
    """总仓：规则文档正文（只读）。"""
    safe = unquote(str(name or "")).strip()
    raw = prior_rule_docs.get_rule_doc_content(project_id, name=safe)
    return {
        "channel": "warehouse.rule_docs",
        "kind": "rule_docs",
        "mode": "read_only",
        **raw,
    }


def supplement_docs_catalog(project_id: str, *, rel: str | None = None) -> dict[str, Any]:
    """总仓：补充资料目录（只读；含文件夹，rel 可下钻）。"""
    raw = prior_supplement_docs.list_supplement_docs(project_id, rel=rel)
    items = raw.get("items") if isinstance(raw.get("items"), list) else []
    return {
        "channel": "warehouse.supplement_docs",
        "kind": "supplement_docs",
        "mode": "read_only",
        "enabled": bool(raw.get("enabled", True)),
        "dir": raw.get("dir") or "补充资料",
        "rel": raw.get("rel") or "",
        "items": items,
        "item_count": len(items),
    }


def supplement_doc_content(project_id: str, name: str) -> dict[str, Any]:
    """总仓：补充资料正文（只读）。"""
    safe = unquote(str(name or "")).strip()
    raw = prior_supplement_docs.get_supplement_doc_content(project_id, name=safe)
    return {
        "channel": "warehouse.supplement_docs",
        "kind": "supplement_docs",
        "mode": "read_only",
        **raw,
    }


def github_repo_file(
    project_id: str,
    *,
    owner: str,
    repo: str,
    path: str,
    ref: str | None = None,
) -> dict[str, Any]:
    """
    总仓：GitHub 树点文件 → 读 library/.cache 仓内真实内容（只读）。
    业务含义：同资料台树预览；不写盘、不触发爬取。
    """
    raw = prior_github_adapter.read_repo_file(
        project_id,
        owner=owner,
        repo=repo,
        path=path,
        ref=ref,
    )
    return {
        "channel": "warehouse.github_file",
        "mode": "read_only",
        **(raw if isinstance(raw, dict) else {"ok": False, "detail": "empty"}),
    }


def _sql_menu_stats(project_id: str) -> dict[str, int]:
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT kind, COUNT(*) AS c
            FROM map_nodes
            WHERE project_id=?
            GROUP BY kind
            """,
            (project_id,),
        ).fetchall()
    finally:
        conn.close()
    out = {"system": 0, "subsystem": 0, "module": 0, "function": 0, "total": 0}
    for r in rows:
        kind = str(r["kind"] or "")
        n = int(r["c"] or 0)
        if kind in out:
            out[kind] = n
        out["total"] += n
    return out


def _slim_menu_nodes(project_id: str) -> list[dict[str, Any]]:
    """菜单识别预览：不含 structure/probe 等重字段（那是 L1 产物）。"""
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT id, parent_id, kind, name, path, status, lifecycle,
                   closed_loop, candidate_closed_loop, verb, inputs_json,
                   confuse_with, source_hint, sop_grade, provenance_json
            FROM map_nodes
            WHERE project_id=?
            ORDER BY kind, name
            """,
            (project_id,),
        ).fetchall()
    finally:
        conn.close()
    nodes: list[dict[str, Any]] = []
    for r in rows:
        inputs: dict[str, Any] = {}
        try:
            inputs = json.loads(r["inputs_json"] or "{}")
        except json.JSONDecodeError:
            inputs = {}
        if not isinstance(inputs, dict):
            inputs = {}
        prov: dict[str, Any] = {}
        try:
            prov = json.loads(r["provenance_json"] or "{}")
        except json.JSONDecodeError:
            prov = {}
        nodes.append(
            {
                "id": r["id"],
                "parent_id": r["parent_id"],
                "kind": r["kind"],
                "name": r["name"],
                "path": r["path"],
                "status": r["status"],
                "lifecycle": r["lifecycle"] or "draft",
                "closed_loop": bool(r["closed_loop"]),
                "candidate_closed_loop": bool(r["candidate_closed_loop"]),
                "verb": r["verb"] or "",
                "form_id": str(inputs.get("form_id") or "").strip(),
                "confuse_with": r["confuse_with"] or "",
                "source_hint": r["source_hint"] or "",
                "sop_grade": r["sop_grade"] or "catalog_only",
                "provenance": prov if isinstance(prov, dict) else {},
            }
        )
    return nodes


def sql_recognition_materials(project_id: str) -> dict[str, Any]:
    """
    总仓 SQL识库：抓取步已有的默认两份素材清单（只读）。

    1) SQL菜单识别目录树（Meta map_nodes）
    2) 目录阶段标记（catalog_phase.json）
    """
    projects_service.get_project(project_id)
    stats = _sql_menu_stats(project_id)
    phase_path = catalog_dir(project_id) / "catalog_phase.json"
    phase_present = phase_path.is_file()
    phase_bytes = phase_path.stat().st_size if phase_present else 0
    return {
        "channel": "warehouse.sql_recognition",
        "mode": "read_only",
        "ceiling": "仅 SQL 菜单识别常驻素材 · 非独立SOP · 非整库表结构",
        "materials": [
            {
                "id": _SQL_MENU_TREE_ID,
                "name": "SQL菜单识别目录树",
                "kind": "sql_menu_tree",
                "summary": "目标库菜单元数据全量抓取后的系统/子系统/模块/功能叶底图（含 FormId 锚点）。",
                "ceiling": "仅菜单树识别 · 非功能定稿 · 非独立SOP",
                "present": stats["function"] > 0 or stats["total"] > 0,
                "stats": stats,
                "source": "meta:map_nodes",
            },
            {
                "id": _CATALOG_PHASE_ID,
                "name": "目录阶段标记",
                "kind": "catalog_phase",
                "summary": "抓取/预核后的阶段快照（phase、模块功能数、是否已预核等）。",
                "ceiling": "阶段元数据 · 不是菜单正文 · 不是表结构",
                "present": phase_present,
                "bytes": phase_bytes,
                "source": f"catalog/{project_id}/catalog_phase.json",
            },
        ],
        "material_count": 2,
    }


def sql_recognition_material(project_id: str, material_id: str) -> dict[str, Any]:
    """总仓：读取 SQL识库单份默认素材正文（只读）。"""
    projects_service.get_project(project_id)
    mid = (material_id or "").strip()
    if mid == _SQL_MENU_TREE_ID:
        nodes = _slim_menu_nodes(project_id)
        stats = _sql_menu_stats(project_id)
        body_obj = {
            "schema": "arw.warehouse.sql_menu_tree.v1",
            "project_id": project_id,
            "stats": stats,
            "nodes": nodes,
            "note": "瘦身投影：不含 structure_json（L1 档案另槽）；能力上限=SQL菜单识别。",
        }
        body = json.dumps(body_obj, ensure_ascii=False, indent=2)
        return {
            "channel": "warehouse.sql_recognition",
            "mode": "read_only",
            "material_id": mid,
            "name": "SQL菜单识别目录树",
            "kind": "sql_menu_tree",
            "previewable": True,
            "present": stats["total"] > 0,
            "stats": stats,
            "body": body,
        }
    if mid == _CATALOG_PHASE_ID:
        path: Path = catalog_dir(project_id) / "catalog_phase.json"
        if not path.is_file():
            return {
                "channel": "warehouse.sql_recognition",
                "mode": "read_only",
                "material_id": mid,
                "name": "目录阶段标记",
                "kind": "catalog_phase",
                "previewable": True,
                "present": False,
                "body": "",
                "detail": "尚无 catalog_phase.json（请先在功能地图抓取全量功能目录）",
            }
        text = path.read_text(encoding="utf-8")
        return {
            "channel": "warehouse.sql_recognition",
            "mode": "read_only",
            "material_id": mid,
            "name": "目录阶段标记",
            "kind": "catalog_phase",
            "previewable": True,
            "present": True,
            "bytes": path.stat().st_size,
            "body": text,
        }
    raise ArwError("ARW_NOT_FOUND", f"未知 SQL识库素材: {mid}")


# 已做过 L1 结构预核的等级（通用；与 catalog_jobs 写入值对齐）
_PRECHECKED_GRADES = frozenset({"sop_ready", "blocked", "rea_reachable"})


def _sop_precheck_mapping(project_id: str) -> dict[str, str]:
    """预核材料映射说明（平台通用 · 按 project_id）。"""
    return {
        "summary_shell": f"catalog/{project_id}/structure_precheck_report.json",
        "progress_shell": f"catalog/{project_id}/structure_precheck_progress.json",
        "leaf_truth": "meta.map_nodes（kind=function · sop_grade + structure_json）",
        "rule": "汇总壳≠逐叶真源；任意项目只换 project_id，路径规则不变",
    }


def _form_id_from_inputs(inputs_json: str | None) -> str:
    try:
        raw = json.loads(inputs_json or "{}")
    except json.JSONDecodeError:
        return ""
    if not isinstance(raw, dict):
        return ""
    return str(raw.get("form_id") or "").strip()


def _live_precheck_grade_counts(project_id: str) -> dict[str, int]:
    """从 Meta 统计本项目预核等级分布（真源计数）。"""
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT COALESCE(sop_grade, 'catalog_only') AS g, COUNT(*) AS c
            FROM map_nodes
            WHERE project_id=? AND kind='function'
            GROUP BY COALESCE(sop_grade, 'catalog_only')
            """,
            (project_id,),
        ).fetchall()
    finally:
        conn.close()
    out: dict[str, int] = {}
    for r in rows:
        out[str(r["g"] or "catalog_only")] = int(r["c"] or 0)
    return out


def _page_limit_offset(limit: int | None, offset: int | None, *, default: int = 50) -> tuple[int, int]:
    try:
        lim = max(1, min(int(limit if limit is not None else default), 200))
    except (TypeError, ValueError):
        lim = default
    try:
        off = max(0, int(offset or 0))
    except (TypeError, ValueError):
        off = 0
    return lim, off


def _normalize_precheck_grade(grade: str | None) -> str:
    g = (grade or "").strip().lower()
    if g in {"", "all", "*", "prechecked"}:
        return ""
    if g not in _PRECHECKED_GRADES and g != "catalog_only":
        raise ArwError("ARW_VALIDATION_ERROR", f"非法 grade: {grade}")
    return g


def list_sop_precheck_modules(
    project_id: str,
    *,
    grade: str | None = None,
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """
    总仓：含已预核功能叶的模块列表（二级导航第 1 级 · 分页）。

    业务含义：模块 => 功能；parent_id 指向 kind=module；平台通用。
    """
    projects_service.get_project(project_id)
    g = _normalize_precheck_grade(grade)
    needle = (q or "").strip()
    lim, off = _page_limit_offset(limit, offset, default=50)

    grade_clause = ""
    grade_params: list[Any] = []
    if g:
        grade_clause = "AND COALESCE(f.sop_grade,'catalog_only')=?"
        grade_params.append(g)
    else:
        placeholders = ",".join("?" for _ in _PRECHECKED_GRADES)
        grade_clause = f"AND COALESCE(f.sop_grade,'catalog_only') IN ({placeholders})"
        grade_params.extend(sorted(_PRECHECKED_GRADES))

    leaf_q = ""
    leaf_q_params: list[Any] = []
    if needle:
        leaf_q = "AND (f.name LIKE ? OR f.path LIKE ? OR COALESCE(f.inputs_json,'') LIKE ? OR m.name LIKE ? OR COALESCE(m.path,'') LIKE ?)"
        like = f"%{needle}%"
        leaf_q_params.extend([like, like, like, like, like])

    base_from = """
        FROM map_nodes f
        JOIN map_nodes m ON m.id = f.parent_id AND m.project_id = f.project_id AND m.kind = 'module'
        WHERE f.project_id = ? AND f.kind = 'function'
    """
    params: list[Any] = [project_id, *grade_params, *leaf_q_params]

    conn = connect()
    try:
        total = conn.execute(
            f"""
            SELECT COUNT(DISTINCT m.id) AS c
            {base_from}
            {grade_clause}
            {leaf_q}
            """,
            tuple(params),
        ).fetchone()["c"]
        rows = conn.execute(
            f"""
            SELECT m.id AS module_id, m.name AS module_name, m.path AS module_path,
                   COUNT(*) AS leaf_total,
                   SUM(CASE WHEN f.sop_grade='sop_ready' THEN 1 ELSE 0 END) AS sop_ready,
                   SUM(CASE WHEN f.sop_grade='blocked' THEN 1 ELSE 0 END) AS blocked,
                   SUM(CASE WHEN f.sop_grade='rea_reachable' THEN 1 ELSE 0 END) AS rea_reachable
            {base_from}
            {grade_clause}
            {leaf_q}
            GROUP BY m.id
            ORDER BY leaf_total DESC, m.name
            LIMIT ? OFFSET ?
            """,
            tuple(params + [lim, off]),
        ).fetchall()
    finally:
        conn.close()

    modules = [
        {
            "id": r["module_id"],
            "name": r["module_name"],
            "path": r["module_path"] or "",
            "leaf_total": int(r["leaf_total"] or 0),
            "sop_ready": int(r["sop_ready"] or 0),
            "blocked": int(r["blocked"] or 0),
            "rea_reachable": int(r["rea_reachable"] or 0),
            "source": "meta.map_nodes",
            "level": "module",
        }
        for r in rows
    ]
    return {
        "channel": "warehouse.sop_precheck",
        "mode": "read_only",
        "level": "module",
        "mapping": _sop_precheck_mapping(project_id),
        "filter": {"grade": g or "prechecked", "q": needle, "limit": lim, "offset": off},
        "module_total": int(total or 0),
        "module_count": len(modules),
        "modules": modules,
        "page_size": lim,
        "offset": off,
        "has_more": off + len(modules) < int(total or 0),
        "empty": int(total or 0) == 0,
    }


def list_sop_precheck_leaves(
    project_id: str,
    *,
    grade: str | None = None,
    q: str | None = None,
    module_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """
    总仓：本项目预核功能叶列表（二级导航第 2 级 · 分页）。

    业务含义：建议带 module_id；grade/q 过滤；不含 structure 正文。
    """
    projects_service.get_project(project_id)
    g = _normalize_precheck_grade(grade)
    needle = (q or "").strip()
    mid = (module_id or "").strip() or None
    lim, off = _page_limit_offset(limit, offset, default=50)

    where = ["f.project_id=?", "f.kind='function'"]
    params: list[Any] = [project_id]
    if mid:
        where.append("f.parent_id=?")
        params.append(mid)
    if g:
        where.append("COALESCE(f.sop_grade,'catalog_only')=?")
        params.append(g)
    else:
        placeholders = ",".join("?" for _ in _PRECHECKED_GRADES)
        where.append(f"COALESCE(f.sop_grade,'catalog_only') IN ({placeholders})")
        params.extend(sorted(_PRECHECKED_GRADES))
    if needle:
        where.append(
            "(f.name LIKE ? OR f.path LIKE ? OR COALESCE(f.inputs_json,'') LIKE ?)"
        )
        like = f"%{needle}%"
        params.extend([like, like, like])

    sql_where = " AND ".join(where)
    conn = connect()
    try:
        total = conn.execute(
            f"SELECT COUNT(*) AS c FROM map_nodes f WHERE {sql_where}",
            tuple(params),
        ).fetchone()["c"]
        rows = conn.execute(
            f"""
            SELECT f.id, f.parent_id, f.name, f.path, f.status, f.lifecycle, f.sop_grade,
                   f.inputs_json, f.structure_json, f.updated_at,
                   m.name AS module_name, m.path AS module_path
            FROM map_nodes f
            LEFT JOIN map_nodes m
              ON m.id = f.parent_id AND m.project_id = f.project_id AND m.kind = 'module'
            WHERE {sql_where}
            ORDER BY
              CASE COALESCE(f.sop_grade,'catalog_only')
                WHEN 'sop_ready' THEN 0
                WHEN 'rea_reachable' THEN 1
                WHEN 'blocked' THEN 2
                ELSE 9
              END,
              f.name
            LIMIT ? OFFSET ?
            """,
            tuple(params + [lim, off]),
        ).fetchall()
    finally:
        conn.close()

    leaves: list[dict[str, Any]] = []
    for r in rows:
        sj = r["structure_json"] or ""
        leaves.append(
            {
                "id": r["id"],
                "parent_id": r["parent_id"],
                "module_id": r["parent_id"],
                "module_name": r["module_name"] or "",
                "module_path": r["module_path"] or "",
                "name": r["name"],
                "path": r["path"] or "",
                "status": r["status"] or "",
                "lifecycle": r["lifecycle"] or "draft",
                "sop_grade": r["sop_grade"] or "catalog_only",
                "form_id": _form_id_from_inputs(r["inputs_json"]),
                "has_structure": bool(sj) and sj not in ("{}", "null"),
                "structure_bytes": len(sj.encode("utf-8")) if sj else 0,
                "updated_at": r["updated_at"],
                "source": "meta.map_nodes",
                "level": "function",
            }
        )
    return {
        "channel": "warehouse.sop_precheck",
        "mode": "read_only",
        "level": "function",
        "mapping": _sop_precheck_mapping(project_id),
        "filter": {
            "grade": g or "prechecked",
            "q": needle,
            "module_id": mid,
            "limit": lim,
            "offset": off,
        },
        "leaf_total": int(total or 0),
        "leaf_count": len(leaves),
        "leaves": leaves,
        "page_size": lim,
        "offset": off,
        "has_more": off + len(leaves) < int(total or 0),
        "empty": int(total or 0) == 0,
    }


def get_sop_precheck_leaf(project_id: str, leaf_id: str) -> dict[str, Any]:
    """
    总仓：读取单叶预核真源（structure_json 正文）。

    上游：SopPrecheckPanel 点击叶。下游：仅 SELECT map_nodes。
    """
    projects_service.get_project(project_id)
    nid = (leaf_id or "").strip()
    if not nid:
        raise ArwError("ARW_VALIDATION_ERROR", "缺少 leaf_id")
    conn = connect()
    try:
        row = conn.execute(
            """
            SELECT id, parent_id, name, path, status, lifecycle, sop_grade,
                   inputs_json, structure_json, updated_at
            FROM map_nodes
            WHERE project_id=? AND id=? AND kind='function'
            """,
            (project_id, nid),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        raise ArwError("ARW_NOT_FOUND", f"预核功能叶不存在: {nid}")
    sj_raw = row["structure_json"] or ""
    present = bool(sj_raw) and sj_raw not in ("{}", "null")
    if present:
        try:
            body_obj = json.loads(sj_raw)
            body = json.dumps(body_obj, ensure_ascii=False, indent=2)
        except json.JSONDecodeError:
            body = sj_raw
    else:
        body = ""
    return {
        "channel": "warehouse.sop_precheck",
        "mode": "read_only",
        "kind": "precheck_leaf",
        "leaf_id": row["id"],
        "name": row["name"],
        "path": row["path"] or "",
        "sop_grade": row["sop_grade"] or "catalog_only",
        "form_id": _form_id_from_inputs(row["inputs_json"]),
        "status": row["status"] or "",
        "lifecycle": row["lifecycle"] or "draft",
        "updated_at": row["updated_at"],
        "source": "meta.map_nodes.structure_json",
        "mapping": _sop_precheck_mapping(project_id),
        "previewable": True,
        "present": present,
        "body": body,
        "detail": None if present else "该叶尚无 structure_json（未跑预核或未写入）",
        "bytes": len(sj_raw.encode("utf-8")) if sj_raw else 0,
    }


def sop_precheck_materials(project_id: str) -> dict[str, Any]:
    """
    总仓 · SOP功能预核总览：映射 + 汇总壳 + 本项目已预核叶列表。

    不触发 structure_precheck Job；叶真源来自 Meta（通用 project_id）。
    """
    projects_service.get_project(project_id)
    cdir = catalog_dir(project_id)
    report = cdir / "structure_precheck_report.json"
    progress = cdir / "structure_precheck_progress.json"
    grade_counts = _live_precheck_grade_counts(project_id)
    prechecked_n = sum(grade_counts.get(g, 0) for g in _PRECHECKED_GRADES)

    summary: dict[str, Any] = {
        "functions": sum(grade_counts.values()),
        "sop_ready_leaves": grade_counts.get("sop_ready", 0),
        "blocked_leaves": grade_counts.get("blocked", 0),
        "rea_reachable_leaves": grade_counts.get("rea_reachable", 0),
        "prechecked_leaves": prechecked_n,
        "grade_counts": grade_counts,
        "source": "meta.map_nodes",
    }
    if report.is_file():
        try:
            raw = json.loads(report.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                summary["report_shell"] = {
                    "sop_ready_leaves": raw.get("sop_ready_leaves"),
                    "blocked_leaves": raw.get("blocked_leaves"),
                    "functions": raw.get("functions") or raw.get("scope_functions"),
                    "catalog_phase": raw.get("catalog_phase"),
                    "mode": raw.get("mode"),
                    "unique_form_ids_checked": raw.get("unique_form_ids_checked"),
                }
                summary["catalog_phase"] = raw.get("catalog_phase")
                summary["mode"] = raw.get("mode")
        except (json.JSONDecodeError, OSError):
            pass

    module_page = list_sop_precheck_modules(project_id, limit=50, offset=0)
    return {
        "channel": "warehouse.sop_precheck",
        "mode": "read_only",
        "ceiling": "证到结构可开拆（sop_ready/blocked）· 不自动等于业务闭环 · 非待命 · 本仓不跑预核",
        "mapping": {
            **_sop_precheck_mapping(project_id),
            "nav": "二级：模块(/sop-precheck/modules) => 功能(/sop-precheck/leaves?module_id=)",
        },
        "summary": summary,
        "shells": [
            {
                "id": _SOP_PRECHECK_REPORT_ID,
                "name": "结构预核报告（汇总壳）",
                "kind": "structure_precheck_report",
                "summary": "计数快照；不是逐叶档案。",
                "present": report.is_file(),
                "bytes": report.stat().st_size if report.is_file() else 0,
                "source": f"catalog/{project_id}/structure_precheck_report.json",
            },
            {
                "id": _SOP_PRECHECK_PROGRESS_ID,
                "name": "结构预核进度（汇总壳）",
                "kind": "structure_precheck_progress",
                "summary": "Job 进度/锁态；不是逐叶档案。",
                "present": progress.is_file(),
                "bytes": progress.stat().st_size if progress.is_file() else 0,
                "source": f"catalog/{project_id}/structure_precheck_progress.json",
            },
        ],
        # 兼容旧前端字段名 materials → 指向汇总壳
        "materials": [
            {
                "id": _SOP_PRECHECK_REPORT_ID,
                "name": "结构预核报告（汇总壳）",
                "kind": "structure_precheck_report",
                "summary": "计数快照；不是逐叶档案。",
                "ceiling": "汇总壳",
                "present": report.is_file(),
                "bytes": report.stat().st_size if report.is_file() else 0,
                "source": f"catalog/{project_id}/structure_precheck_report.json",
            },
            {
                "id": _SOP_PRECHECK_PROGRESS_ID,
                "name": "结构预核进度（汇总壳）",
                "kind": "structure_precheck_progress",
                "summary": "Job 进度/锁态；不是逐叶档案。",
                "ceiling": "汇总壳",
                "present": progress.is_file(),
                "bytes": progress.stat().st_size if progress.is_file() else 0,
                "source": f"catalog/{project_id}/structure_precheck_progress.json",
            },
        ],
        "material_count": 2,
        "modules": module_page["modules"],
        "module_count": module_page["module_count"],
        "module_total": module_page["module_total"],
        "module_filter": module_page["filter"],
        "leaves": [],
        "leaf_count": 0,
        "leaf_total": prechecked_n,
        "empty": prechecked_n == 0,
    }


def sop_precheck_material(project_id: str, material_id: str) -> dict[str, Any]:
    """总仓：读取汇总壳正文；若 id 为功能叶则转读 leaf 真源。"""
    projects_service.get_project(project_id)
    mid = (material_id or "").strip()
    mapping = {
        _SOP_PRECHECK_REPORT_ID: (
            "结构预核报告（汇总壳）",
            "structure_precheck_report",
            "structure_precheck_report.json",
            "尚无 structure_precheck_report.json（请先在功能地图跑 L1 结构预核）",
        ),
        _SOP_PRECHECK_PROGRESS_ID: (
            "结构预核进度（汇总壳）",
            "structure_precheck_progress",
            "structure_precheck_progress.json",
            "尚无 structure_precheck_progress.json（预核未跑或进度已清理）",
        ),
    }
    if mid in mapping:
        name, kind, filename, empty_detail = mapping[mid]
        path = catalog_dir(project_id) / filename
        if not path.is_file():
            return {
                "channel": "warehouse.sop_precheck",
                "mode": "read_only",
                "material_id": mid,
                "name": name,
                "kind": kind,
                "previewable": True,
                "present": False,
                "body": "",
                "detail": empty_detail,
                "mapping": _sop_precheck_mapping(project_id),
            }
        text = path.read_text(encoding="utf-8")
        return {
            "channel": "warehouse.sop_precheck",
            "mode": "read_only",
            "material_id": mid,
            "name": name,
            "kind": kind,
            "previewable": True,
            "present": True,
            "bytes": path.stat().st_size,
            "body": text,
            "mapping": _sop_precheck_mapping(project_id),
        }
    # 未知壳 id → 尝试按功能叶 id 读真源（便于统一入口）
    return get_sop_precheck_leaf(project_id, mid)
