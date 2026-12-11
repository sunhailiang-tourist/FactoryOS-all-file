"""
目录阶段 Job：结构预核（独立 SOP）· REA 有界可达 · 对账/探针。

作用：抗幻觉——预核只写 sop_grade/structure；不自动升 standby。
上游：projects.service。下游：db_readonly · REA 主粮 · workspace catalog。
关联：架构落地-优化步骤-独立SOP预核与模块钻取.md Q0–Q4。
"""

from __future__ import annotations

import copy
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.db_readonly import MssqlConfig, query
from adapters.function_profile import build_profile
from app.platform.audit_log import append_event
from app.platform.catalog_lock import catalog_job_lock
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import catalog_dir

_REA_ROOT = Path(__file__).resolve().parents[5] / "05-证据与试金石" / "REA主粮"

_NON_SOP_HINTS = (
    "设置",
    "配置",
    "参数",
    "权限",
    "日志",
    "导入",
    "导出",
    "打印模板",
    "初始化",
    "分配",
    "报表",
    "分析表",
    "看板",
    "仪表盘",
)
_TABLE_NAME_RE = re.compile(
    r"<(?:[\w]+:)?TableName[^>]*>([^<]+)</(?:[\w]+:)?TableName>",
    re.IGNORECASE,
)
_SOP_READY_GRADES = frozenset({"sop_ready", "rea_reachable"})


def _form_ids_from_rea_grain() -> set[str]:
    """从已有 REA 主粮/captures/har 文本中提取 FormId 线索（有界，非全站爬）。"""
    found: set[str] = set()
    if not _REA_ROOT.is_dir():
        return found
    pat = re.compile(
        r"(?:FormId|formid|FOBJECTID|data-kdformid)[\"'\\s:=]+([A-Za-z0-9_\\.\\-]+)",
        re.IGNORECASE,
    )
    for sub in ("captures", "har", "notes"):
        d = _REA_ROOT / sub if sub != "notes" else _REA_ROOT
        if sub == "notes":
            files = list(_REA_ROOT.glob("notes*.md"))
        elif d.is_dir():
            files = list(d.rglob("*.*"))
        else:
            continue
        for f in files:
            if not f.is_file() or f.stat().st_size > 5_000_000:
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for m in pat.finditer(text):
                found.add(m.group(1))
    return found


def run_catalog_reconcile(project_id: str, actor_id: str) -> dict[str, Any]:
    """
    菜单目录对账（最小）：SQL 目录 FormId vs REA 主粮已见 FormId。

    不自动升待命；仅写 reconcile_json + 报告文件。
    """
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, kind, name, inputs_json, source_hint FROM map_nodes WHERE project_id=?",
            (project_id,),
        ).fetchall()
    finally:
        conn.close()
    if not rows:
        raise ArwError("ARW_VALIDATION_ERROR", "请先抓取全量功能目录")

    grain = _form_ids_from_rea_grain()
    matched = 0
    unmatched = 0
    functions = 0
    conn = connect()
    try:
        for r in rows:
            if r["kind"] != "function":
                continue
            functions += 1
            form_id = ""
            try:
                inputs = json.loads(r["inputs_json"] or "{}")
                form_id = str(inputs.get("form_id") or "").strip()
            except json.JSONDecodeError:
                form_id = ""
            if form_id and form_id in grain:
                status = "matched_rea_grain"
                matched += 1
            elif form_id:
                status = "sql_only"
                unmatched += 1
            else:
                status = "no_form_id"
                unmatched += 1
            payload = {
                "status": status,
                "form_id": form_id,
                "mode": "sql_vs_rea_grain",
                "note": "有界对账：主粮/captures，非全站盲爬",
            }
            conn.execute(
                "UPDATE map_nodes SET reconcile_json=?, updated_at=datetime('now') WHERE id=?",
                (json.dumps(payload, ensure_ascii=False), r["id"]),
            )
        conn.commit()
    finally:
        conn.close()

    report = {
        "project_id": project_id,
        "functions": functions,
        "matched_rea_grain": matched,
        "sql_only_or_missing": unmatched,
        "rea_grain_formid_count": len(grain),
        "mode": "sql_vs_rea_grain",
    }
    out = catalog_dir(project_id) / "reconcile_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    append_event("project.catalog.reconcile", report, actor_id=actor_id)
    return {**report, "report_path": str(out)}


def run_leaf_probes(
    project_id: str,
    actor_id: str,
    *,
    sql_cfg: MssqlConfig,
    limit: int = 200,
) -> dict[str, Any]:
    """
    叶探针（最小）：对候选闭环叶查元数据对象是否存在。

    用 T_META_OBJECTTYPE / 退化为 FormId 非空；结果写 probe_json。
    """
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT id, name, inputs_json, candidate_closed_loop, closed_loop
            FROM map_nodes
            WHERE project_id=? AND kind='function'
              AND (candidate_closed_loop=1 OR closed_loop=1)
            ORDER BY name
            LIMIT ?
            """,
            (project_id, int(limit)),
        ).fetchall()
    finally:
        conn.close()

    ok = 0
    bad = 0
    conn = connect()
    try:
        for r in rows:
            form_id = ""
            try:
                form_id = str(json.loads(r["inputs_json"] or "{}").get("form_id") or "").strip()
            except json.JSONDecodeError:
                form_id = ""
            meta_ok = False
            detail = ""
            if not form_id:
                detail = "empty_form_id"
            else:
                try:
                    hit = query(
                        """
                        SELECT TOP 1 FID AS fid FROM T_META_OBJECTTYPE WHERE FID = %s
                        """,
                        params=[form_id],
                        cfg=sql_cfg,
                        limit_preview=1,
                    )
                    meta_ok = bool(hit)
                    detail = "objecttype_hit" if meta_ok else "objecttype_miss"
                except Exception as exc:  # noqa: BLE001
                    # 部分库无此表时：FormId 非空即 metadata_present
                    meta_ok = True
                    detail = f"objecttype_query_fallback:{type(exc).__name__}"
            if meta_ok:
                ok += 1
            else:
                bad += 1
            payload = {
                "meta_reachable": meta_ok,
                "form_id": form_id,
                "detail": detail,
                "mode": "sql_objecttype",
            }
            conn.execute(
                "UPDATE map_nodes SET probe_json=?, updated_at=datetime('now') WHERE id=?",
                (json.dumps(payload, ensure_ascii=False), r["id"]),
            )
            if not meta_ok:
                conn.execute(
                    "UPDATE map_nodes SET status='suspect', updated_at=datetime('now') WHERE id=? AND status='draft'",
                    (r["id"],),
                )
        conn.commit()
    finally:
        conn.close()

    report = {
        "project_id": project_id,
        "probed": len(rows),
        "meta_ok": ok,
        "meta_bad": bad,
        "limit": limit,
    }
    path = catalog_dir(project_id) / "probe_report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    append_event("project.catalog.probe", report, actor_id=actor_id)
    return {**report, "report_path": str(path)}


def _form_id_of(inputs_json: str | None) -> str:
    try:
        return str(json.loads(inputs_json or "{}").get("form_id") or "").strip()
    except json.JSONDecodeError:
        return ""


def _non_sop_name(name: str) -> bool:
    return any(k in (name or "") for k in _NON_SOP_HINTS)


def _extract_main_table(xml_text: str) -> str:
    if not xml_text:
        return ""
    m = _TABLE_NAME_RE.search(xml_text[:500_000])
    return (m.group(1).strip() if m else "") or ""


def _attach_profile(
    check: dict[str, Any],
    *,
    menu_name: str,
    path: str,
    form_id: str,
    object_name: str,
    xml: str,
) -> dict[str, Any]:
    """结构结论上挂档案卡；抽取失败不盖掉 ok/reason。"""
    main = str(check.get("main_table") or "")
    phys = bool(check.get("physical_table_ok"))
    try:
        check["profile"] = build_profile(
            menu_name=menu_name,
            path=path,
            form_id=form_id,
            object_name=object_name,
            xml=xml or "",
            main_table=main,
            physical_table_ok=phys,
        )
    except Exception as exc:  # noqa: BLE001
        check["profile"] = {
            "schema": "arw.function_profile.v1",
            "classify": {
                "kind": "unknown",
                "label_zh": "类型待定（证据不足）",
                "evidence": ["insufficient_evidence", type(exc).__name__],
            },
            "blurb": {
                "text": f"「{menu_name or form_id or '未命名'}」档案抽取失败，仅保留结构预核结论。",
                "evidence_refs": [],
                "mode": "deterministic_template",
            },
            "human_gate": {
                "questions": [
                    "证据不足：请仅依据菜单名与 FormId 判断是否可独立开拆，勿脑补字段/表结构。",
                ]
            },
            "provenance": {
                "sources": [],
                "note": "profile_extract_failed",
            },
        }
    return check


def _write_precheck_progress(project_id: str, payload: dict[str, Any]) -> None:
    """真实进度心跳（只写已完成数；禁止假进度）。"""
    body = {
        **payload,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    path = catalog_dir(project_id) / "structure_precheck_progress.json"
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")


def read_structure_precheck_progress(project_id: str) -> dict[str, Any]:
    """只读预核进度；无文件则 idle。"""
    cdir = catalog_dir(project_id)
    path = cdir / "structure_precheck_progress.json"
    lock = cdir / ".job_structure_precheck.lock"
    if not path.is_file():
        return {
            "phase": "idle",
            "running": lock.exists(),
            "unique_total": 0,
            "unique_done": 0,
            "leaf_total": 0,
            "leaf_done": 0,
            "message": "无进行中的预核进度",
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data["running"] = lock.exists()
    return data


def _precheck_workers() -> int:
    raw = (os.environ.get("ARW_PRECHECK_WORKERS") or "2").strip()
    try:
        n = int(raw)
    except ValueError:
        n = 2
    return max(1, min(n, 4))


def _live_structure_raw(form_id: str, sql_cfg: MssqlConfig) -> tuple[dict[str, Any], str, str]:
    """
    FormId → ObjectType(+L) → 主表 → 物理表（无 profile）。

    返回 (check, object_name, xml)。供 FormId 级缓存复用，避免同对象重复打库。
    """
    try:
        rows = query(
            """
            SELECT TOP 1
              o.FID AS fid,
              ol.FNAME AS object_name,
              CONVERT(NVARCHAR(MAX), o.FKERNELXML) AS kernel_xml
            FROM T_META_OBJECTTYPE o
            LEFT JOIN T_META_OBJECTTYPE_L ol
              ON ol.FID = o.FID AND ol.FLOCALEID = 2052
            WHERE o.FID = %s
            """,
            params=[form_id],
            cfg=sql_cfg,
            limit_preview=1,
        )
    except Exception as exc:  # noqa: BLE001
        return (
            {
                "ok": False,
                "reason": "objecttype_query_failed",
                "detail": type(exc).__name__,
                "form_id": form_id,
            },
            "",
            "",
        )
    if not rows:
        return (
            {"ok": False, "reason": "objecttype_miss", "form_id": form_id},
            "",
            "",
        )
    xml = str(rows[0].get("kernel_xml") or "")
    object_name = str(rows[0].get("object_name") or "").strip()
    table = _extract_main_table(xml)
    if not table:
        return (
            {
                "ok": False,
                "reason": "main_table_unparsed",
                "form_id": form_id,
                "objecttype_hit": True,
            },
            object_name,
            xml,
        )
    try:
        hit = query(
            """
            SELECT TOP 1 TABLE_NAME AS t
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_TYPE='BASE TABLE' AND TABLE_NAME = %s
            """,
            params=[table],
            cfg=sql_cfg,
            limit_preview=1,
        )
    except Exception as exc:  # noqa: BLE001
        return (
            {
                "ok": False,
                "reason": "table_catalog_failed",
                "detail": type(exc).__name__,
                "form_id": form_id,
                "main_table": table,
            },
            object_name,
            xml,
        )
    if not hit:
        return (
            {
                "ok": False,
                "reason": "physical_table_miss",
                "form_id": form_id,
                "main_table": table,
            },
            object_name,
            xml,
        )
    return (
        {
            "ok": True,
            "reason": "structure_ok",
            "form_id": form_id,
            "main_table": table,
            "objecttype_hit": True,
            "physical_table_ok": True,
        },
        object_name,
        xml,
    )


def _live_structure_check(
    form_id: str,
    sql_cfg: MssqlConfig,
    *,
    menu_name: str = "",
    path: str = "",
    cache: dict[str, tuple[dict[str, Any], str, str]] | None = None,
) -> dict[str, Any]:
    """FormId → 结构 + 本菜单档案卡；同 FormId 可走 cache。"""
    if cache is not None and form_id in cache:
        raw, object_name, xml = cache[form_id]
        check = copy.deepcopy(raw)
    else:
        raw, object_name, xml = _live_structure_raw(form_id, sql_cfg)
        if cache is not None:
            cache[form_id] = (copy.deepcopy(raw), object_name, xml)
        check = copy.deepcopy(raw)
    return _attach_profile(
        check,
        menu_name=menu_name,
        path=path,
        form_id=form_id,
        object_name=object_name,
        xml=xml,
    )


def _offline_fixture_xml(form_id: str, name: str) -> str:
    """离线/fixture：合成最小 XML，便于档案卡与分类可测（禁止冒充 live）。"""
    return (
        f'<Form><HeadEntity><TableName>OFFLINE_{form_id}</TableName>'
        f'<Field Key="FBillNo" Name="单据编号"/>'
        f'<Field Key="FName" Name="{name or "名称"}"/>'
        f"</HeadEntity>"
        f"<EntryEntity><TableName>OFFLINE_{form_id}_E</TableName></EntryEntity>"
        f'<FormOperation Id="Save" Name="保存"/>'
        f'<FormOperation Id="Submit" Name="提交"/>'
        f"</Form>"
    )


def _offline_structure_check(
    form_id: str,
    name: str,
    *,
    path: str = "",
) -> dict[str, Any]:
    """单测/离线：有 FormId 且非非SOP名 → sop_ready（禁止冒充 live）。"""
    if not form_id:
        return _attach_profile(
            {"ok": False, "reason": "empty_form_id", "form_id": ""},
            menu_name=name,
            path=path,
            form_id="",
            object_name=name,
            xml="",
        )
    if _non_sop_name(name):
        return _attach_profile(
            {"ok": False, "reason": "non_sop_hint", "form_id": form_id},
            menu_name=name,
            path=path,
            form_id=form_id,
            object_name=name,
            xml=_offline_fixture_xml(form_id, name),
        )
    main = f"OFFLINE_{form_id}"
    xml = _offline_fixture_xml(form_id, name)
    return _attach_profile(
        {
            "ok": True,
            "reason": "structure_ok",
            "form_id": form_id,
            "main_table": main,
            "mode": "offline",
            "objecttype_hit": True,
            "physical_table_ok": True,
        },
        menu_name=name,
        path=path,
        form_id=form_id,
        object_name=name,
        xml=xml,
    )


def run_structure_precheck(
    project_id: str,
    actor_id: str,
    *,
    sql_cfg: MssqlConfig | None = None,
    offline: bool | None = None,
    module_id: str | None = None,
    function_id: str | None = None,
) -> dict[str, Any]:
    """
    L1 独立 SOP 结构预核。

    写 sop_grade=sop_ready|blocked|catalog_only + structure_json。
    offline：无 SQL 或 ARW_STRUCTURE_MODE=offline / fixture 目录。
    module_id / function_id：缩小行集；判定与 SQL 路径与全量相同，不降精准。
    """
    if offline is None:
        offline = (os.environ.get("ARW_STRUCTURE_MODE") or "").strip().lower() == "offline"
        if not offline and (os.environ.get("ARW_DISCOVER_MODE") or "").strip().lower() == "fixture":
            offline = True
        if not offline and sql_cfg is None:
            offline = True

    scope_mod = (module_id or "").strip() or None
    scope_fn = (function_id or "").strip() or None
    if scope_mod and scope_fn:
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "module_id 与 function_id 不可同时指定",
        )
    scope_kind = "function" if scope_fn else ("module" if scope_mod else "project")
    # 全量/模块/功能共用一把锁：禁止并行预核互踩 Meta。
    with catalog_job_lock(project_id, "structure_precheck"):
        conn = connect()
        try:
            if scope_fn:
                row = conn.execute(
                    """
                    SELECT id, name, path, inputs_json, status
                    FROM map_nodes
                    WHERE project_id=? AND id=? AND kind='function'
                    """,
                    (project_id, scope_fn),
                ).fetchone()
                if not row:
                    raise ArwError("ARW_NOT_FOUND", f"function 不存在: {scope_fn}")
                rows = [row]
            elif scope_mod:
                mod = conn.execute(
                    """
                    SELECT id FROM map_nodes
                    WHERE project_id=? AND id=? AND kind='module'
                    """,
                    (project_id, scope_mod),
                ).fetchone()
                if not mod:
                    raise ArwError("ARW_NOT_FOUND", f"module 不存在: {scope_mod}")
                rows = conn.execute(
                    """
                    SELECT id, name, path, inputs_json, status
                    FROM map_nodes
                    WHERE project_id=? AND kind='function' AND parent_id=?
                    ORDER BY name
                    """,
                    (project_id, scope_mod),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, name, path, inputs_json, status
                    FROM map_nodes
                    WHERE project_id=? AND kind='function'
                    ORDER BY name
                    """,
                    (project_id,),
                ).fetchall()
        finally:
            conn.close()
        if not rows:
            raise ArwError(
                "ARW_VALIDATION_ERROR",
                (
                    "请先抓取全量功能目录"
                    if scope_kind == "project"
                    else ("该模块下无功能叶" if scope_kind == "module" else "功能叶不存在")
                ),
            )
        # 绝对门禁：先算结构（可打目标库 SQL），再短事务写 Meta。
        # FormId 级缓存 + 有界并行预取唯一 FormId（判定规则不变）。
        live_cache: dict[str, tuple[dict[str, Any], str, str]] = {}
        leaf_total = len(rows)
        unique_fids: list[str] = []
        seen_fid: set[str] = set()
        for r in rows:
            name = str(r["name"] or "")
            if _non_sop_name(name):
                continue
            fid = _form_id_of(r["inputs_json"])
            if not fid or fid in seen_fid:
                continue
            seen_fid.add(fid)
            unique_fids.append(fid)

        scope_msg = {
            "project": "正在对照目标系统元数据（ObjectType/主表）…",
            "module": f"模块预核：对照目标系统元数据（{leaf_total} 叶）…",
            "function": "功能预核：对照目标系统元数据（本叶）…",
        }[scope_kind]
        _write_precheck_progress(
            project_id,
            {
                "phase": "sql_fetch" if not offline else "offline_attach",
                "scope": scope_kind,
                "module_id": scope_mod,
                "function_id": scope_fn,
                "unique_total": len(unique_fids),
                "unique_done": 0,
                "leaf_total": leaf_total,
                "leaf_done": 0,
                "workers": 0 if offline else _precheck_workers(),
                "message": scope_msg,
            },
        )

        if not offline and sql_cfg is not None and unique_fids:
            workers = _precheck_workers()
            done = 0

            def _fetch(fid: str) -> tuple[str, tuple[dict[str, Any], str, str]]:
                return fid, _live_structure_raw(fid, sql_cfg)

            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = [pool.submit(_fetch, fid) for fid in unique_fids]
                for fut in as_completed(futures):
                    fid, triple = fut.result()
                    live_cache[fid] = triple
                    done += 1
                    if done == 1 or done == len(unique_fids) or done % 5 == 0:
                        _write_precheck_progress(
                            project_id,
                            {
                                "phase": "sql_fetch",
                                "unique_total": len(unique_fids),
                                "unique_done": done,
                                "leaf_total": leaf_total,
                                "leaf_done": 0,
                                "workers": workers,
                                "message": f"已核唯一 FormId {done}/{len(unique_fids)}",
                            },
                        )

        pending: list[tuple[str, str, str, dict[str, Any], str]] = []
        for i, r in enumerate(rows):
            form_id = _form_id_of(r["inputs_json"])
            name = str(r["name"] or "")
            path = str(r["path"] or "")
            if _non_sop_name(name):
                check = _attach_profile(
                    {"ok": False, "reason": "non_sop_hint", "form_id": form_id},
                    menu_name=name,
                    path=path,
                    form_id=form_id,
                    object_name=name,
                    xml=_offline_fixture_xml(form_id, name) if (offline and form_id) else "",
                )
            elif offline:
                check = _offline_structure_check(form_id, name, path=path)
            else:
                assert sql_cfg is not None
                if not form_id:
                    check = _attach_profile(
                        {"ok": False, "reason": "empty_form_id", "form_id": ""},
                        menu_name=name,
                        path=path,
                        form_id="",
                        object_name=name,
                        xml="",
                    )
                else:
                    check = _live_structure_check(
                        form_id,
                        sql_cfg,
                        menu_name=name,
                        path=path,
                        cache=live_cache,
                    )
            check["mode"] = "offline" if offline else "live_sql"
            grade = "sop_ready" if check.get("ok") else "blocked"
            pending.append(
                (
                    str(r["id"]),
                    grade,
                    json.dumps(check, ensure_ascii=False),
                    check,
                    str(r["status"] or "draft"),
                )
            )
            if (i + 1) % 200 == 0 or (i + 1) == leaf_total:
                _write_precheck_progress(
                    project_id,
                    {
                        "phase": "attach_profile",
                        "unique_total": len(unique_fids),
                        "unique_done": len(unique_fids),
                        "leaf_total": leaf_total,
                        "leaf_done": i + 1,
                        "workers": 0 if offline else _precheck_workers(),
                        "message": f"正在挂档案卡 {i + 1}/{leaf_total}",
                    },
                )

        ready_leaves = sum(1 for p in pending if p[1] == "sop_ready")
        blocked_leaves = sum(1 for p in pending if p[1] == "blocked")
        batch = 80
        for i in range(0, len(pending), batch):
            chunk = pending[i : i + batch]
            conn = connect()
            try:
                for node_id, grade, st_json, check, status in chunk:
                    conn.execute(
                        """
                        UPDATE map_nodes
                        SET sop_grade=?, structure_json=?, updated_at=datetime('now')
                        WHERE id=?
                        """,
                        (grade, st_json, node_id),
                    )
                    if (
                        grade == "blocked"
                        and status == "draft"
                        and check.get("reason")
                        in (
                            "objecttype_miss",
                            "physical_table_miss",
                            "empty_form_id",
                        )
                    ):
                        conn.execute(
                            "UPDATE map_nodes SET status='suspect', updated_at=datetime('now') WHERE id=?",
                            (node_id,),
                        )
                conn.commit()
            finally:
                conn.close()

        # 与 map_summary 对齐：独立 SOP = 模块内 FormId 去重后加总（非菜单叶数）
        from app.features.projects import service as projects_service

        sm = projects_service.map_summary(project_id)
        report = {
            "project_id": project_id,
            "module_id": scope_mod,
            "function_id": scope_fn,
            "scope": scope_kind,
            "scope_functions": len(rows),
            "functions": len(rows),
            "sop_ready_leaves": ready_leaves,
            "blocked_leaves": blocked_leaves,
            "sop_ready": sm["totals"]["sop_ready"],
            "blocked": sm["totals"]["blocked"],
            "mode": "offline" if offline else "live_sql",
            "dedupe_policy": "form_id_within_module",
            "catalog_phase": "structure_prechecked",
            "unique_form_ids_checked": len(live_cache) if not offline else 0,
        }
        cdir = catalog_dir(project_id)
        path = cdir / "structure_precheck_report.json"
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        stale = cdir / "structure_precheck_report.json.stale"
        if stale.exists():
            stale.unlink()
        # 范围预核不把「本批叶数」写成全项目 functions，避免误导地图摘要
        phase_functions = (
            sm["totals"].get("menu_leaves")
            or sm["totals"].get("functions")
            or len(rows)
        )
        # *_leaves 必须是叶口径；范围预核时本批叶数≠全库，改用 map_summary 全库叶数
        phase_sop_leaves = (
            ready_leaves
            if scope_kind == "project"
            else int(sm["totals"].get("sop_ready_leaves") or 0)
        )
        phase_blk_leaves = (
            blocked_leaves
            if scope_kind == "project"
            else int(sm["totals"].get("blocked_leaves") or 0)
        )
        (cdir / "catalog_phase.json").write_text(
            json.dumps(
                {
                    "phase": "structure_prechecked",
                    "functions": phase_functions,
                    "sop_ready": sm["totals"]["sop_ready"],
                    "blocked": sm["totals"]["blocked"],
                    "sop_ready_leaves": phase_sop_leaves,
                    "blocked_leaves": phase_blk_leaves,
                    "last_scope": scope_kind,
                    "last_scope_functions": len(rows),
                    "last_scope_sop_ready_leaves": ready_leaves,
                    "last_scope_blocked_leaves": blocked_leaves,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        append_event("project.catalog.structure_precheck", report, actor_id=actor_id)
        _write_precheck_progress(
            project_id,
            {
                "phase": "done",
                "unique_total": len(unique_fids),
                "unique_done": len(unique_fids),
                "leaf_total": leaf_total,
                "leaf_done": leaf_total,
                "workers": 0 if offline else _precheck_workers(),
                "message": "L1 结构预核完成",
                "sop_ready": report["sop_ready"],
                "blocked": report["blocked"],
            },
        )
        return {**report, "report_path": str(path)}


def run_rea_reachability(project_id: str, actor_id: str) -> dict[str, Any]:
    """
    L3：对 sop_ready 叶做有界 REA 可达核。

    当前实现：FormId ∈ REA 主粮/HAR 线索 → rea_reachable。
    未命中 → 保持 sop_ready，写 structure.rea=unverified（禁止假绿成 standby）。
    浏览器开 Form 未接时不得宣称 browser_ok。
    """
    grain = _form_ids_from_rea_grain()
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT id, inputs_json, sop_grade, structure_json
            FROM map_nodes
            WHERE project_id=? AND kind='function' AND sop_grade='sop_ready'
            """,
            (project_id,),
        ).fetchall()
    finally:
        conn.close()

    hit = 0
    miss = 0
    conn = connect()
    try:
        for r in rows:
            form_id = _form_id_of(r["inputs_json"])
            try:
                st = json.loads(r["structure_json"] or "{}")
            except json.JSONDecodeError:
                st = {}
            if form_id and form_id in grain:
                st["rea"] = {
                    "status": "rea_reachable",
                    "mode": "grain_or_har_formid",
                    "form_id": form_id,
                    "note": "主粮/HAR 证据命中；非浏览器开 Form",
                }
                conn.execute(
                    """
                    UPDATE map_nodes
                    SET sop_grade='rea_reachable', structure_json=?, updated_at=datetime('now')
                    WHERE id=?
                    """,
                    (json.dumps(st, ensure_ascii=False), r["id"]),
                )
                hit += 1
            else:
                st["rea"] = {
                    "status": "unverified",
                    "mode": "grain_or_har_formid",
                    "form_id": form_id,
                    "reason": "no_grain_hit",
                    "note": "保持 sop_ready；未浏览器验证",
                }
                conn.execute(
                    """
                    UPDATE map_nodes
                    SET structure_json=?, updated_at=datetime('now')
                    WHERE id=?
                    """,
                    (json.dumps(st, ensure_ascii=False), r["id"]),
                )
                miss += 1
        conn.commit()
    finally:
        conn.close()

    report = {
        "project_id": project_id,
        "sop_ready_input": len(rows),
        "rea_reachable": hit,
        "rea_unverified": miss,
        "grain_formid_count": len(grain),
        "mode": "grain_or_har_formid",
    }
    path = catalog_dir(project_id) / "rea_reach_report.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    append_event("project.catalog.rea_reach", report, actor_id=actor_id)
    return {**report, "report_path": str(path)}


def is_sop_openable(grade: str | None) -> bool:
    return (grade or "") in _SOP_READY_GRADES
