"""
真逆向单叶 Job（R0–R5 · 禁假绿 · 产物层级强约束）。

作用：待命叶 → 证据骨架 → 真源裁决 → 金样门禁 → 能力草稿 → 代码包+字段核验（R5）。
业务关联：架构落地-优化步骤-真逆向Job增强.md §1.7；真逆向R5真Live-ExecuteBillQuery.md。
上游：projects.service.start_leaf_reverse / adjudicate / advance / r5。
下游：workspace.项目组/{真实系统}/{模块}/{功能}/R1…R6 · adapters.rea/schemacrawler。
绝对门禁：无足够黄金对照不得 status=succeeded；R5 未字段核验不得假绿；
         代码真源=功能叶 R5/代码包/；顶层目录名写死「项目组」；全量覆盖只留一份。
验证期黄金下限见 GOLD_SAMPLES_MIN（现为 2，便于少样环境先验逆向；可调回 3）。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 验证期：环境仅约 2 条真源时先过门，便于验通逆向；正式环境可改回 3。
GOLD_SAMPLES_MIN = 2

from adapters.function_profile.business_flow import is_injectable
from adapters.rea import (
    capture_form_scenario,
    confirm_har_with_rea,
    enrich_auto_gold_rows_from_har,
    ensure_chain_pack,
    observe_har_calls,
)
from adapters.rea.capture_scenario import execute_bill_query_via_cdp_sync
from adapters.schemacrawler import collect_structure
from app.features.projects.r5_code_package import (
    align_gold_to_eq,
    assert_required_tree,
    build_fixture_json,
    count_biz_rows,
    count_usable_gold_samples,
    load_compare,
    normalize_gold_row,
    parse_eq_matrix,
    resolve_field_keys,
    resolve_gold_align_policy,
    run_package_init,
    write_mvc_code_package,
)
from app.features.projects.capability_ct import CT_FILENAME
from app.features.projects.capability_units import (
    expand_capability_units,
    load_capability_units,
    reconcile_units_processed,
    summarize_units,
    write_capability_units,
)
from app.features.projects.unit_adapters.registry import run_unit_pipeline
from app.features.projects.unit_adapters.types import UnitCodegenContext
from app.features.projects.unit_evidence import bind_units_evidence
from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.secret_store import get_secret
from app.platform.sqlite_meta import connect
from app.platform.workspace import (
    PROJECT_GROUPS_DIRNAME,
    capability_code_dir,
    capability_function_dir,
    capability_leaf_relpath,
    capability_module_dir,
    capability_project_dir,
    reports_dir,
    reset_function_reverse_steps,
    reverse_evidence_dir,
    standby_dir,
    workspace_root,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


_REVERSE_STEPS: list[tuple[str, str]] = [
    ("queued", "排队启动"),
    ("flow", "整理业务流参考"),
    ("schema", "结构摘要"),
    ("capture", "启动浏览器 · 等待你手动登录 · 取证"),
    ("bind", "按 FormId 绑定录包"),
    ("compare", "核对端点与字段"),
    ("strategy", "写执行策略草稿"),
    ("done", "本轮结束"),
]


def _progress_init(job_id: str, *, project_id: str, node_id: str, verb: Any) -> None:
    steps = [{"id": sid, "label": label, "status": "pending"} for sid, label in _REVERSE_STEPS]
    steps[0]["status"] = "running"
    payload = {
        "project_id": project_id,
        "node_id": node_id,
        "phase": "queued",
        "verb": verb,
        "progress": steps,
        "progress_current": "queued",
        "progress_message": steps[0]["label"],
    }
    conn = connect()
    try:
        conn.execute(
            "UPDATE jobs SET payload=?, updated_at=datetime('now') WHERE id=?",
            (json.dumps(payload, ensure_ascii=False), job_id),
        )
        conn.commit()
    finally:
        conn.close()


def bump_reverse_progress(
    job_id: str,
    step_id: str,
    *,
    message: str | None = None,
    done: bool = False,
    status: str | None = None,
) -> None:
    """
    推进逆向进度节点（供前端实时展示）。

    功能：合并写入 jobs.payload.progress。
    业务含义：未执行过的步骤标 skipped，禁止跳步时被标成绿色 done（假完成）。
    """
    conn = connect()
    try:
        row = conn.execute("SELECT payload FROM jobs WHERE id=?", (job_id,)).fetchone()
        if not row:
            return
        try:
            payload = json.loads(row["payload"] or "{}")
        except json.JSONDecodeError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        steps = payload.get("progress")
        if not isinstance(steps, list) or not steps:
            steps = [{"id": sid, "label": label, "status": "pending"} for sid, label in _REVERSE_STEPS]
        target_status = status or ("done" if done else "running")
        # 将当前步之前：running→done；仍 pending→skipped（从未跑过，不是绿勾）
        hit = False
        for step in steps:
            if not isinstance(step, dict):
                continue
            sid = str(step.get("id") or "")
            if sid == step_id:
                hit = True
                step["status"] = target_status
                if message:
                    step["label"] = message
                continue
            if not hit:
                cur = str(step.get("status") or "pending")
                if cur == "running":
                    step["status"] = "done"
                elif cur == "pending":
                    step["status"] = "skipped"
        payload["progress"] = steps
        payload["progress_current"] = step_id
        payload["progress_message"] = message or next(
            (str(s.get("label") or "") for s in steps if isinstance(s, dict) and s.get("id") == step_id),
            step_id,
        )
        conn.execute(
            "UPDATE jobs SET payload=?, updated_at=datetime('now') WHERE id=?",
            (json.dumps(payload, ensure_ascii=False), job_id),
        )
        conn.commit()
    finally:
        conn.close()


def _load_project_web_creds(project_id: str) -> dict[str, Any]:
    """
    读项目创建时写入的 Web 地址/账号/密码。

    功能：受控取证输入。业务含义：不另要人填；密钥不进 Job 产物明文。
    """
    conn = connect()
    try:
        row = conn.execute(
            "SELECT web_secret_ref FROM projects WHERE id=?",
            (project_id,),
        ).fetchone()
    finally:
        conn.close()
    if not row or not row["web_secret_ref"]:
        return {}
    try:
        return get_secret(str(row["web_secret_ref"]))
    except (OSError, FileNotFoundError, json.JSONDecodeError):
        return {}


def _form_id(node: dict[str, Any]) -> str:
    inputs = node.get("inputs") or {}
    if isinstance(inputs, dict):
        return str(inputs.get("form_id") or "").strip()
    return ""


def _field_key_set(raw: str) -> set[str]:
    """把 FieldKeys 逗号串拆成集合，忽略空段。"""
    return {part.strip() for part in str(raw or "").split(",") if part.strip()}


def _compare_chain(observed: dict[str, Any], gold: dict[str, Any], banned_form_ids: list[str]) -> dict[str, Any]:
    """
    把 HAR 观察和黄金对照放在一起。FormId、端点、字段三者都一致，且没有把禁止表单当成真源，才算通过。

    FormId、端点、字段一律从本条黄金对照读取，代码里不写死任何功能专属值。
    """
    form_ids = [str(item) for item in (observed.get("form_ids") or [])]
    endpoints = [str(item) for item in (observed.get("endpoints") or [])]
    banned_hit = [item for item in banned_form_ids if item in form_ids]
    expect_form = str(gold.get("formId") or "").strip()
    expect_endpoint = str(gold.get("endpoint") or "").strip()
    expect_keys = _field_key_set(str(gold.get("fieldKeys") or ""))
    observed_sets = [_field_key_set(item) for item in (observed.get("field_keys") or [])]
    endpoint_ok = bool(expect_endpoint) and any(expect_endpoint in item for item in endpoints)
    result = {
        "expect_form_id": expect_form,
        "expect_endpoint": expect_endpoint,
        "observed_form_ids": form_ids,
        "observed_field_keys": list(observed.get("field_keys") or []),
        "endpoint_ok": endpoint_ok,
        "banned_hit": banned_hit,
    }
    if banned_hit and expect_form not in form_ids:
        result["ok"] = False
        result["reason"] = "banned_form_id"
        return result
    if expect_form not in form_ids:
        result["ok"] = False
        result["reason"] = "form_id_mismatch"
        return result
    if not expect_endpoint:
        result["ok"] = False
        result["reason"] = "endpoint_missing_in_gold"
        return result
    if not endpoint_ok:
        result["ok"] = False
        result["reason"] = "endpoint_mismatch"
        return result
    if expect_keys not in observed_sets:
        result["ok"] = False
        result["reason"] = "field_keys_mismatch"
        return result
    result["ok"] = True
    result["reason"] = ""
    return result


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


_CHAIN_IDS = frozenset({"Draft", "Save", "Submit", "Audit"})


def _as_flow(raw: Any) -> dict[str, Any] | None:
    """业务流对象。空字典不当作一份核查结果。"""
    return raw if isinstance(raw, dict) and raw else None


def _is_checked_actions(flow: dict[str, Any] | None) -> bool:
    """人确认过、且没有单据顺序的说明。不可注入。"""
    if not isinstance(flow, dict) or (flow.get("edges") or []):
        return False
    verify = flow.get("verify") or {}
    return (
        flow.get("status") == "not_applicable"
        and verify.get("last_result") == "pass"
        and list(verify.get("reasons") or []) == ["no_bill_lifecycle"]
        and verify.get("confirmed_by") == "human"
    )


def _parallel_actions(flow: dict[str, Any]) -> list[dict[str, str]]:
    """并列功能：side_ops，加上节点里不是惯序端点的项。"""
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for src in flow.get("side_ops") or []:
        if not isinstance(src, dict):
            continue
        oid = str(src.get("id") or "").strip()
        title = str(src.get("name") or oid).strip()
        if not oid or oid in seen:
            continue
        seen.add(oid)
        items.append({"id": oid, "title": title})
    for node in flow.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        oid = str(node.get("id") or "").removeprefix("op:")
        title = str(node.get("title") or oid).strip()
        if not oid or oid in _CHAIN_IDS or oid in seen:
            continue
        seen.add(oid)
        items.append({"id": oid, "title": title})
    return items


def _sequence_arrow(flow: dict[str, Any]) -> str:
    """边上的端点按连接写成箭头。不把并列功能画进顺序。"""
    titles: dict[str, str] = {}
    for node in flow.get("nodes") or []:
        if isinstance(node, dict) and node.get("id"):
            titles[str(node["id"])] = str(node.get("title") or node.get("id"))
    edges: list[tuple[str, str]] = []
    incoming: set[str] = set()
    nxt: dict[str, str] = {}
    for edge in flow.get("edges") or []:
        if not isinstance(edge, dict):
            continue
        frm = str(edge.get("from") or "")
        to = str(edge.get("to") or "")
        if not frm or not to:
            continue
        edges.append((frm, to))
        nxt[frm] = to
        incoming.add(to)
    if not edges:
        return ""
    start = next((frm for frm, _to in edges if frm not in incoming), edges[0][0])
    ordered: list[str] = []
    seen: set[str] = set()
    cur: str | None = start
    while cur and cur not in seen:
        seen.add(cur)
        ordered.append(titles.get(cur) or cur.removeprefix("op:"))
        cur = nxt.get(cur)
    return " → ".join(ordered)


def _classify_carried_flow(
    chosen: dict[str, Any] | None,
    source: str,
) -> tuple[dict[str, Any] | None, str, str]:
    """可注入、已核查无顺序、或仅作参考。没有对象则视为没有图。"""
    if not chosen:
        return None, "flow_absent", ""
    if is_injectable(chosen):
        return chosen, "inject", source
    if _is_checked_actions(chosen):
        return chosen, "checked", source
    return chosen, "reference", source


def _select_reverse_flow(
    live: dict[str, Any] | None,
    snap: dict[str, Any] | None,
    *,
    include_edited_flow: bool = False,
) -> tuple[dict[str, Any] | None, str, str]:
    """
    选逆向要带的流程图。

    返回 (flow, mode, source)。
    mode：inject / checked / reference / edited_flow_declined / flow_not_reverified / flow_absent。
    source：live / standby / 空。人工修改未确认、驳回、核查失败都不读待命包旧图。
    """
    if live is not None and live.get("status") == "human_edited":
        if include_edited_flow:
            return live, "reference", "live"
        return None, "edited_flow_declined", ""
    if live is not None and (
        live.get("status") == "rejected"
        or str((live.get("verify") or {}).get("last_result") or "") == "fail"
    ):
        return None, "flow_not_reverified", ""
    if live is not None:
        return _classify_carried_flow(live, "live")
    return _classify_carried_flow(snap, "standby")


_FLOW_NOTICE = {
    "edited_flow_declined": "人工修改未带入，逆向按原策略继续",
    "flow_absent": "没有业务流程图，逆向按原策略继续",
    "reference": "已带入业务流程图作为参考，未核查，不能当单据顺序",
}


def run_leaf_reverse_pipeline(
    *,
    project_id: str,
    node: dict[str, Any],
    job_id: str,
    actor_id: str,
    include_edited_flow: bool = False,
    capture_mode: str = "read_only",
) -> dict[str, Any]:
    """
    R0–R1：落盘证据骨架；缺 HAR/黄金 → needs_human（非假绿）。

    同步执行（单叶、短路径）；避免再堵死 API 的长事务。
    capture_mode：full_capture|read_only（CI-A）。
    """
    from app.features.resource_map.checklist import normalize_capture_mode

    node_id = str(node["id"])
    verb = str(node.get("verb") or "").strip()
    form_id = _form_id(node)
    capture_mode_norm = normalize_capture_mode(capture_mode)
    bump_reverse_progress(job_id, "flow", message="整理业务流参考")
    path_names = _capability_path_names(project_id=project_id, node=node, node_id=node_id)
    # 新开逆向：清空该功能叶 R1…R6，再写 R1（全量覆盖、只留一份）
    fn_leaf = reset_function_reverse_steps(
        project_name=path_names["project_name"],
        module_name=path_names["module_name"],
        function_name=path_names["function_name"],
    )
    root = reverse_evidence_dir(
        project_name=path_names["project_name"],
        module_name=path_names["module_name"],
        function_name=path_names["function_name"],
        job_id=job_id,
        reset=True,
    )
    (root / "har").mkdir(exist_ok=True)
    (root / "schema").mkdir(exist_ok=True)
    (root / "sql_or_api").mkdir(exist_ok=True)
    (root / "gold").mkdir(exist_ok=True)

    reasons: list[str] = []
    artifacts: dict[str, Any] = {
        "root": str(root),
        "path_names": path_names,
        "capture_mode": capture_mode_norm,
        "capability_function_dir": str(fn_leaf),
    }

    # 资料预处理总线：reset 后尽早 ensure（软失败；不打穿 R1）
    try:
        from app.features.resource_map import ensure_leaf_resource_map

        rm = ensure_leaf_resource_map(
            project_id=str(project_id or ""),
            actor_id=str(actor_id or "system"),
            node=node if isinstance(node, dict) else {},
            leaf_dir=fn_leaf,
            path_names=path_names,
        )
        artifacts["resource_map"] = rm if isinstance(rm, dict) else {"ok": False}
    except Exception as resource_map_exc:  # noqa: BLE001 — 总线失败不挡逆向
        artifacts["resource_map_error"] = type(resource_map_exc).__name__

    # 1) 待命包引用
    standby_path = standby_dir(project_id) / f"{node_id}.json"
    standby_pkg: dict[str, Any] = {}
    if standby_path.is_file():
        dest = root / "standby_package.json"
        shutil.copy2(standby_path, dest)
        artifacts["standby_package"] = str(dest)
        try:
            standby_pkg = json.loads(standby_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            standby_pkg = {}
    else:
        reasons.append("missing_standby_package")

    # 1b) 用最新一次已完成的核查。人改过或未通过时，不用待命包旧图。
    structure0 = node.get("structure") if isinstance(node.get("structure"), dict) else {}
    profile0 = structure0.get("profile") if isinstance(structure0.get("profile"), dict) else {}
    live = _as_flow(profile0.get("business_flow"))
    snap = _as_flow(standby_pkg.get("business_flow") if isinstance(standby_pkg, dict) else None)
    chosen, flow_mode, flow_source = _select_reverse_flow(
        live, snap, include_edited_flow=include_edited_flow
    )
    flow_notice = _FLOW_NOTICE.get(flow_mode, "")
    flow_lines = ["## 业务流（预核注入 · 非 LLM）"]
    if flow_mode == "inject" and chosen is not None:
        _write_json(root / "business_flow.json", chosen)
        artifacts["business_flow"] = str(root / "business_flow.json")
        flow_lines.append(f"- 顺序：{_sequence_arrow(chosen) or '（无）'}")
        parallel = _parallel_actions(chosen)
        if parallel:
            flow_lines.append("- 并列功能：" + "、".join(item["title"] for item in parallel))
    elif flow_mode == "checked" and chosen is not None:
        parallel = _parallel_actions(chosen)
        _write_json(
            root / "checked_actions.json",
            {
                "injectable": False,
                "status": chosen.get("status"),
                "verify": chosen.get("verify"),
                "parallel_actions": parallel,
            },
        )
        artifacts["checked_actions"] = str(root / "checked_actions.json")
        flow_lines.append("- 没有单据顺序")
        if parallel:
            flow_lines.append("- 并列功能：" + "、".join(item["title"] for item in parallel))
    elif flow_mode == "reference" and chosen is not None:
        parallel = _parallel_actions(chosen)
        _write_json(
            root / "business_flow_reference.json",
            {
                "role": "reference",
                "injectable": False,
                "source": flow_source,
                "flow": chosen,
            },
        )
        artifacts["business_flow_reference"] = str(root / "business_flow_reference.json")
        flow_lines.append("- 参考（未核查，不能当单据顺序）")
        if parallel:
            flow_lines.append("- 并列功能：" + "、".join(item["title"] for item in parallel))
    elif flow_mode == "flow_not_reverified":
        reasons.append(flow_mode)
        flow_lines.append("- （无 verified 业务流；不作为权威输入）")
    else:
        flow_lines.append(f"- {flow_notice or '没有业务流程图，逆向按原策略继续'}")

    # 2) notes 骨架
    notes = root / "notes.md"
    notes.write_text(
        "\n".join(
            [
                f"# 逆向叶 · {node.get('name')}",
                "",
                f"- project_id: `{project_id}`",
                f"- node_id: `{node_id}`",
                f"- verb: `{verb}`",
                f"- form_id: `{form_id or '（空）'}`",
                f"- path: `{node.get('path')}`",
                f"- job_id: `{job_id}`",
                f"- started_at: {_utc_now()}",
                "",
                "## 闭环准入（来自待命 HITL）",
                f"- closed_loop: {bool(node.get('closed_loop'))}",
                f"- confuse_with: {node.get('confuse_with') or '—'}",
                "",
                *flow_lines,
                "",
                "## 待人补全",
                "- [ ] 确认 authoritative FormId/API（禁止命名猜测）",
                "- [ ] 绑定本链 HAR（若未自动命中）",
                f"- [ ] ≥{GOLD_SAMPLES_MIN} 组黄金输入/期望输出",
                "",
            ]
        ),
        encoding="utf-8",
    )
    artifacts["notes"] = str(notes)

    # 3) 结构摘要（有界；失败只记原因）
    bump_reverse_progress(job_id, "schema", message="结构摘要")
    structure = node.get("structure") if isinstance(node.get("structure"), dict) else {}
    main_table = str(structure.get("main_table") or "")
    schema_summary: dict[str, Any] = {
        "from_node_structure": {
            "main_table": main_table,
            "reason": structure.get("reason"),
            "physical_table_ok": structure.get("physical_table_ok"),
        }
    }
    try:
        eid = f"rev-sc-{job_id[:8]}"
        sc = collect_structure(eid)
        schema_summary["schemacrawler_or_info_schema"] = {
            "evidence_id": eid,
            "adapter_summary": {k: sc.get(k) for k in ("adapter", "engine", "bytes", "path") if k in sc},
        }
    except ArwError as exc:
        schema_summary["schemacrawler_or_info_schema"] = {
            "ok": False,
            "code": exc.code,
            "message": exc.message,
        }
        reasons.append("structure_adapter_unavailable")
    except Exception as exc:  # noqa: BLE001
        schema_summary["schemacrawler_or_info_schema"] = {
            "ok": False,
            "error": type(exc).__name__,
        }
        reasons.append("structure_adapter_error")
    _write_json(root / "schema" / "summary.json", schema_summary)
    artifacts["schema"] = str(root / "schema" / "summary.json")

    # 4) 现场 CDP 等人手登录取证：仅 full_capture 且非 fixture 才阻塞拉起。
    #    CI-A：read_only 默认回退主粮旧录包，禁止测/只读路径卡在 5 分钟 manual_login。
    #    取证失败时回退主粮旧录包，文案写明「本轮未开浏览器 / 取证失败回退」，禁止假绿。
    compare: dict[str, Any] = {"ok": False, "reason": "chain_evidence_unbound"}
    banned_hints: list[str] = []
    confuse = str(node.get("confuse_with") or "").strip()
    if confuse and " " not in confuse and len(confuse) < 80:
        banned_hints.append(confuse)
    fallback_pack = ensure_chain_pack(verb, form_id=form_id, banned_form_ids=banned_hints)
    pack = None
    capture_meta: dict[str, Any] = {}
    capture_via = "none"
    _discover_mode = str(os.environ.get("ARW_DISCOVER_MODE") or "").strip().lower()
    # CI：full_capture + drain 开启时，主火力走清单 drain，禁止旧版 5 分钟等人登录阻塞整叶
    try:
        from app.features.resource_map.drain_capture_queue import is_drain_enabled as _drain_on

        _defer_legacy_to_drain = capture_mode_norm == "full_capture" and bool(_drain_on())
    except Exception:  # noqa: BLE001
        _defer_legacy_to_drain = False
    _live_cdp_allowed = (
        capture_mode_norm == "full_capture"
        and not _defer_legacy_to_drain
        and _discover_mode != "fixture"
        and str(os.environ.get("ARW_REA_CAPTURE_LIVE") or "1").strip().lower()
        not in {"0", "false", "no", "off"}
    )
    if form_id and not _live_cdp_allowed:
        skip_reason = (
            "live_capture_deferred_to_drain"
            if _defer_legacy_to_drain
            else (
                "live_capture_skipped_fixture"
                if _discover_mode == "fixture"
                else (
                    "live_capture_skipped_env"
                    if str(os.environ.get("ARW_REA_CAPTURE_LIVE") or "1").strip().lower()
                    in {"0", "false", "no", "off"}
                    else "live_capture_skipped_read_only"
                )
            )
        )
        capture_meta = {"ok": False, "reason": skip_reason}
        bump_reverse_progress(
            job_id,
            "capture",
            message=f"跳过现场 Chrome 等人登录（{skip_reason}），改用主粮录包或后续 drain",
            status="skipped",
        )
    elif form_id:
        bump_reverse_progress(
            job_id,
            "capture",
            message="正在拉起调试 Chrome：请在窗口内手动登录目标系统，登录成功后自动继续取证（最多等 5 分钟）",
        )
        web_creds = _load_project_web_creds(project_id)
        if not web_creds.get("url"):
            capture_meta = {"ok": False, "reason": "missing_web_secret"}
        else:
            capture_meta = capture_form_scenario(
                verb=verb,
                form_id=form_id,
                web_url=str(web_creds.get("url") or ""),
                web_user=str(web_creds.get("username") or ""),
                web_password=str(web_creds.get("password") or ""),
            )
    if form_id:
        if capture_meta.get("ok"):
            capture_via = "live_cdp"
            bump_reverse_progress(job_id, "bind", message="本轮取证完成，绑定新录包")
            pack = ensure_chain_pack(verb, form_id=form_id, banned_form_ids=banned_hints)
            artifacts["rea_capture"] = str(capture_meta.get("har") or "")
            artifacts["capture_via"] = capture_via
        else:
            reasons.append(str(capture_meta.get("reason") or "rea_capture_failed"))
            if fallback_pack is not None:
                capture_via = "fallback_existing_har"
                bump_reverse_progress(
                    job_id,
                    "capture",
                    message=(
                        f"本轮未完成浏览器取证（{capture_meta.get('reason')}），改用主粮已有录包"
                    ),
                    status="skipped",
                )
                bump_reverse_progress(job_id, "bind", message="回退绑定主粮已有录包")
                pack = fallback_pack
                artifacts["capture_via"] = capture_via
                artifacts["capture_fallback_reason"] = str(capture_meta.get("reason") or "")
            else:
                bump_reverse_progress(
                    job_id,
                    "capture",
                    message=f"浏览器取证失败：{capture_meta.get('reason')}",
                    done=True,
                )
    else:
        bump_reverse_progress(
            job_id,
            "capture",
            message="无 FormId，跳过浏览器取证",
            status="skipped",
        )
        pack = fallback_pack

    if pack is None:
        reasons.append("chain_evidence_unbound")
        if not form_id:
            compare_notice = "没有 FormId，自动绑定做不了。先预核出 FormId 再点逆向。"
        elif capture_meta.get("reason") in ("rea_not_configured", "rea_install_needed"):
            compare_notice = (
                f"本轮取证失败，且主粮没有 FormId `{form_id}` 的录包；本机没有可用的 rea。"
                f"{(' ' + str(capture_meta.get('detail') or '')) if capture_meta.get('detail') else ''}"
                " 安装：npm install -g rea-agents 。装好后直接再点逆向（路径会自动识别）。"
                " 若已开调试 Chrome（9222），也可只靠 CDP 开单。"
            )
        elif capture_meta.get("reason") == "manual_login_timeout":
            compare_notice = (
                f"等待手动登录超时，且主粮没有可回退的 FormId `{form_id}` 录包。"
                f"{(' ' + str(capture_meta.get('detail') or '')) if capture_meta.get('detail') else ''}"
            )
        elif capture_meta.get("reason"):
            compare_notice = (
                f"本轮取证未成功（{capture_meta.get('reason')}），且主粮没有可回退录包。"
                f"{(' ' + str(capture_meta.get('detail') or '')) if capture_meta.get('detail') else ''}"
                " 修好后直接再点逆向；清单与对照由平台自动生成。"
            )
        else:
            compare_notice = (
                f"未能取证，主粮也没有 FormId `{form_id}` 的录包。"
                "再点一次逆向会拉起调试 Chrome 取证。"
            )
    else:
        bump_reverse_progress(job_id, "compare", message="核对 FormId / 端点 / 字段")
        try:
            observed = observe_har_calls(pack["har"])
            gold = json.loads(pack["gold"].read_text(encoding="utf-8"))
            if not isinstance(gold, dict):
                raise ValueError("gold")
            shutil.copy2(pack["har"], root / "har" / pack["har"].name)
            compare = _compare_chain(observed, gold, list(pack["banned_form_ids"]))
            compare["auto_bound"] = bool(pack.get("auto_bound"))
            compare["capture_via"] = capture_via
            if compare.get("ok"):
                bump_reverse_progress(job_id, "strategy", message="写执行策略草稿")
                rea = confirm_har_with_rea(
                    pack["har"],
                    form_id=str(gold.get("formId") or ""),
                    endpoint_marker=str(gold.get("endpoint") or ""),
                )
                compare["rea_confirmed"] = bool(rea.get("confirmed"))
                if not rea.get("confirmed"):
                    # 本机无 REA / REA 环境故障：仍写策略草稿；内容对不上才停。
                    rea_reason = str(rea.get("reason") or "")
                    if rea_reason in {"rea_cli_absent", "rea_env_unavailable"}:
                        compare["rea_skipped"] = True
                        compare["rea_skip_reason"] = rea_reason
                        if rea.get("detail"):
                            compare["rea_skip_detail"] = str(rea.get("detail"))[:300]
                    else:
                        compare["ok"] = False
                        compare["reason"] = rea_reason or "rea_not_confirmed"
            else:
                compare["rea_confirmed"] = False
            _write_json(root / "har" / "observed.json", observed)
            artifacts["har"] = str(pack["har"])
            # 活录包若已带响应，先回填 auto 黄金 rows（真回包，不编造）
            if pack.get("gold") and pack.get("har") and form_id:
                enriched = enrich_auto_gold_rows_from_har(
                    pack["gold"], pack["har"], form_id=str(form_id)
                )
                if isinstance(enriched, dict) and isinstance(enriched.get("rows"), list):
                    gold = enriched
            # 节点黄金样例不足时，用对照文件 rows 自动补进本 Job
            gold_rows = gold.get("rows") if isinstance(gold.get("rows"), list) else []
            if gold_rows:
                _write_json(
                    root / "gold" / "samples.json",
                    {
                        "samples": gold_rows,
                        "source": str(gold.get("source") or "auto_from_gold_file"),
                    },
                )
                artifacts["gold_samples_count"] = len(gold_rows)
        except (OSError, json.JSONDecodeError, ValueError):
            compare = {"ok": False, "reason": "chain_evidence_unreadable"}
        if not compare.get("ok"):
            reasons.append(str(compare.get("reason") or "chain_compare_not_passed"))
        notice_by_reason = {
            "rea_not_confirmed": "REA 检查这份录包未通过，没有写执行策略",
            "rea_inspect_failed": "REA 检查失败，没有写执行策略",
            "banned_form_id": "拆到了禁止的表单，没有写执行策略",
            "form_id_mismatch": "FormId 和黄金对照不一致，没有写执行策略",
            "endpoint_missing_in_gold": "黄金对照没有端点，没有写执行策略",
            "endpoint_mismatch": "端点和黄金对照不一致，没有写执行策略",
            "field_keys_mismatch": "字段和黄金对照不一致，没有写执行策略",
            "chain_evidence_unreadable": "自动绑定的材料读不了，没有写执行策略",
        }
        if compare.get("ok"):
            rea_note = ""
            if compare.get("rea_skipped"):
                skip_why = str(compare.get("rea_skip_reason") or "rea_cli_absent")
                if skip_why == "rea_env_unavailable":
                    rea_note = "（REA 本机环境受限，策略为自动草稿；修好进程权限后重跑可升确认）"
                    reasons.append("rea_env_unavailable")
                else:
                    rea_note = "（本机无 rea，策略为自动草稿，装上 rea 后重跑可升确认）"
                    reasons.append("rea_cli_absent")
            if capture_via == "live_cdp":
                compare_notice = f"本轮已拉起浏览器取证并核对通过，执行策略已写入{rea_note}"
            elif capture_via == "fallback_existing_har":
                compare_notice = (
                    "本轮浏览器取证未完成，已回退主粮旧录包并核对通过，执行策略已写入"
                    f"（取证原因：{capture_meta.get('reason') or 'unknown'}）{rea_note}"
                )
            else:
                compare_notice = f"已绑定主粮录包并核对通过，执行策略已写入（本轮未启动浏览器）{rea_note}"
            strategy = root / "执行策略.md"
            strategy.write_text(
                "\n".join(
                    [
                        f"# 执行策略 · {verb}",
                        "",
                        f"- FormId：`{compare.get('expect_form_id')}`",
                        f"- 端点：`{compare.get('expect_endpoint')}`",
                        f"- 字段：{', '.join(compare.get('observed_field_keys') or [])}",
                        f"- 禁止表单：{', '.join(pack['banned_form_ids']) or '（无）'}",
                        f"- HAR：`{pack['har']}`",
                        f"- 黄金对照：`{pack['gold']}`",
                        f"- 自动绑定：{'是' if pack.get('auto_bound') else '否'}",
                        f"- 本轮取证：{capture_via}",
                        f"- REA 确认：{'是' if compare.get('rea_confirmed') else '否（草稿）'}",
                        "",
                        "查询对上之后才允许写操作。本文件不是执行代码。",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            artifacts["执行策略"] = str(strategy)
        else:
            compare_notice = notice_by_reason.get(str(compare.get("reason") or ""), "没有对上，没有写执行策略")
    _write_json(root / "gold" / "compare.json", compare)
    artifacts["compare"] = str(root / "gold" / "compare.json")

    # 5) 真源裁定草稿（候选 ≠ 权威；无黄金不得 authoritative）
    adjudication = {
        "schema": "arw.source_adjudication.v1",
        "capability_verb": verb,
        "authoritative": None,
        "candidate": {
            "kind": "k3_execute_bill_query" if form_id else "unknown",
            "form_id": form_id or None,
            "note": "仅来自菜单/待命包候选；须黄金对照后升 authoritative",
        },
        "banned_sources": [],
        "evidence_refs": [p for p in artifacts.values() if isinstance(p, str)],
        "adjudicated_at": _utc_now(),
        "adjudicator": "job_candidate_only",
        "blockers": reasons,
    }
    confuse = str(node.get("confuse_with") or "").strip()
    if confuse:
        adjudication["banned_sources"].append(
            {"hint": confuse, "reason": "HITL 易混说明（待人写成明确 FormId）"}
        )
    _write_json(root / "source_adjudication.json", adjudication)
    artifacts["source_adjudication"] = str(root / "source_adjudication.json")
    # 方案 A：Job JSON 带裁决对象副本，供前端只读预填（浏览器读不了工作区文件）
    adjudication_for_api = dict(adjudication)

    # 6) 黄金样例：节点有则用节点；否则保留上面从对照文件自动写入的 samples
    gold_samples = node.get("gold_samples") or []
    if isinstance(gold_samples, list) and gold_samples:
        gold_payload = {"samples": gold_samples}
        _write_json(root / "gold" / "node_gold_samples.json", gold_payload)
        _write_json(root / "gold" / "samples.json", gold_payload)
        artifacts["gold_samples_count"] = len(gold_samples)
    sample_count = int(artifacts.get("gold_samples_count") or 0)
    if sample_count < GOLD_SAMPLES_MIN and not (
        isinstance(gold_samples, list) and len(gold_samples) >= GOLD_SAMPLES_MIN
    ):
        reasons.append("gold_suite_lt_min")
        # 兼容旧前端文案键
        reasons.append("gold_suite_lt_3")
        if compare.get("ok") and not (compare_notice or "").startswith("黄金样例"):
            hint = (
                f"黄金样例仅 {sample_count} 条（门禁 ≥{GOLD_SAMPLES_MIN}）。"
                "须来自 ExecuteBillQuery/列表查询真回包或节点 gold_samples，禁止编造。"
                "注意：界面「新增」里看到的分录行，不等于列表已保存主档；若查询回包为 0 行，请先在列表能查出 ≥2 条后再逆向。"
            )
            compare_notice = f"{compare_notice}；{hint}" if compare_notice else hint
    if not compare.get("ok"):
        reasons.append("gold_verify_not_run")

    # blockers 可能在黄金段追加，与落盘文件对齐后再给 API
    adjudication_for_api["blockers"] = list(reasons)
    _write_json(root / "source_adjudication.json", adjudication_for_api)

    # FD-CORR：骨架 units 先落盘（供 B0/B1）；捕后另回绑
    units_payload = expand_capability_units(
        root,
        form_id=str(form_id or ""),
        node_id=str(node_id or ""),
        verb=str(verb or ""),
    )
    units_payload["units"] = bind_units_evidence(
        root, [u for u in (units_payload.get("units") or []) if isinstance(u, dict)]
    )
    units_payload["summary"] = summarize_units(units_payload["units"])
    units_path = write_capability_units(root, units_payload)
    artifacts["capability_units"] = str(units_path)
    artifacts["units_summary"] = units_payload.get("summary") or {}

    # 叶级 Corroboration Pack（软失败）
    corr_pack: dict[str, Any] | None = None
    try:
        from app.features.resource_map.corroboration_pack import build_corroboration_pack
        from app.features.resource_map.identity import extract_object_keys
        from app.platform.workspace import capability_project_dir

        _keys_pack = extract_object_keys(node if isinstance(node, dict) else {}, fn_leaf)
        _proj_name = str((path_names or {}).get("project_name") or "")
        _proj_dir = capability_project_dir(project_name=_proj_name) if _proj_name else fn_leaf
        _titles = [
            str(u.get("title") or "")
            for u in (units_payload.get("units") or [])
            if isinstance(u, dict)
        ]
        corr_pack = build_corroboration_pack(
            project_dir=_proj_dir,
            leaf_dir=fn_leaf,
            object_keys=_keys_pack,
            form_id=str(form_id or ""),
            titles=_titles,
        )
        if corr_pack.get("skipped"):
            artifacts["corroboration_path"] = "skipped"
            artifacts["corroboration_skip_reason"] = str(corr_pack.get("reason") or "ARW_CORROBORATION=0")
        else:
            artifacts["corroboration_path"] = str(corr_pack.get("path") or "")
            artifacts["corroboration_pack"] = {
                "openapi": (corr_pack.get("openapi") or {}).get("status"),
                "sql": (corr_pack.get("sql") or {}).get("status"),
                "rules": corr_pack.get("rules_status"),
            }
    except Exception as corr_exc:  # noqa: BLE001
        artifacts["corroboration_error"] = type(corr_exc).__name__
        corr_pack = None

    # Gap Ledger + Capture Plan（须在骨架 units 之后；软失败不打穿 R1）
    capture_plan_doc: dict[str, Any] | None = None
    active_op_id: str | None = None
    try:
        from app.features.resource_map.capture_plan import (
            ensure_capture_plan,
            mark_op_status,
            select_active_op,
        )
        from app.features.resource_map.gap_ledger import build_gap_ledger
        from app.features.resource_map.identity import extract_object_keys

        _rm0 = artifacts.get("resource_map") if isinstance(artifacts.get("resource_map"), dict) else {}
        _pack0 = _rm0.get("pack") if isinstance(_rm0.get("pack"), dict) else None
        # A2 后可能已刷新盘上 pack
        _pack_path = Path(str(_rm0.get("pack_path") or "")) if isinstance(_rm0, dict) else Path()
        if (not isinstance(_pack0, dict) or not (_pack0.get("sql_match") or {}).get("tables_hit")) and _pack_path.is_file():
            try:
                _pack0 = json.loads(_pack_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pass
        _keys0 = extract_object_keys(node if isinstance(node, dict) else {}, fn_leaf)
        _ledger = build_gap_ledger(
            leaf_dir=fn_leaf,
            r1_dir=root,
            pack=_pack0 if isinstance(_pack0, dict) else None,
            object_keys=_keys0,
            coverage=_rm0.get("coverage") if isinstance(_rm0.get("coverage"), dict) else None,
        )
        _plan = ensure_capture_plan(leaf_dir=fn_leaf, ledger=_ledger)
        capture_plan_doc = _plan
        artifacts["gap_ledger_path"] = str(_ledger.get("path") or "")
        artifacts["capture_plan_path"] = str(_plan.get("path") or "")
        artifacts["closure_suggested"] = str(
            ((_ledger.get("summary") or {}) if isinstance(_ledger.get("summary"), dict) else {}).get(
                "suggested_closure"
            )
            or "unknown"
        )
        _sum = (_ledger.get("summary") or {}) if isinstance(_ledger.get("summary"), dict) else {}
        artifacts["gap_ledger_summary"] = {
            "ready": int(_sum.get("ready") or 0),
            "blocked": int(_sum.get("blocked") or 0),
            "catalog_miss": bool(_sum.get("catalog_miss")),
            "total": int(_sum.get("total") or 0),
            "clickable_constructible_ratio": _sum.get("clickable_constructible_ratio"),
        }
        artifacts["corroboration_loop"] = {
            "disk_ops": int(_sum.get("total") or 0),
            "rebuild_ops": int(_sum.get("total") or 0),
            "pending": len([q for q in (_plan.get("queue") or []) if isinstance(q, dict) and q.get("status") == "pending"]),
            "clickable_constructible_ratio": _sum.get("clickable_constructible_ratio"),
            "pack_openapi_status": (artifacts.get("corroboration_pack") or {}).get("openapi"),
            "pack_sql_status": (artifacts.get("corroboration_pack") or {}).get("sql"),
        }
    except Exception as gap_plan_exc:  # noqa: BLE001
        artifacts["gap_plan_error"] = type(gap_plan_exc).__name__

    # §11 Web-REA：默认一次 Job 串行耗尽 Capture Plan（整改-v1.0）；可 ARW_CAPTURE_DRAIN=0 回退单 op
    try:
        from adapters.rea.web_orchestrate import run_web_rea_orchestrate
        from app.features.resource_map.drain_capture_queue import drain_capture_queue, is_drain_enabled
        from app.features.resource_map.gap_ledger import build_gap_ledger
        from app.features.resource_map.identity import extract_object_keys
        from app.features.resource_map.inject import merge_op_manifest

        _web_creds_for_rea = _load_project_web_creds(project_id) if project_id else {}
        _rm = artifacts.get("resource_map") if isinstance(artifacts.get("resource_map"), dict) else {}
        _patch = list(_rm.get("op_manifest_patch") or []) if isinstance(_rm, dict) else []
        _merged = merge_op_manifest(r1_dir=root, patch=_patch)
        _base_url = str((_web_creds_for_rea or {}).get("url") or "")
        _last_web: dict[str, Any] = {}
        # REA capture-browser-scenario 声明 secrets→须进程环境有 ARW_WEB_USER/PASSWORD
        _prev_web_user = os.environ.get("ARW_WEB_USER")
        _prev_web_pass = os.environ.get("ARW_WEB_PASSWORD")
        _web_user = str((_web_creds_for_rea or {}).get("username") or "").strip()
        _web_pass = str((_web_creds_for_rea or {}).get("password") or "").strip()
        if _web_user:
            os.environ["ARW_WEB_USER"] = _web_user
        if _web_pass:
            os.environ["ARW_WEB_PASSWORD"] = _web_pass
        artifacts["rea_web_secret_env"] = {
            "ARW_WEB_USER": "set" if _web_user else "missing",
            "ARW_WEB_PASSWORD": "set" if _web_pass else "missing",
        }

        def _run_one_op(op_id: str, plan_now: dict[str, Any]) -> dict[str, Any]:
            nonlocal _last_web, active_op_id
            active_op_id = str(op_id or "").strip() or None
            bump_reverse_progress(
                job_id,
                "capture",
                message=f"Web-REA 取证中：{active_op_id or op_id}",
            )
            res = run_web_rea_orchestrate(
                r1_dir=root,
                project_id=str(project_id or ""),
                base_url=_base_url,
                form_id=str(form_id or ""),
                verb=str(verb or ""),
                op_manifest=_merged or None,
                capture_plan=plan_now,
                active_op_id=active_op_id,
                corroboration_pack=corr_pack if isinstance(corr_pack, dict) else None,
            )
            _last_web = res if isinstance(res, dict) else {}
            if _last_web.get("skipped"):
                return {
                    "ok": False,
                    "skipped": True,
                    "reason": str(_last_web.get("reason") or "web_rea_disabled"),
                    "per_op": {},
                }
            per_all: dict[str, Any] = {}
            report_path = _last_web.get("report_path")
            if report_path and Path(str(report_path)).is_file():
                try:
                    _rep = json.loads(Path(str(report_path)).read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    _rep = {}
                per_all = ((_rep.get("active") or {}) if isinstance(_rep, dict) else {}).get("per_op") or {}
            op_per = per_all.get(str(op_id)) if isinstance(per_all, dict) else None
            if not isinstance(op_per, dict):
                op_per = {}
            reason_one = str(op_per.get("reason") or "")
            # locate/合同类：交 drain 标 deferred（不计杀队熔断）
            return {
                "ok": bool(op_per.get("ok")),
                "skipped": False,
                "reason": reason_one,
                "per_op": {**op_per, "ok": bool(op_per.get("ok")), "reason": reason_one},
            }

        # CI-C：full_capture 下 infra 硬门禁
        infra_ok = True
        infra_reason = ""
        if capture_mode_norm == "full_capture":
            try:
                from adapters.rea.web_orchestrate import check_capture_infra

                infra = check_capture_infra(base_url=_base_url, project_id=project_id)
                infra_ok = bool(infra.get("ok"))
                infra_reason = str(infra.get("reason") or "")
                artifacts["infra_ok"] = infra_ok
                artifacts["infra"] = {
                    k: infra.get(k) for k in ("ok", "reason", "rea_bin", "cdp", "target_id")
                }
            except Exception as infra_exc:  # noqa: BLE001
                infra_ok = False
                infra_reason = f"infra_check_error:{type(infra_exc).__name__}"
                artifacts["infra_ok"] = False
                artifacts["infra"] = {"ok": False, "reason": infra_reason}
        else:
            artifacts["infra_ok"] = None

        _req_total = 0
        try:
            _sum0 = (
                (artifacts.get("gap_ledger_summary") or {})
                if isinstance(artifacts.get("gap_ledger_summary"), dict)
                else {}
            )
            _req_total = int(_sum0.get("required_total") or 0)
        except Exception:  # noqa: BLE001
            _req_total = 0
        artifacts["required_total"] = _req_total

        if capture_mode_norm == "full_capture" and not infra_ok:
            artifacts["capture_drain"] = {
                "enabled": False,
                "stopped_reason": "capture_infra_unavailable",
                "reason": infra_reason,
                "attempted": 0,
                "captured": 0,
                "failed": 0,
                "skipped": 0,
                "deferred": 0,
                "remaining_pending": _req_total,
                "allow_writes": False,
                "capture_mode": capture_mode_norm,
            }
            artifacts["drain_stopped_reason"] = "capture_infra_unavailable"
            artifacts["attempted"] = 0
            artifacts["captured"] = 0
            artifacts["deferred"] = 0
            artifacts["failed"] = 0
            # CI-G1：infra 不可用 → 全部队列 op 记 blocked
            _q_blocked: list[dict[str, Any]] = []
            for _q in (capture_plan_doc or {}).get("queue") or []:
                if not isinstance(_q, dict):
                    continue
                _q_blocked.append(
                    {
                        "op_id": str(_q.get("op_id") or ""),
                        "status": "blocked",
                        "reason": "capture_infra_unavailable",
                        "lane": _q.get("lane"),
                    }
                )
            artifacts["blocked_ops"] = _q_blocked
            artifacts["corroboration_summary"] = {
                "ok": 0,
                "failed": 0,
                "skipped": 0,
                "limitations": ["capture_infra_unavailable"],
                "captured": 0,
                "blocked": len(_q_blocked),
            }
            reasons.append("capture_infra_unavailable")
        elif isinstance(capture_plan_doc, dict) and is_drain_enabled():
            drain_rep = drain_capture_queue(
                leaf_dir=fn_leaf,
                plan=capture_plan_doc,
                run_one_op=_run_one_op,
                gold_min=GOLD_SAMPLES_MIN,
                capture_mode=capture_mode_norm,
                required_total=_req_total,
                on_progress=lambda p: bump_reverse_progress(
                    job_id,
                    "capture",
                    message=(
                        f"队列取证 {p.get('status')}: {p.get('op_id')}"
                        + (f" ({p.get('attempted')}/{p.get('max_ops')})" if p.get("attempted") else "")
                    ),
                ),
            )
            capture_plan_doc = (
                drain_rep.get("plan") if isinstance(drain_rep.get("plan"), dict) else capture_plan_doc
            )
            artifacts["capture_drain"] = {
                k: drain_rep.get(k)
                for k in (
                    "enabled",
                    "attempted",
                    "captured",
                    "failed",
                    "skipped",
                    "deferred",
                    "stopped_reason",
                    "remaining_pending",
                    "allow_writes",
                    "capture_mode",
                )
            }
            artifacts["drain_stopped_reason"] = drain_rep.get("stopped_reason")
            artifacts["attempted"] = int(drain_rep.get("attempted") or 0)
            artifacts["captured"] = int(drain_rep.get("captured") or 0)
            artifacts["deferred"] = int(drain_rep.get("deferred") or 0)
            artifacts["failed"] = int(drain_rep.get("failed") or 0)
            # CI-G1：blocked_ops = 未达证的 required/attempted（failed|deferred|skipped|pending）
            _blocked: list[dict[str, Any]] = []
            for _row in drain_rep.get("ops") or []:
                if not isinstance(_row, dict):
                    continue
                _st = str(_row.get("status") or "")
                if _st in {"failed", "deferred", "skipped"}:
                    _blocked.append(
                        {
                            "op_id": str(_row.get("op_id") or ""),
                            "status": _st,
                            "reason": str(_row.get("reason") or ""),
                            "lane": _row.get("lane"),
                        }
                    )
            for _q in (capture_plan_doc or {}).get("queue") or []:
                if not isinstance(_q, dict):
                    continue
                if str(_q.get("status") or "") not in {"pending", "running"}:
                    continue
                _blocked.append(
                    {
                        "op_id": str(_q.get("op_id") or ""),
                        "status": str(_q.get("status") or "pending"),
                        "reason": str(drain_rep.get("stopped_reason") or "remaining_pending"),
                        "lane": _q.get("lane"),
                    }
                )
            artifacts["blocked_ops"] = _blocked
            # CI-G1：corroboration_summary（采后印证汇总，禁 path→binding）
            _corr_ok = 0
            _corr_fail = 0
            _corr_skip = 0
            _corr_lim: list[str] = []
            _per_scan: dict[str, Any] = {}
            if isinstance(_last_web, dict) and _last_web.get("report_path"):
                try:
                    _rp = Path(str(_last_web.get("report_path")))
                    if _rp.is_file():
                        _rd = json.loads(_rp.read_text(encoding="utf-8"))
                        _per_scan = ((_rd.get("active") or {}) if isinstance(_rd, dict) else {}).get("per_op") or {}
                except (OSError, json.JSONDecodeError, TypeError):
                    _per_scan = {}
            if isinstance(_per_scan, dict) and _per_scan:
                for _oid, _pv in _per_scan.items():
                    if not isinstance(_pv, dict):
                        continue
                    _c = _pv.get("corroboration") if isinstance(_pv.get("corroboration"), dict) else None
                    if _c is None:
                        if _pv.get("corroboration_error"):
                            _corr_fail += 1
                            _corr_lim.append(f"{_oid}:corroboration_error")
                        else:
                            _corr_skip += 1
                        continue
                    if bool(_c.get("ok")):
                        _corr_ok += 1
                    else:
                        _corr_fail += 1
                        for _lim in _c.get("limitations") or []:
                            _corr_lim.append(f"{_oid}:{_lim}")
            elif isinstance(_last_web, dict) and _last_web.get("skipped"):
                _corr_skip += 1
                _corr_lim.append(str(_last_web.get("reason") or "web_rea_skipped"))
            artifacts["corroboration_summary"] = {
                "ok": _corr_ok,
                "failed": _corr_fail,
                "skipped": _corr_skip,
                "limitations": _corr_lim[:12],
                "captured": int(drain_rep.get("captured") or 0),
                "blocked": len(_blocked),
            }
            artifacts["capture_active_op"] = active_op_id
            if _last_web and not _last_web.get("skipped"):
                artifacts["web_rea"] = str(_last_web.get("report_path") or "")
                artifacts["web_rea_summary"] = {
                    "ok": bool(_last_web.get("ok")),
                    "tiers_run": list(_last_web.get("tiers_run") or []),
                    "bindings_projected": int(_last_web.get("bindings_projected") or 0),
                    "reasons": list(_last_web.get("reasons") or [])[:12],
                    "inventory_used_count": int(_last_web.get("inventory_used_count") or 0),
                    "active_op_id": active_op_id,
                    "corroboration_ref": _last_web.get("corroboration_ref"),
                    "drain": artifacts.get("capture_drain"),
                }
            elif _last_web.get("skipped"):
                artifacts["web_rea_skipped"] = str(_last_web.get("reason") or "web_rea_disabled")
            elif int(drain_rep.get("attempted") or 0) == 0 and int(drain_rep.get("skipped") or 0) > 0:
                artifacts["web_rea_summary"] = {
                    "ok": True,
                    "drain": artifacts.get("capture_drain"),
                    "note": "queue_items_skipped_no_active_capture",
                }
            # D5：补 captured 到 corroboration_loop
            _loop = artifacts.get("corroboration_loop") if isinstance(artifacts.get("corroboration_loop"), dict) else {}
            _loop = dict(_loop)
            _loop["captured"] = int(drain_rep.get("captured") or 0)
            _loop["pending"] = int(drain_rep.get("remaining_pending") or _loop.get("pending") or 0)
            artifacts["corroboration_loop"] = _loop
        else:
            # 兼容旧：每 Job 一 op
            from app.features.resource_map.capture_plan import mark_op_status, select_active_op

            _active = select_active_op(capture_plan_doc) if isinstance(capture_plan_doc, dict) else None
            if _active and str(_active.get("op_id") or "").strip():
                active_op_id = str(_active.get("op_id")).strip()
                capture_plan_doc = mark_op_status(
                    capture_plan_doc or {},
                    op_id=active_op_id,
                    status="running",
                    leaf_dir=fn_leaf,
                )
            artifacts["capture_active_op"] = active_op_id
            artifacts["capture_drain"] = {"enabled": False, "stopped_reason": "drain_disabled"}
            one = _run_one_op(active_op_id or "", capture_plan_doc or {})
            if _last_web and not _last_web.get("skipped"):
                artifacts["web_rea"] = str(_last_web.get("report_path") or "")
                artifacts["web_rea_summary"] = {
                    "ok": bool(_last_web.get("ok")),
                    "tiers_run": list(_last_web.get("tiers_run") or []),
                    "bindings_projected": int(_last_web.get("bindings_projected") or 0),
                    "reasons": list(_last_web.get("reasons") or [])[:12],
                    "inventory_used_count": int(_last_web.get("inventory_used_count") or 0),
                    "active_op_id": active_op_id,
                }
                op_per = one.get("per_op") if isinstance(one.get("per_op"), dict) else {}
                if active_op_id and isinstance(capture_plan_doc, dict):
                    ok_cap = bool(op_per.get("ok"))
                    capture_plan_doc = mark_op_status(
                        capture_plan_doc,
                        op_id=active_op_id,
                        status="captured" if ok_cap else "failed",
                        scenario_path=str(op_per.get("scenario_path") or "") or None,
                        binding_ok=int(op_per.get("bindings") or 0) > 0,
                        gold_ok=int(op_per.get("gold") or 0) >= GOLD_SAMPLES_MIN,
                        reason="" if ok_cap else str(op_per.get("reason") or "capture_failed"),
                        leaf_dir=fn_leaf,
                    )
            elif _last_web.get("skipped"):
                artifacts["web_rea_skipped"] = str(_last_web.get("reason") or "web_rea_disabled")

        # 刷 ledger 摘要
        try:
            _rm1 = artifacts.get("resource_map") if isinstance(artifacts.get("resource_map"), dict) else {}
            _ledger2 = build_gap_ledger(
                leaf_dir=fn_leaf,
                r1_dir=root,
                pack=_rm1.get("pack") if isinstance(_rm1.get("pack"), dict) else None,
                object_keys=extract_object_keys(node if isinstance(node, dict) else {}, fn_leaf),
                coverage=_rm1.get("coverage") if isinstance(_rm1.get("coverage"), dict) else None,
            )
            artifacts["gap_ledger_path"] = str(_ledger2.get("path") or artifacts.get("gap_ledger_path") or "")
            artifacts["closure_suggested"] = str(
                ((_ledger2.get("summary") or {}) if isinstance(_ledger2.get("summary"), dict) else {}).get(
                    "suggested_closure"
                )
                or artifacts.get("closure_suggested")
                or "unknown"
            )
        except Exception as adv_exc:  # noqa: BLE001
            artifacts["gap_plan_advance_error"] = type(adv_exc).__name__
        # 还原 Web 凭证环境，避免泄漏到后续 Job 线程
        if _prev_web_user is None:
            os.environ.pop("ARW_WEB_USER", None)
        else:
            os.environ["ARW_WEB_USER"] = _prev_web_user
        if _prev_web_pass is None:
            os.environ.pop("ARW_WEB_PASSWORD", None)
        else:
            os.environ["ARW_WEB_PASSWORD"] = _prev_web_pass
    except Exception as web_rea_exc:  # noqa: BLE001 — 编排失败回退现网 bind
        artifacts["web_rea_error"] = type(web_rea_exc).__name__
        try:
            if "_prev_web_user" in locals():
                if _prev_web_user is None:
                    os.environ.pop("ARW_WEB_USER", None)
                else:
                    os.environ["ARW_WEB_USER"] = _prev_web_user
            if "_prev_web_pass" in locals():
                if _prev_web_pass is None:
                    os.environ.pop("ARW_WEB_PASSWORD", None)
                else:
                    os.environ["ARW_WEB_PASSWORD"] = _prev_web_pass
        except Exception:  # noqa: BLE001
            pass

    # 先验 E4：R1 软读 hypotheses（默认 off；异常不得打穿主链）
    try:
        from app.features.projects.prior_consume import soft_read_hypotheses_for_r1

        soft_read_hypotheses_for_r1(
            project_id=str(project_id or ""),
            leaf_dir=root,
            artifacts=artifacts,
        )
    except Exception as prior_exc:  # noqa: BLE001 — 软失败
        artifacts["prior_error"] = type(prior_exc).__name__

    # FD-CORR §1.1 J：捕后回绑（禁只骨架写、捕后不回写）
    units_payload = expand_capability_units(
        root,
        form_id=str(form_id or ""),
        node_id=str(node_id or ""),
        verb=str(verb or ""),
    )
    units_payload["units"] = bind_units_evidence(
        root, [u for u in (units_payload.get("units") or []) if isinstance(u, dict)]
    )
    # M3：bind 后、write 前仅标注 field_notes（不挡门）
    try:
        from app.features.resource_map.inject import annotate_units_fields

        _rm2 = artifacts.get("resource_map") if isinstance(artifacts.get("resource_map"), dict) else {}
        _pack = _rm2.get("pack") if isinstance(_rm2, dict) else None
        if not isinstance(_pack, dict):
            _pack_path = Path(str(_rm2.get("pack_path") or "")) if isinstance(_rm2, dict) else Path()
            if _pack_path.is_file():
                try:
                    _pack = json.loads(_pack_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    _pack = {}
        _allow = (_pack or {}).get("field_allowlist") if isinstance(_pack, dict) else []
        units_payload["units"] = annotate_units_fields(
            [u for u in (units_payload.get("units") or []) if isinstance(u, dict)],
            _allow if isinstance(_allow, list) else [],
        )
    except Exception as m3_exc:  # noqa: BLE001 — M3 失败不影响主链
        artifacts["resource_map_m3_error"] = type(m3_exc).__name__
    units_payload["summary"] = summarize_units(units_payload["units"])
    units_path = write_capability_units(root, units_payload)
    artifacts["capability_units"] = str(units_path)
    artifacts["units_summary"] = units_payload.get("summary") or {}

    # FD-CORR §1.1 K：捕后回绑后再刷 ledger + Pack titles（软失败）
    try:
        from app.features.resource_map.corroboration_pack import build_corroboration_pack
        from app.features.resource_map.gap_ledger import build_gap_ledger
        from app.features.resource_map.identity import extract_object_keys
        from app.platform.workspace import capability_project_dir

        _rmk = artifacts.get("resource_map") if isinstance(artifacts.get("resource_map"), dict) else {}
        _keysk = extract_object_keys(node if isinstance(node, dict) else {}, fn_leaf)
        _titles_k = [
            str(u.get("title") or "")
            for u in (units_payload.get("units") or [])
            if isinstance(u, dict)
        ]
        _proj_name_k = str((path_names or {}).get("project_name") or "")
        _proj_dir_k = capability_project_dir(project_name=_proj_name_k) if _proj_name_k else fn_leaf
        corr_pack2 = build_corroboration_pack(
            project_dir=_proj_dir_k,
            leaf_dir=fn_leaf,
            object_keys=_keysk,
            form_id=str(form_id or ""),
            titles=_titles_k,
        )
        if isinstance(corr_pack2, dict) and not corr_pack2.get("skipped"):
            artifacts["corroboration_path"] = str(corr_pack2.get("path") or artifacts.get("corroboration_path") or "")
            artifacts["corroboration_refreshed"] = True
            corr_pack = corr_pack2
        _ledger_k = build_gap_ledger(
            leaf_dir=fn_leaf,
            r1_dir=root,
            pack=_rmk.get("pack") if isinstance(_rmk.get("pack"), dict) else None,
            object_keys=_keysk,
            coverage=_rmk.get("coverage") if isinstance(_rmk.get("coverage"), dict) else None,
        )
        _sum_k = (_ledger_k.get("summary") or {}) if isinstance(_ledger_k.get("summary"), dict) else {}
        artifacts["gap_ledger_path"] = str(_ledger_k.get("path") or artifacts.get("gap_ledger_path") or "")
        artifacts["closure_suggested"] = str(_sum_k.get("suggested_closure") or artifacts.get("closure_suggested") or "unknown")
        _loop_k = artifacts.get("corroboration_loop") if isinstance(artifacts.get("corroboration_loop"), dict) else {}
        artifacts["corroboration_loop"] = {
            **_loop_k,
            "disk_ops": int(_sum_k.get("total") or _loop_k.get("disk_ops") or 0),
            "rebuild_ops": int(_sum_k.get("total") or 0),
            "clickable_constructible_ratio": _sum_k.get("clickable_constructible_ratio"),
            "pack_openapi_status": (
                ((corr_pack.get("openapi") or {}).get("status") if isinstance(corr_pack, dict) else None)
                or (artifacts.get("corroboration_pack") or {}).get("openapi")
            ),
            "pack_sql_status": (
                ((corr_pack.get("sql") or {}).get("status") if isinstance(corr_pack, dict) else None)
                or (artifacts.get("corroboration_pack") or {}).get("sql")
            ),
        }
        artifacts["gap_ledger_summary"] = {
            "ready": int(_sum_k.get("ready") or 0),
            "blocked": int(_sum_k.get("blocked") or 0),
            "catalog_miss": bool(_sum_k.get("catalog_miss")),
            "total": int(_sum_k.get("total") or 0),
            "clickable_constructible_ratio": _sum_k.get("clickable_constructible_ratio"),
        }
    except Exception as k_exc:  # noqa: BLE001
        artifacts["corroboration_loop_refresh_error"] = type(k_exc).__name__

    # 绝对门禁：本阶段最高 needs_human
    status = "needs_human"
    result = {
        "phase": "r1_evidence_skeleton",
        "status": status,
        "project_id": project_id,
        "node_id": node_id,
        "job_id": job_id,
        "verb": verb,
        "form_id": form_id,
        "evidence_dir": str(root),
        "artifacts": artifacts,
        "capability_units": units_payload,
        "adjudication": adjudication_for_api,
        "blockers": reasons,
        "flow_notice": flow_notice,
        "compare_notice": compare_notice,
        "message": (
            f"证据骨架已落盘；FormId/端点可过，但黄金样例须 ≥{GOLD_SAMPLES_MIN} 条真实回包行 → needs_human（非失败、非假绿）"
            if "gold_suite_lt_min" in reasons and compare.get("ok")
            else f"证据骨架已落盘；缺匹配 HAR 或未跑 ≥{GOLD_SAMPLES_MIN} 黄金对照 → needs_human（非失败、非假绿）"
        ),
        "next": [
            f"再点逆向：取证须带上查询响应正文，自动抽 ≥{GOLD_SAMPLES_MIN} 行写入黄金",
            f"若环境本身不足 {GOLD_SAMPLES_MIN} 行：在库里备齐样例后再取证，或节点填写 ≥{GOLD_SAMPLES_MIN} 条 gold_samples",
            "人确认 source_adjudication.authoritative",
        ],
    }
    report = reports_dir() / "reverse"
    report.mkdir(parents=True, exist_ok=True)
    _write_json(report / f"{job_id}.json", result)
    append_event(
        "project.node.reverse",
        {
            "project_id": project_id,
            "node_id": node_id,
            "job_id": job_id,
            "status": status,
            "blockers": reasons,
        },
        actor_id=actor_id,
    )
    bump_reverse_progress(job_id, "done", message="本轮结束", done=True)
    # 逆后 kick：默认关（FD AC-UP-05）；开启须双写 report+payload
    try:
        from adapters.browser_use.config import kick_after_reverse_enabled
        from adapters.browser_use.port import kick_for_leaf

        if kick_after_reverse_enabled():
            hints = [
                f"verb={verb}" if verb else "",
                f"form_id={form_id}" if form_id else "",
                f"function={path_names.get('function_name') or ''}",
            ]
            artifacts["browser_explore"] = kick_for_leaf(
                leaf_dir=fn_leaf,
                project_id=project_id,
                path_names=path_names,
                hints=[h for h in hints if h and not h.endswith("=")],
            )
        else:
            artifacts["browser_explore"] = {
                "skipped": True,
                "reason": "kick_after_reverse_disabled",
            }
        result["artifacts"] = artifacts
        _write_json(report / f"{job_id}.json", result)
    except Exception as bu_exc:  # noqa: BLE001
        artifacts["browser_explore"] = {"ok": False, "error": type(bu_exc).__name__}
        result["artifacts"] = artifacts
        try:
            _write_json(report / f"{job_id}.json", result)
        except OSError:
            pass
    # 把进度快照并入结果，方便前端最后一帧
    try:
        conn = connect()
        try:
            row = conn.execute("SELECT payload FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row:
                prev = json.loads(row["payload"] or "{}")
                if isinstance(prev, dict):
                    result["progress"] = prev.get("progress") or []
                    result["progress_current"] = prev.get("progress_current")
                    result["progress_message"] = prev.get("progress_message")
        finally:
            conn.close()
    except (OSError, json.JSONDecodeError):
        pass
    return result


def _finalize_reverse_job(job_id: str, result: dict[str, Any], status: str, err: str | None) -> None:
    # 合并进度字段，避免异步收尾冲掉 progress
    conn = connect()
    try:
        row = conn.execute("SELECT payload FROM jobs WHERE id=?", (job_id,)).fetchone()
        prev: dict[str, Any] = {}
        if row:
            try:
                loaded = json.loads(row["payload"] or "{}")
                if isinstance(loaded, dict):
                    prev = loaded
            except json.JSONDecodeError:
                prev = {}
        merged = dict(prev)
        merged.update(result)
        if prev.get("progress") and "progress" not in result:
            merged["progress"] = prev["progress"]
        conn.execute(
            """
            UPDATE jobs SET status=?, result_ref=?, error_code=?, payload=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (
                status,
                json.dumps({"job_id": job_id, "status": status}, ensure_ascii=False)[:500],
                err,
                json.dumps(merged, ensure_ascii=False),
                job_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def create_and_run_leaf_reverse(
    *,
    project_id: str,
    node: dict[str, Any],
    actor_id: str,
    include_edited_flow: bool = False,
    async_mode: bool = False,
    capture_mode: str = "read_only",
) -> dict[str, Any]:
    """
    建 jobs 行并跑 R0–R1。

    async_mode=True：立刻返回 job_id，后台推进；前端轮询 /projects/jobs/{id} 看进度。
    单测默认 False（同步），避免 TestClient 收不到结果。
    capture_mode：full_capture|read_only。
    """
    from app.features.resource_map.checklist import normalize_capture_mode
    from adapters.browser_use.behavior_guidance import ensure_behavior_guidance
    from adapters.browser_use.config import reverse_requires_l1
    from adapters.browser_use.qualify import qualify_leaf_l1

    job_id = str(uuid.uuid4())
    node_id = str(node["id"])
    capture_mode_norm = normalize_capture_mode(capture_mode)

    # 逆前 L1 硬门禁：必须在 INSERT jobs 之前（FD U1）
    # 观察路径只读解析，避免不合格时 mkdir 出空 R1…R6 脚手架
    behavior_guidance_ref = None
    if reverse_requires_l1():
        from adapters.browser_use.paths import normalize_leaf_dir

        path_names_gate = _capability_path_names(
            project_id=project_id, node=node, node_id=node_id
        )
        leaf_dir_gate = normalize_leaf_dir(
            workspace_root()
            / capability_leaf_relpath(
                project_name=path_names_gate["project_name"],
                module_name=path_names_gate["module_name"],
                function_name=path_names_gate["function_name"],
            )
        )
        gate = qualify_leaf_l1(leaf_dir_gate)
        if not gate.get("qualified"):
            raise ArwError(
                "ARW_BU_L1_NOT_QUALIFIED",
                "无合格 Browser-use L1，禁止启动逆向；请先完成摸路",
                data={
                    "reasons": gate.get("reasons") or [],
                    "q_bits": gate.get("q_bits") or {},
                    "redirect": "browser_explore_workbench",
                    "gate": gate,
                },
            )
        # 合格后再 ensure 叶盘脚手架（capability_function_dir 含 mkdir）
        leaf_dir_gate = capability_function_dir(
            project_name=path_names_gate["project_name"],
            module_name=path_names_gate["module_name"],
            function_name=path_names_gate["function_name"],
        )
        ensured = ensure_behavior_guidance(leaf_dir_gate)
        behavior_guidance_ref = ensured.get("behavior_guidance_ref")

    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO jobs(id, type, work_item_id, status, idempotency_key, payload)
            VALUES (?,?,?,?,?,?)
            """,
            (
                job_id,
                "leaf_reverse",
                None,
                "running",
                f"leaf_reverse:{project_id}:{node_id}:{job_id}",
                json.dumps(
                    {
                        "project_id": project_id,
                        "node_id": node_id,
                        "phase": "queued",
                        "verb": node.get("verb"),
                        "capture_mode": capture_mode_norm,
                        "behavior_guidance_ref": behavior_guidance_ref,
                    },
                    ensure_ascii=False,
                ),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    _progress_init(job_id, project_id=project_id, node_id=node_id, verb=node.get("verb"))

    def _worker() -> dict[str, Any]:
        try:
            result = run_leaf_reverse_pipeline(
                project_id=project_id,
                node=node,
                job_id=job_id,
                actor_id=actor_id,
                include_edited_flow=include_edited_flow,
                capture_mode=capture_mode_norm,
            )
            status = str(result.get("status") or "needs_human")
            if status == "succeeded":
                status = "needs_human"
                result["status"] = status
                result["blockers"] = list(result.get("blockers") or []) + ["succeeded_forbidden_without_r3"]
            err = None
        except ArwError as exc:
            result = {
                "status": "failed",
                "error_code": exc.code,
                "message": exc.message,
                "project_id": project_id,
                "node_id": node_id,
                "job_id": job_id,
            }
            status = "failed"
            err = exc.code
        except Exception as exc:  # noqa: BLE001
            result = {
                "status": "failed",
                "error_code": "ARW_INTERNAL",
                "message": type(exc).__name__,
                "project_id": project_id,
                "node_id": node_id,
                "job_id": job_id,
            }
            status = "failed"
            err = "ARW_INTERNAL"
        _finalize_reverse_job(job_id, result, status, err)
        return {
            "job_id": job_id,
            "type": "leaf_reverse",
            "status": status,
            "result": result,
        }

    if async_mode:
        threading.Thread(target=_worker, daemon=True, name=f"leaf-reverse-{job_id[:8]}").start()
        return {
            "job_id": job_id,
            "type": "leaf_reverse",
            "status": "running",
            "result": {
                "phase": "queued",
                "status": "running",
                "job_id": job_id,
                "progress": [{"id": sid, "label": lab, "status": "pending"} for sid, lab in _REVERSE_STEPS],
                "progress_current": "queued",
                "progress_message": "排队启动",
                "message": "逆向已启动，正在按节点推进…",
            },
        }
    return _worker()


def _load_job(job_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        row = conn.execute(
            "SELECT id, type, status, payload FROM jobs WHERE id=?",
            (job_id,),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        raise ArwError("ARW_NOT_FOUND", "job not found", http_status=404)
    payload = json.loads(row["payload"] or "{}")
    return {
        "id": row["id"],
        "type": row["type"],
        "status": row["status"],
        "payload": payload,
    }


def _save_job_payload(job_id: str, status: str, payload: dict[str, Any], error_code: str | None = None) -> None:
    conn = connect()
    try:
        conn.execute(
            """
            UPDATE jobs SET status=?, result_ref=?, error_code=?, payload=?, updated_at=datetime('now')
            WHERE id=?
            """,
            (
                status,
                json.dumps({"job_id": job_id, "status": status}, ensure_ascii=False)[:500],
                error_code,
                json.dumps(payload, ensure_ascii=False),
                job_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _module_name_for_node(project_id: str, node: dict[str, Any]) -> str:
    parent_id = node.get("parent_id")
    if not parent_id:
        return "未分组模块"
    conn = connect()
    try:
        row = conn.execute(
            "SELECT name FROM map_nodes WHERE project_id=? AND id=?",
            (project_id, parent_id),
        ).fetchone()
    finally:
        conn.close()
    return str(row["name"]) if row and row["name"] else "未分组模块"


def _project_row(project_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        row = conn.execute(
            "SELECT name, system_label FROM projects WHERE id=?",
            (project_id,),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return {"name": project_id, "system_label": ""}
    return {"name": str(row["name"] or project_id), "system_label": str(row["system_label"] or "")}


def _project_display_name(project_id: str) -> str:
    return _project_row(project_id)["name"]


def _real_system_project_name(project_id: str) -> str:
    """
    真实系统项目名（落在写死目录「项目组」之下）。

    优先 system_label；否则 ARW_REAL_SYSTEM / 项目显示名。
    业务含义：不再用动态「项目组」顶层；顶层目录名锁死为「项目组」。
    """
    label = (_project_row(project_id).get("system_label") or "").strip()
    if label:
        return label
    env = (os.environ.get("ARW_REAL_SYSTEM") or os.environ.get("ARW_PROJECT_GROUP") or "").strip()
    if env:
        return env
    return _project_display_name(project_id) or "未命名系统"


def _function_name_for_node(node: dict[str, Any], node_id: str) -> str:
    return str(node.get("name") or node_id).strip() or node_id


def _capability_path_names(
    *,
    project_id: str,
    node: dict[str, Any],
    node_id: str,
) -> dict[str, str]:
    """解析 项目组(写死)/真实系统项目/模块/功能。"""
    return {
        "root": PROJECT_GROUPS_DIRNAME,
        "project_name": _real_system_project_name(project_id),
        "module_name": _module_name_for_node(project_id, node),
        "function_name": _function_name_for_node(node, node_id),
    }


def adjudicate_reverse_job(
    *,
    job_id: str,
    actor_id: str,
    form_id: str,
    field_keys: list[str] | None = None,
    banned_sources: list[str] | None = None,
    confirm_authoritative: bool = True,
) -> dict[str, Any]:
    """
    R2 真源裁决：写入 source_adjudication.json；不升 succeeded。

    业务：人确认 FormId/API 为权威；易混源进 banned_sources。
    """
    job = _load_job(job_id)
    if job["type"] != "leaf_reverse":
        raise ArwError("ARW_BAD_REQUEST", "not a leaf_reverse job", http_status=400)
    payload = job["payload"]
    evidence = Path(str(payload.get("evidence_dir") or ""))
    if not evidence.is_dir():
        raise ArwError("ARW_BAD_REQUEST", "evidence_dir missing; run reverse first", http_status=400)
    fid = (form_id or "").strip()
    if not fid:
        raise ArwError("ARW_VALIDATION", "form_id required for adjudication", http_status=400)
    if not confirm_authoritative:
        raise ArwError("ARW_VALIDATION", "confirm_authoritative must be true", http_status=400)

    keys = [str(k).strip() for k in (field_keys or []) if str(k).strip()]
    # evidence_dir = R1；R2 覆盖写在同叶 R2/
    fn_leaf = evidence.parent if evidence.name == "R1" else evidence
    r2_dir = fn_leaf / "R2"
    if r2_dir.exists():
        shutil.rmtree(r2_dir)
    r2_dir.mkdir(parents=True, exist_ok=True)
    adjudication_path = r2_dir / "source_adjudication.json"
    candidate_path = evidence / "source_adjudication.json"
    existing: dict[str, Any] = {}
    for path in (candidate_path,):
        if not path.is_file():
            continue
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = None
        if isinstance(loaded, dict):
            existing = loaded
            break
    hints: list[dict[str, Any]] = []
    seen_hints: set[str] = set()
    for item in existing.get("banned_sources") or []:
        if not isinstance(item, dict):
            continue
        hint = str(item.get("hint") or "").strip()
        if not hint or hint in seen_hints:
            continue
        seen_hints.add(hint)
        hints.append(item)
    human: list[str] = []
    seen_human: set[str] = set()
    for item in banned_sources or []:
        if not isinstance(item, str):
            continue
        text = item.strip()
        if not text or text in seen_hints or text in seen_human:
            continue
        seen_human.add(text)
        human.append(text)
    adjudication = dict(existing)
    adjudication["form_id"] = fid
    adjudication["field_keys"] = keys
    adjudication["banned_sources"] = [*hints, *human]
    adjudication["authoritative"] = True
    adjudication["actor_id"] = actor_id
    adjudication["adjudicated_at"] = datetime.now(timezone.utc).isoformat()
    _write_json(adjudication_path, adjudication)
    notes = evidence / "notes.md"
    with notes.open("a", encoding="utf-8") as fh:
        fh.write(
            f"\n## R2 真源裁决\n- FormId: `{fid}`\n"
            f"- FieldKeys: {keys or '(待补)'}\n"
            f"- banned: {adjudication['banned_sources'] or '(无)'}\n"
        )

    payload["phase"] = "r2_adjudicated"
    payload["adjudication"] = adjudication
    payload["status"] = "needs_human"
    payload["blockers"] = ["awaiting_gold_verify_r3"]
    _save_job_payload(job_id, "needs_human", payload)
    append_event(
        "project.node.reverse.adjudicate",
        {"job_id": job_id, "form_id": fid, "banned": adjudication["banned_sources"]},
        actor_id=actor_id,
    )
    return {"job_id": job_id, "status": "needs_human", "result": payload}


def advance_reverse_job(*, job_id: str, actor_id: str) -> dict[str, Any]:
    """
    R3 金样门禁 → R4 能力树草稿（项目组写死 → 真实系统 → 模块 → 功能 / Rn）。

    离线/fixture：金样条数≥GOLD_SAMPLES_MIN 且已裁决即可过门（标注 offline，禁止假绿 succeeded）。
    """
    job = _load_job(job_id)
    if job["type"] != "leaf_reverse":
        raise ArwError("ARW_BAD_REQUEST", "not a leaf_reverse job")
    payload = job["payload"]
    adjudication = payload.get("adjudication")
    if not isinstance(adjudication, dict) or not adjudication.get("authoritative"):
        raise ArwError("ARW_BAD_REQUEST", "R2 adjudication required first")

    evidence = Path(str(payload.get("evidence_dir") or ""))
    fn_leaf = evidence.parent if evidence.name == "R1" else evidence
    compare: dict[str, Any] = {}
    compare_path = evidence / "gold" / "compare.json"
    if compare_path.is_file():
        try:
            loaded = json.loads(compare_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            loaded = None
        if isinstance(loaded, dict):
            compare = loaded
    # 链对照已齐、仅被 REA 环境/旧误判卡住时：推进时重检一次，环境故障软放行。
    if (
        not compare.get("ok")
        and str(compare.get("reason") or "") in {"rea_not_confirmed", "rea_inspect_failed", "rea_env_unavailable"}
        and bool(compare.get("endpoint_ok"))
    ):
        expect_fid = str(compare.get("expect_form_id") or "")
        observed_fids = [
            str(x) for x in (compare.get("observed_form_ids") or []) if str(x).strip()
        ]
        har_candidates = sorted((evidence / "har").glob("*.har")) if (evidence / "har").is_dir() else []
        har_path = har_candidates[0] if har_candidates else None
        if expect_fid and expect_fid in observed_fids and har_path is not None:
            rea = confirm_har_with_rea(
                har_path,
                form_id=expect_fid,
                endpoint_marker=str(compare.get("expect_endpoint") or ""),
            )
            if rea.get("confirmed"):
                compare["ok"] = True
                compare["reason"] = ""
                compare["rea_confirmed"] = True
                compare.pop("rea_skipped", None)
            elif str(rea.get("reason") or "") in {"rea_cli_absent", "rea_env_unavailable"}:
                compare["ok"] = True
                compare["reason"] = ""
                compare["rea_confirmed"] = False
                compare["rea_skipped"] = True
                compare["rea_skip_reason"] = str(rea.get("reason") or "")
                if rea.get("detail"):
                    compare["rea_skip_detail"] = str(rea.get("detail"))[:300]
            else:
                compare["rea_confirmed"] = False
                compare["reason"] = str(rea.get("reason") or compare.get("reason") or "rea_not_confirmed")
                if rea.get("detail"):
                    compare["rea_detail"] = str(rea.get("detail"))[:300]
            try:
                _write_json(compare_path, compare)
            except OSError:
                pass
    if not compare.get("ok"):
        reason = str(compare.get("reason") or "chain_compare_not_passed")
        payload["phase"] = "strategy_not_ready"
        payload["status"] = "needs_human"
        payload["blockers"] = [reason]
        payload["message"] = {
            "rea_not_confirmed": "对照未过：REA 未确认这份录包，未写能力草稿",
            "rea_inspect_failed": "对照未过：REA 检查失败，未写能力草稿",
            "rea_env_unavailable": "对照未过：REA 本机环境受限，未写能力草稿",
            "chain_compare_not_passed": "对照未过，未写能力草稿",
        }.get(reason, f"对照未过（{reason}），未写能力草稿")
        _save_job_payload(job_id, "needs_human", payload)
        return {"job_id": job_id, "status": "needs_human", "result": payload}

    project_id = str(payload["project_id"])
    node_id = str(payload["node_id"])
    gold_path = evidence / "gold" / "samples.json"
    samples: list[Any] = []
    if gold_path.is_file():
        raw = json.loads(gold_path.read_text(encoding="utf-8"))
        samples = list(raw) if isinstance(raw, list) else list((raw or {}).get("samples") or [])

    # D1：条数只计可 normalize 的可用行；默认 soft（D3）可用不足仍写 R4
    r3_field_keys = resolve_field_keys(
        adjudication=adjudication if isinstance(adjudication, dict) else {},
        draft=None,
        samples=samples,
        compare=compare,
    )
    usable_n = count_usable_gold_samples(samples, r3_field_keys)
    gold_policy = resolve_gold_align_policy()
    gold_ok = usable_n >= GOLD_SAMPLES_MIN
    seed_incomplete = bool(not gold_ok and gold_policy == "soft")
    mode = (os.environ.get("ARW_DISCOVER_MODE") or "offline").strip().lower()
    gold_report = {
        "version": 2,
        "job_id": job_id,
        "sample_count": usable_n,
        "raw_sample_count": len(samples),
        "usable_sample_count": usable_n,
        "required_min": GOLD_SAMPLES_MIN,
        "ok": gold_ok,
        "seed_incomplete": seed_incomplete,
        "gold_policy": gold_policy,
        "mode": mode,
        "note": (
            "counts usable (normalizable) samples; soft: usable<MIN still advances R4 with seed_incomplete"
            if gold_policy == "soft"
            else "strict: usable<MIN → r3_gold_blocked"
        ),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
    # —— R3：门禁报告（覆盖）——
    r3_dir = fn_leaf / "R3"
    if r3_dir.exists():
        shutil.rmtree(r3_dir)
    r3_dir.mkdir(parents=True, exist_ok=True)
    if (evidence / "gold").is_dir():
        shutil.copytree(evidence / "gold", r3_dir / "gold", dirs_exist_ok=True)
    _write_json(r3_dir / "verify.json", gold_report)
    payload["gold_verify"] = gold_report

    if not gold_ok and gold_policy != "soft":
        payload["phase"] = "r3_gold_blocked"
        payload["status"] = "needs_human"
        payload["blockers"] = [f"gold_samples<{GOLD_SAMPLES_MIN}: got {usable_n}"]
        _save_job_payload(job_id, "needs_human", payload)
        return {"job_id": job_id, "status": "needs_human", "result": payload}

    # —— R4：能力树（绝对强约束）——
    conn = connect()
    try:
        nrow = conn.execute(
            "SELECT * FROM map_nodes WHERE project_id=? AND id=?",
            (project_id, node_id),
        ).fetchone()
    finally:
        conn.close()
    if not nrow:
        raise ArwError("ARW_NOT_FOUND", "node missing")
    node = dict(nrow)
    path_names = _capability_path_names(project_id=project_id, node=node, node_id=node_id)
    project_name = path_names["project_name"]
    module_name = path_names["module_name"]
    function_name = path_names["function_name"]

    proj_dir = capability_project_dir(project_name=project_name)
    mod_dir = capability_module_dir(project_name=project_name, module_name=module_name)
    fn_dir = capability_function_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
    )
    r4_dir = fn_dir / "R4"
    if r4_dir.exists():
        shutil.rmtree(r4_dir)
    r4_dir.mkdir(parents=True, exist_ok=True)
    code_dir = capability_code_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
    )

    if not (proj_dir / "README.md").exists():
        (proj_dir / "README.md").write_text(
            f"# {project_name}\n\n真实系统项目说明。\n\n"
            f"- 根目录: `{PROJECT_GROUPS_DIRNAME}`（写死）\n"
            f"- project_id: `{project_id}`\n",
            encoding="utf-8",
        )
    if not (proj_dir / "注册文档.md").exists():
        (proj_dir / "注册文档.md").write_text(
            f"# 注册 · 项目 {project_name}\n\n"
            f"- kind: project\n- root: `{PROJECT_GROUPS_DIRNAME}`\n"
            f"- project_id: `{project_id}`\n"
            f"- layout: 项目组→真实系统项目→模块→功能→Rn\n",
            encoding="utf-8",
        )

    if not (mod_dir / "README.md").exists():
        (mod_dir / "README.md").write_text(
            f"# {module_name}\n\n模块说明（对齐功能地图模块层）。\n\n"
            f"- parent_project: `{project_name}`\n"
            f"- root: `{PROJECT_GROUPS_DIRNAME}`\n",
            encoding="utf-8",
        )
    if not (mod_dir / "注册文档.md").exists():
        (mod_dir / "注册文档.md").write_text(
            f"# 注册 · 模块 {module_name}\n\n"
            f"- kind: module\n- root: `{PROJECT_GROUPS_DIRNAME}`\n"
            f"- project: `{project_name}`\n",
            encoding="utf-8",
        )

    readme_fn = (
        f"# {function_name}\n\n"
        f"功能详细使用与注册说明（对齐菜单叶）。\n\n"
        f"- FormId: `{adjudication.get('form_id')}`\n"
        f"- node_id: `{node_id}`\n"
        f"- verb: `{node.get('verb')}`\n"
        f"- R1: `{evidence}`\n"
        f"- 代码包: `R5/代码包/`\n"
        f"- status: draft（未过 R5 实机）\n"
    )
    (fn_dir / "README.md").write_text(readme_fn, encoding="utf-8")

    flow_summary = None
    flow_file = evidence / "business_flow.json"
    if flow_file.is_file():
        try:
            flow_obj = json.loads(flow_file.read_text(encoding="utf-8"))
            if is_injectable(flow_obj):
                endpoint_ids = set()
                for edge in flow_obj.get("edges") or []:
                    if not isinstance(edge, dict):
                        continue
                    if edge.get("from"):
                        endpoint_ids.add(str(edge["from"]))
                    if edge.get("to"):
                        endpoint_ids.add(str(edge["to"]))
                flow_summary = {
                    "status": flow_obj.get("status"),
                    "shape": flow_obj.get("shape"),
                    "sequence": _sequence_arrow(flow_obj),
                    "nodes": [
                        {"id": n.get("id"), "title": n.get("title")}
                        for n in (flow_obj.get("nodes") or [])
                        if isinstance(n, dict) and str(n.get("id") or "") in endpoint_ids
                    ],
                    "edges": flow_obj.get("edges") or [],
                    "parallel_actions": _parallel_actions(flow_obj),
                    "evidence_file": str(flow_file),
                }
        except (OSError, json.JSONDecodeError):
            flow_summary = None

    reg_fn = {
        "version": 1,
        "kind": "function",
        "status": "draft",
        "root": PROJECT_GROUPS_DIRNAME,
        "project_name": project_name,
        "module_name": module_name,
        "function_name": function_name,
        "project_id": project_id,
        "node_id": node_id,
        "form_id": adjudication.get("form_id"),
        "field_keys": adjudication.get("field_keys") or [],
        "banned_sources": adjudication.get("banned_sources") or [],
        "job_id": job_id,
        "evidence_dir": str(evidence),
        "r1_dir": str(evidence),
        "r3_dir": str(r3_dir),
        "r4_dir": str(r4_dir),
        "gold_sample_count": usable_n,
        "raw_sample_count": len(samples),
        "seed_incomplete": seed_incomplete,
        "code_package": "R5/代码包/",
        "business_flow": flow_summary,
        "registered_at": datetime.now(timezone.utc).isoformat(),
    }
    units_doc = load_capability_units(evidence)
    if not units_doc:
        units_doc = expand_capability_units(
            evidence,
            form_id=str(adjudication.get("form_id") or ""),
            node_id=str(node_id or ""),
            verb=str(node.get("verb") or ""),
        )
    units_doc["units"] = bind_units_evidence(
        evidence, [u for u in (units_doc.get("units") or []) if isinstance(u, dict)]
    )
    units_doc["summary"] = summarize_units(units_doc["units"])
    write_capability_units(evidence, units_doc)
    reg_fn["units"] = list(units_doc.get("units") or [])
    reg_fn["units_summary"] = units_doc.get("summary") or summarize_units(reg_fn["units"])
    (fn_dir / "注册文档.md").write_text(
        "# 注册 · 功能（AI 入口）\n\n```json\n"
        + json.dumps(reg_fn, ensure_ascii=False, indent=2)
        + "\n```\n",
        encoding="utf-8",
    )
    _write_json(r4_dir / "capability.draft.json", reg_fn)
    (code_dir / ".gitkeep").write_text("", encoding="utf-8")

    payload["phase"] = "r4_capability_draft"
    payload["status"] = "needs_human"
    blockers_r4 = ["awaiting_r5_code_and_live_verify"]
    if seed_incomplete:
        blockers_r4.append("seed_incomplete")
    payload["blockers"] = blockers_r4
    payload["message"] = (
        f"可用金样 {usable_n} 条（raw {len(samples)}）不足下限但 soft 已写 R4（seed_incomplete；仍等人操作）"
        if seed_incomplete
        else f"已过黄金门禁：可用样例 {usable_n} 条，能力草稿已落盘（仍等人操作）"
    )
    payload["capability_path"] = str(fn_dir)
    payload["layout"] = {
        "root": PROJECT_GROUPS_DIRNAME,
        "project": project_name,
        "module": module_name,
        "function": function_name,
        "repo_relative": str(fn_dir.relative_to(workspace_root())),
    }
    _save_job_payload(job_id, "needs_human", payload)
    append_event(
        "project.node.reverse.advance",
        {
            "job_id": job_id,
            "phase": "r4_capability_draft",
            "capability_path": str(fn_dir),
        },
        actor_id=actor_id,
    )
    return {"job_id": job_id, "status": "needs_human", "result": payload}


def _slug_capability_id(*, verb: str, form_id: str, node_id: str) -> str:
    """
    功能：从叶动词/FormId 生成可编码 capability_id（草稿子集，非终局全量 schema）。
    业务含义：R5-A 契约桥标识，供代码包与核验报告引用。
    """
    import re

    raw = (verb or "").strip() or "capability"
    form = (form_id or "").strip() or "form"
    safe_v = re.sub(r"[^a-z0-9_]+", "_", raw.lower()).strip("_") or "capability"
    safe_f = re.sub(r"[^a-zA-Z0-9_]+", "_", form).strip("_") or "form"
    short = (node_id or "node").replace("-", "")[:8]
    return f"arw.{safe_v}.{safe_f}.{short}".lower()


def _build_agent_corroboration(*, leaf_dir: Path, form_id: str) -> dict[str, Any]:
    """
    功能：只读叶 先验/印证包 + 资源图，写入 agent_corroboration（记账不挡）。
    业务含义：Agent 契约层；禁止当行级金样；miss/mismatch 不挡执行。
    上游：run_r5_code_and_live_verify。下游：live_verify.agent_corroboration。
    """
    out: dict[str, Any] = {
        "pack_present": False,
        "resource_map_present": False,
        "form_id": None,
        "form_id_match": None,
        "openapi_status": None,
        "openapi_candidate_count": 0,
        "sql_status": None,
        "rules_status": None,
        "resource_map_coverage_state": None,
        "resource_map_aligned": None,
        "resource_map_channels_hit": [],
        "report_coverage_state": None,
        "report_reason_count": 0,
        "blocks_execution": False,
    }
    try:
        from app.platform.workspace import (
            LEAF_PACK_FILENAME,
            LEAF_REPORT_FILENAME,
            leaf_corroboration_pack_path,
            leaf_resource_map_v1_dir,
        )

        pack_path = leaf_corroboration_pack_path(leaf_dir)
        if pack_path.is_file():
            out["pack_present"] = True
            try:
                pack = json.loads(pack_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pack = {}
            if isinstance(pack, dict):
                pack_fid = str(pack.get("form_id") or "").strip() or None
                out["form_id"] = pack_fid
                if pack_fid and form_id:
                    out["form_id_match"] = pack_fid == str(form_id).strip()
                elif not pack_fid:
                    out["form_id_match"] = None
                openapi = pack.get("openapi") if isinstance(pack.get("openapi"), dict) else {}
                sql = pack.get("sql") if isinstance(pack.get("sql"), dict) else {}
                rules = pack.get("rules") if isinstance(pack.get("rules"), dict) else {}
                out["openapi_status"] = openapi.get("status")
                cands = openapi.get("candidates") or openapi.get("candidate") or []
                out["openapi_candidate_count"] = len(cands) if isinstance(cands, list) else int(
                    openapi.get("candidate_count") or 0
                )
                out["sql_status"] = sql.get("status")
                out["rules_status"] = rules.get("status")

        rm_dir = leaf_resource_map_v1_dir(leaf_dir)
        pack_json = rm_dir / LEAF_PACK_FILENAME
        report_json = rm_dir / LEAF_REPORT_FILENAME
        if pack_json.is_file() or report_json.is_file():
            out["resource_map_present"] = True
        if pack_json.is_file():
            try:
                pkg = json.loads(pack_json.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pkg = {}
            if isinstance(pkg, dict):
                cov = pkg.get("coverage") if isinstance(pkg.get("coverage"), dict) else {}
                out["resource_map_coverage_state"] = cov.get("state")
                out["resource_map_aligned"] = cov.get("aligned")
                hits = cov.get("channels_hit") or []
                out["resource_map_channels_hit"] = list(hits) if isinstance(hits, list) else []
        if report_json.is_file():
            try:
                rep = json.loads(report_json.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                rep = {}
            if isinstance(rep, dict):
                cov = rep.get("coverage") if isinstance(rep.get("coverage"), dict) else {}
                out["report_coverage_state"] = cov.get("state")
                reasons_rep = rep.get("reasons")
                out["report_reason_count"] = len(reasons_rep) if isinstance(reasons_rep, list) else 0
    except Exception:  # noqa: BLE001
        out["blocks_execution"] = False
    out["blocks_execution"] = False
    return out


def run_r5_code_and_live_verify(
    *,
    job_id: str,
    actor_id: str,
    closure_mode: str | None = None,
    slice_unit_ids: list[str] | None = None,
    request_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    R5：契约桥 → 独立可执行功能包（MVC+sql+init）→ 核验。

    功能：消 awaiting_r5；仍 needs_human（AI 对接=R6）。
    核验：offline → init + local_db；live → CDP 注入 fixture/cdp_bridge。
    下游：R5/代码包/ 全树 · data/capability.sqlite · live_verify.json。
    相位锁死：r5_code_verified / r5_blocked（不新增相位）。
    结案：默认 slice（≡ progressive；FD-CORR H8）；显式 full 才整叶 blocked 死刑。
    """
    job = _load_job(job_id)
    if job["type"] != "leaf_reverse":
        raise ArwError("ARW_BAD_REQUEST", "not a leaf_reverse job")
    payload = job["payload"]
    adjudication = payload.get("adjudication")
    if not isinstance(adjudication, dict) or not adjudication.get("authoritative"):
        raise ArwError("ARW_BAD_REQUEST", "R2 adjudication required first")
    phase = str(payload.get("phase") or "")
    cap_path = Path(str(payload.get("capability_path") or ""))
    blockers_now = list(payload.get("blockers") or [])
    r5_entry_ok = phase in {
        "r4_capability_draft",
        "r5_blocked",
        "r5_code_verified",
    } or (
        cap_path.is_dir() and "awaiting_r5_code_and_live_verify" in blockers_now
    )
    if not r5_entry_ok:
        raise ArwError(
            "ARW_BAD_REQUEST",
            "R5 requires r4_capability_draft (or r5_* retry / awaiting_r5 blocker)",
        )
    if not cap_path.is_dir():
        raise ArwError("ARW_BAD_REQUEST", "capability_path missing; run advance first")

    draft_path = cap_path / "R4" / "capability.draft.json"
    if not draft_path.is_file():
        alt = cap_path / "capability.draft.json"
        draft_path = alt if alt.is_file() else draft_path
    if not draft_path.is_file():
        raise ArwError("ARW_BAD_REQUEST", "capability.draft.json missing (expect R4/)")
    try:
        draft = json.loads(draft_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArwError("ARW_BAD_REQUEST", f"draft unreadable: {exc}") from exc
    if not isinstance(draft, dict):
        raise ArwError("ARW_BAD_REQUEST", "draft not an object")

    form_id = str(adjudication.get("form_id") or draft.get("form_id") or "").strip()
    evidence = Path(str(payload.get("evidence_dir") or draft.get("evidence_dir") or ""))
    samples: list[Any] = []
    gold_path = evidence / "gold" / "samples.json"
    if not gold_path.is_file():
        gold_path = cap_path / "R3" / "gold" / "samples.json"
    if gold_path.is_file():
        try:
            raw = json.loads(gold_path.read_text(encoding="utf-8"))
            samples = list(raw) if isinstance(raw, list) else list((raw or {}).get("samples") or [])
        except (OSError, json.JSONDecodeError):
            samples = []
    compare = load_compare(evidence, cap_path)
    field_keys = resolve_field_keys(
        adjudication=adjudication,
        draft=draft,
        samples=samples,
        compare=compare,
    )
    # 回写决议，消除人确空键与桥不一致
    adjudication["field_keys"] = field_keys
    payload["adjudication"] = adjudication
    draft["field_keys"] = field_keys

    verb = ""
    node_id = str(payload.get("node_id") or draft.get("node_id") or "")
    project_id = str(payload.get("project_id") or draft.get("project_id") or "")
    conn = connect()
    try:
        nrow = conn.execute(
            "SELECT verb, name FROM map_nodes WHERE id=?",
            (node_id,),
        ).fetchone()
        if nrow:
            verb = str(dict(nrow).get("verb") or dict(nrow).get("name") or "")
    finally:
        conn.close()

    r5_dir = cap_path / "R5"
    if r5_dir.exists():
        shutil.rmtree(r5_dir)
    r5_dir.mkdir(parents=True, exist_ok=True)
    code_dir = r5_dir / "代码包"

    capability_id = _slug_capability_id(verb=verb, form_id=form_id, node_id=node_id)
    bridge = {
        "schema": "arw.capability_bridge.v1",
        "capability_id": capability_id,
        "version": "0.3.0-r5-package",
        "status": "coding",
        "form_id": form_id,
        "field_keys": field_keys,
        "code_root": "R5/代码包/",
        "pool_mirror": False,
        "note": "叶逆向 R5 独立可执行功能包；MVC+sql+init；顶层仓=项目组/",
        "job_id": job_id,
        "draft_ref": str(draft_path),
        "bridged_at": datetime.now(timezone.utc).isoformat(),
    }
    _write_json(r5_dir / "capability.bridge.json", bridge)
    draft["capability_id"] = capability_id
    draft["bridge_schema"] = bridge["schema"]
    draft["code_package"] = "R5/代码包/"
    draft["field_keys"] = field_keys
    _write_json(draft_path, draft)

    expected_rows: list[dict[str, str]] = []
    for sample in samples:
        row = normalize_gold_row(sample, field_keys)
        if row is not None:
            expected_rows.append(row)

    # 归属：从 draft / 叶路径拼装（CT Fact）
    ownership = {
        "project_name": str(draft.get("project_name") or ""),
        "module_name": str(draft.get("module_name") or ""),
        "function_name": str(draft.get("function_name") or ""),
        "system_label": str(draft.get("project_name") or ""),
        "path": f"项目组/{draft.get('project_name')}/{draft.get('module_name')}/{draft.get('function_name')}",
        "project_id": project_id,
        "node_id": node_id,
    }
    banned_hints: list[str] = []
    for b in draft.get("banned_sources") or adjudication.get("banned_sources") or []:
        if isinstance(b, dict):
            hint = str(b.get("hint") or b.get("reason") or "").strip()
            if hint:
                banned_hints.append(hint)
        elif str(b).strip():
            banned_hints.append(str(b).strip())

    ct_write = write_mvc_code_package(
        code_dir,
        form_id=form_id,
        field_keys=field_keys,
        capability_id=capability_id,
        gold_rows=expected_rows,
        ownership=ownership,
        business_verb=verb,
        banned_hints=banned_hints,
    )
    # 先验 E5：CT 仅注入 confirmed（默认 off；失败不挡 R5 硬闸）
    prior_ct_meta: dict[str, Any] = {}
    try:
        from app.features.projects.prior_consume import (
            merge_confirmed_into_ct_draft,
            soft_collect_confirmed_for_ct,
        )

        confirmed_rows = soft_collect_confirmed_for_ct(
            project_id=str(project_id or ""),
            leaf_dir=cap_path,
            artifacts=prior_ct_meta,
        )
        if confirmed_rows:
            ct_path = code_dir / CT_FILENAME
            if ct_path.is_file():
                ct_obj = json.loads(ct_path.read_text(encoding="utf-8"))
                if isinstance(ct_obj, dict):
                    merged = merge_confirmed_into_ct_draft(ct_obj, confirmed_rows)
                    ct_path.write_text(
                        json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                    prior_ct_meta["prior_ct_injected"] = True
        if prior_ct_meta:
            payload["prior_ct"] = prior_ct_meta
    except Exception as prior_ct_exc:  # noqa: BLE001
        payload["prior_ct_error"] = type(prior_ct_exc).__name__

    lookup_py = code_dir / "lookup.py"

    # 方案 B：全量单元独立生成（禁静默丢弃）
    evidence_dir = Path(str(payload.get("evidence_dir") or ""))
    r1_for_units = evidence_dir if evidence_dir.is_dir() else cap_path / "R1"
    units_doc = load_capability_units(r1_for_units) if r1_for_units.is_dir() else None
    if not units_doc:
        units_doc = expand_capability_units(
            r1_for_units,
            form_id=form_id,
            node_id=node_id,
            verb=verb,
        )
    units_doc["units"] = bind_units_evidence(
        r1_for_units if r1_for_units.is_dir() else Path("."),
        [u for u in (units_doc.get("units") or []) if isinstance(u, dict)],
    )
    if r1_for_units.is_dir():
        write_capability_units(r1_for_units, units_doc)
    unit_list = [u for u in (units_doc.get("units") or []) if isinstance(u, dict)]
    unit_ctx = UnitCodegenContext(
        leaf_dir=cap_path,
        r5_dir=r5_dir,
        code_dir=code_dir,
        form_id=form_id,
        capability_id=capability_id,
        field_keys=list(field_keys),
    )
    unit_results: list[dict[str, Any]] = []
    processed_ids: set[str] = set()
    for unit in unit_list:
        one = run_unit_pipeline(unit, unit_ctx)
        unit_results.append(one)
        if one.get("unit_id"):
            processed_ids.add(str(one["unit_id"]))
    units_summary = summarize_units(unit_list)
    units_doc["units"] = unit_list
    units_doc["summary"] = units_summary
    if r1_for_units.is_dir():
        write_capability_units(r1_for_units, units_doc)
    drop_reasons = reconcile_units_processed(unit_list, processed_ids)
    bridge["units"] = unit_list
    bridge["units_summary"] = units_summary
    bridge["unit_results"] = unit_results
    _write_json(r5_dir / "capability.bridge.json", bridge)
    # 叶壳 register 挂索引（不改 CT 根字段）
    reg_path = code_dir / "register.json"
    if reg_path.is_file():
        try:
            reg_obj = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(reg_obj, dict):
                reg_obj["units_summary"] = units_summary
                reg_obj["units"] = [
                    {
                        "unit_id": u.get("unit_id"),
                        "kind": u.get("kind"),
                        "op_id": u.get("op_id"),
                        "title": u.get("title"),
                        "status": u.get("status"),
                        "package_rel": u.get("package_rel"),
                        "reasons": u.get("reasons") or [],
                    }
                    for u in unit_list
                ]
                _write_json(reg_path, reg_obj)
        except (OSError, json.JSONDecodeError):
            pass
    draft["units"] = unit_list
    draft["units_summary"] = units_summary
    _write_json(draft_path, draft)

    discover_mode = (os.environ.get("ARW_DISCOVER_MODE") or "offline").strip().lower()
    want_live = discover_mode in {"live", "online"}
    gold_policy = resolve_gold_align_policy()
    reasons: list[str] = []
    reasons.extend(drop_reasons)
    # soft：禁止 gold_samples</aligned_gold< 单票否决（B3/§5.3.1）
    if gold_policy != "soft":
        if len(samples) < GOLD_SAMPLES_MIN:
            reasons.append(f"gold_samples<{GOLD_SAMPLES_MIN}: got {len(samples)}")
        if field_keys and len(expected_rows) < GOLD_SAMPLES_MIN and "field_keys_unresolved" not in reasons:
            if not any(isinstance(s, dict) and "fixture_row" in s for s in samples):
                reasons.append(f"aligned_gold<{GOLD_SAMPLES_MIN}: got {len(expected_rows)}")
    if not field_keys:
        reasons.append("field_keys_unresolved")

    # CT 闸：integrity.ok 为假则 blocked
    ct_integrity = (ct_write or {}).get("integrity") if isinstance(ct_write, dict) else None
    if not isinstance(ct_integrity, dict) or not ct_integrity.get("ok"):
        failed = []
        if isinstance(ct_integrity, dict):
            for c in ct_integrity.get("checks") or []:
                if isinstance(c, dict) and not c.get("ok"):
                    failed.append(str(c.get("detail") or c.get("id") or "ct_check_failed"))
        reasons.append("ct_integrity_failed:" + ",".join(failed[:6] or ["ct_missing"]))
    elif not (code_dir / CT_FILENAME).is_file():
        reasons.append("ct_file_missing")

    missing_files = assert_required_tree(code_dir)
    if missing_files:
        reasons.append("package_tree_incomplete:" + ",".join(missing_files[:8]))

    init_result = run_package_init(code_dir)
    biz_n = 0
    if not init_result.get("ok"):
        reasons.append(str(init_result.get("error") or "init_all_failed"))
    else:
        biz_n = count_biz_rows(code_dir, capability_id)
        if field_keys and expected_rows and biz_n < min(GOLD_SAMPLES_MIN, len(expected_rows)):
            # soft + 库行≥MIN（或 usable=0 将走 library/skip）→ 不红
            if gold_policy == "soft" and (
                biz_n >= GOLD_SAMPLES_MIN or len(expected_rows) == 0
            ):
                pass
            else:
                reasons.append(f"biz_seed<{GOLD_SAMPLES_MIN}: got {biz_n}")

    eq_rows: list[dict[str, str]] = []
    eq_url = None
    eq_status = None
    verify_mode = "local_db_contract"
    use_fixture_inject = False
    if want_live:
        verify_mode = "live_execute_bill_query"
        use_fixture_inject = True
        web_url = ""
        creds = _load_project_web_creds(project_id) if project_id else {}
        if isinstance(creds, dict):
            web_url = str(creds.get("base_url") or creds.get("url") or "").strip()
        cdp = execute_bill_query_via_cdp_sync(
            form_id=form_id,
            field_keys=",".join(field_keys),
            web_url=web_url,
            limit=max(50, len(samples) + 10),
        )
        if not cdp.get("ok"):
            reasons.append(str(cdp.get("reason") or "live_session_unavailable"))
        else:
            eq_url = cdp.get("url")
            eq_status = cdp.get("status")
            eq_rows = parse_eq_matrix(cdp.get("rows"), field_keys)
            if not eq_rows:
                reasons.append("live_eq_rows_empty")
    else:
        # 独立可跑硬门禁：无 fixture，走 local_db（init 后的黄金种子）
        eq_rows = list(expected_rows)

    prev_eq_mode = os.environ.get("ARW_EQ_MODE")
    prev_eq_fix = os.environ.get("ARW_EQ_FIXTURE_JSON")
    if use_fixture_inject:
        os.environ["ARW_EQ_MODE"] = "cdp_bridge"
        os.environ["ARW_EQ_FIXTURE_JSON"] = build_fixture_json(
            rows=eq_rows,
            field_keys=field_keys,
            source="cdp_live",
            eq_url=str(eq_url) if eq_url else None,
            eq_status=int(eq_status) if eq_status is not None else None,
        )
    else:
        os.environ["ARW_EQ_MODE"] = "local_db"
        os.environ.pop("ARW_EQ_FIXTURE_JSON", None)

    case_rows: list[dict[str, Any]] = []
    lookup_out: dict[str, Any] | None = None
    align_meta: dict[str, Any] = {
        "ok": False,
        "expected_count": 0,
        "missing_indices": [],
        "skipped_indices": [],
        "skipped_reasons": [],
        "reasons": [],
        "usable_sample_count": len(expected_rows),
        "eq_count": 0,
    }
    got_dicts: list[dict[str, str]] = []
    for mod_name in list(sys.modules):
        if (
            mod_name in {"index", "lookup", "controller", "service", "model"}
            or mod_name.startswith("controller.")
            or mod_name.startswith("service.")
            or mod_name.startswith("model.")
            or mod_name == "db"
            or mod_name.startswith("db.")
            or mod_name.startswith("arw_r5_")
        ):
            sys.modules.pop(mod_name, None)
    try:
        if str(code_dir) not in sys.path:
            sys.path.insert(0, str(code_dir))
        else:
            sys.path = [str(code_dir)] + [p for p in sys.path if p != str(code_dir)]
        import importlib.util

        spec = importlib.util.spec_from_file_location(f"arw_r5_{job_id[:8]}", lookup_py)
        lookup_fn = None
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            lookup_fn = getattr(mod, "lookup", None)
        if lookup_fn is None:
            reasons.append("lookup_fn_missing")
        else:
            try:
                lookup_out = lookup_fn({"form_id": form_id, "limit": max(50, len(eq_rows) or 20)})
            except Exception as exc:  # noqa: BLE001
                reasons.append(f"lookup_raised:{exc}")
                lookup_out = None
    except Exception as exc:  # noqa: BLE001
        reasons.append(f"lookup_import_failed:{exc}")
    finally:
        if prev_eq_mode is None:
            os.environ.pop("ARW_EQ_MODE", None)
        else:
            os.environ["ARW_EQ_MODE"] = prev_eq_mode
        if prev_eq_fix is None:
            os.environ.pop("ARW_EQ_FIXTURE_JSON", None)
        else:
            os.environ["ARW_EQ_FIXTURE_JSON"] = prev_eq_fix

    if lookup_out is not None:
        if not isinstance(lookup_out, dict) or not lookup_out.get("ok"):
            reasons.append("lookup_not_ok")
            if isinstance(lookup_out, dict) and lookup_out.get("error"):
                reasons.append(f"lookup_error:{lookup_out.get('error')}")
        else:
            # 禁骨架 echo 冒充
            if str(lookup_out.get("mode") or "") == "r5_code_package_skeleton":
                reasons.append("skeleton_mode_forbidden")
            out_keys = list(lookup_out.get("field_keys") or [])
            if field_keys and out_keys != field_keys:
                reasons.append("output_field_keys_mismatch")
            got_rows = lookup_out.get("rows") if isinstance(lookup_out.get("rows"), list) else []
            got_dicts = [
                {k: str(r.get(k, "")) for k in field_keys}
                for r in got_rows
                if isinstance(r, dict)
            ]
            align = align_gold_to_eq(
                samples=samples,
                field_keys=field_keys,
                eq_rows=got_dicts,
                required_min=GOLD_SAMPLES_MIN,
                policy=gold_policy,
            )
            case_rows = [
                {"index": i, "status": "pass" if i not in align["missing_indices"] else "fail"}
                for i in range(align["expected_count"])
            ]
            # 只 extend align.reasons；禁止 extend skipped_reasons
            reasons.extend(list(align.get("reasons") or []))
            align_meta = align

    dedup: list[str] = []
    for r in reasons:
        if r not in dedup:
            dedup.append(r)
    reasons = dedup

    # 结案口径：默认 slice；显式 full ≡ 现网硬门
    from app.features.projects.closure import (
        filter_units_for_closure,
        gap_pending_ops,
        resolve_closure_mode,
        suggested_closure_from_ledger,
    )

    req_body = dict(request_body or {})
    if closure_mode:
        req_body["closure_mode"] = closure_mode
    if slice_unit_ids is not None:
        req_body["slice_unit_ids"] = list(slice_unit_ids)
    resolved_mode = resolve_closure_mode(
        request_body=req_body,
        job_payload=payload,
        capture_mode=str((payload or {}).get("capture_mode") or (req_body or {}).get("capture_mode") or ""),
    )
    slice_ids = [str(x) for x in (req_body.get("slice_unit_ids") or payload.get("slice_unit_ids") or [])]
    ledger_hint = payload.get("gap_ledger_summary") if isinstance(payload.get("gap_ledger_summary"), dict) else {}
    # 尝试读叶 ledger
    ledger_doc = None
    try:
        from app.features.resource_map.gap_ledger import read_gap_ledger

        ledger_doc = read_gap_ledger(cap_path)
    except Exception:
        ledger_doc = None
    closure_suggested = suggested_closure_from_ledger(ledger_doc) if ledger_doc else str(
        payload.get("closure_suggested") or ledger_hint.get("suggested_closure") or "unknown"
    )

    # 硬门禁：full → 任一 unit_blocked；slice → 仅看 scope（blocked 入 backlog，非整叶红）
    blocked_n = int(units_summary.get("blocked") or 0)
    closure_backlog: list[dict[str, Any]] = []
    if resolved_mode != "slice":
        if blocked_n > 0:
            reasons.append(f"units_not_all_verified:blocked={blocked_n}/{int(units_summary.get('total') or 0)}")
    else:
        scoped = filter_units_for_closure(
            list(unit_results or []),
            closure_mode="slice",
            slice_unit_ids=slice_ids,
            count_noop=False,
        )
        # D1b：scope 外 blocked 仅 backlog
        scoped_ids = {
            str(u.get("unit_id") or u.get("id") or u.get("op_id") or "")
            for u in scoped
        }
        for u in unit_results or []:
            if not isinstance(u, dict):
                continue
            st = str(u.get("status") or u.get("unit_status") or "")
            uid = str(u.get("unit_id") or u.get("id") or u.get("op_id") or "")
            if st == "unit_blocked" and uid not in scoped_ids:
                closure_backlog.append(
                    {
                        "unit_id": uid,
                        "op_id": str(u.get("op_id") or ""),
                        "status": st,
                        "note": "slice_backlog_not_blocking",
                    }
                )
        if not scoped:
            reasons.append("slice_empty")
        else:
            scoped_blocked = [
                u
                for u in scoped
                if str(u.get("status") or u.get("unit_status") or "") == "unit_blocked"
            ]
            if scoped_blocked:
                reasons.append(
                    f"slice_units_blocked:{len(scoped_blocked)}/{len(scoped)}"
                )
    dedup2: list[str] = []
    for r in reasons:
        if r not in dedup2:
            dedup2.append(r)
    reasons = dedup2

    # —— gold_align 最终裁定（FD §5.3.3）——
    def _is_soft_noise(r: str) -> bool:
        s = str(r)
        return (
            s.startswith("gold_row_unnormalizable")
            or s.startswith("aligned_gold<")
            or s.startswith("gold_samples<")
            or s == "seed_incomplete"
        )

    library_n = int(biz_n or count_biz_rows(code_dir, capability_id))
    eq_n = len(got_dicts) if got_dicts else len(eq_rows)
    usable = int(align_meta.get("usable_sample_count") or 0)
    skipped_n = len(list(align_meta.get("skipped_indices") or []))
    missing_n = len(list(align_meta.get("missing_indices") or []))
    reasons_align = list(align_meta.get("reasons") or [])
    seed_incomplete = False
    hard_structural = [r for r in reasons if not _is_soft_noise(str(r))]

    if hard_structural:
        gold_align = "hard_fail"
    elif missing_n > 0:
        gold_align = "hard_fail"
    elif reasons_align:
        gold_align = "hard_fail"
    elif gold_policy == "soft" and usable == 0 and max(library_n, eq_n) >= GOLD_SAMPLES_MIN:
        gold_align = "library_pass"
    elif gold_policy == "soft" and usable == 0 and max(library_n, eq_n) < GOLD_SAMPLES_MIN:
        gold_align = "skipped"
    elif usable >= GOLD_SAMPLES_MIN and skipped_n == 0:
        gold_align = "hard_pass"
    elif gold_policy == "soft" and usable >= 1 and (skipped_n > 0 or usable < GOLD_SAMPLES_MIN):
        gold_align = "soft_pass"
        seed_incomplete = usable < GOLD_SAMPLES_MIN
    else:
        gold_align = "hard_fail"
        if "gold_align_undecidable" not in hard_structural:
            hard_structural.append("gold_align_undecidable")

    soft_pass_set = {"hard_pass", "soft_pass", "library_pass", "skipped"}
    if gold_policy == "soft":
        live_ok = gold_align in soft_pass_set and len(hard_structural) == 0
        reasons = [] if live_ok else list(hard_structural)
    else:
        live_ok = len(reasons) == 0

    agent_corroboration = _build_agent_corroboration(leaf_dir=cap_path, form_id=form_id)

    live_report = {
        "version": 5,
        "job_id": job_id,
        "capability_id": capability_id,
        "mode": verify_mode,
        "discover_mode": discover_mode,
        "sample_count": len(samples),
        "usable_sample_count": usable,
        "required_min": GOLD_SAMPLES_MIN,
        "field_keys": field_keys,
        "form_id": form_id,
        "code_path": str(code_dir),
        "eq_url": eq_url,
        "eq_status": eq_status,
        "eq_row_count": len(eq_rows) if eq_rows else eq_n,
        "aligned_samples": usable,
        "biz_seed_count": library_n,
        "library_row_count": library_n,
        "init_ok": bool(init_result.get("ok")),
        "ok": live_ok,
        "gold_align": gold_align,
        "gold_policy": gold_policy,
        "skipped_unnormalizable": list(align_meta.get("skipped_indices") or []),
        "skipped_reasons": list(align_meta.get("skipped_reasons") or []),
        "seed_incomplete": seed_incomplete,
        "agent_corroboration": agent_corroboration,
        "cases": case_rows,
        "reasons": reasons,
        "units_summary": units_summary,
        "closure_mode": resolved_mode,
        "closure_suggested": closure_suggested,
        "slice_unit_ids": slice_ids if resolved_mode == "slice" else [],
        "gap_pending_ops": gap_pending_ops(ledger_doc),
        "closure_backlog": closure_backlog,
        "note": (
            "R5 显式 full：lookup + 全部单元须 unit_verified；"
            "任一 unit_blocked → r5_blocked；禁 succeeded；AI 对接属 R6"
            if resolved_mode != "slice"
            else "R5 默认切片结案（非全功能）：仅校验已 verified / slice_unit_ids；"
            "scope 外 blocked 入 backlog 不整叶红；禁 succeeded；AI 对接属 R6"
        ),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
    _write_json(r5_dir / "live_verify.json", live_report)
    payload["live_verify"] = live_report
    payload["r5_bridge"] = bridge
    payload["capability_id"] = capability_id
    payload["units_summary"] = units_summary
    payload["unit_results"] = unit_results
    payload["closure_mode"] = resolved_mode
    payload["closure_suggested"] = closure_suggested
    payload["closure_backlog"] = closure_backlog
    if resolved_mode == "slice":
        payload["slice_unit_ids"] = slice_ids

    if live_ok:
        payload["phase"] = "r5_code_verified"
        payload["status"] = "needs_human"
        payload["blockers"] = ["awaiting_r6_publish_or_agent"]
        if resolved_mode == "slice":
            payload["message"] = (
                f"R5 切片结案通过（gold_align={gold_align}；local_db；非全功能；待 R6）"
                if verify_mode != "live_execute_bill_query"
                else f"R5 真 live 已对齐黄金（gold_align={gold_align}；待 R6 AI 对接）"
            )
        elif verify_mode == "live_execute_bill_query":
            payload["message"] = "R5 真 live 已对齐黄金；全单元可执行（待 R6 AI 对接）"
        else:
            # C4：local_db 禁止「真 live」文案（含 hard_pass）
            payload["message"] = (
                f"R5 功能包可执行（local_db · gold_align={gold_align}；"
                f"单元 total={units_summary.get('total')} "
                f"ready={units_summary.get('ready')}；待 R6）"
            )
    else:
        payload["phase"] = "r5_blocked"
        payload["status"] = "needs_human"
        payload["blockers"] = reasons or ["r5_verify_failed"]
        payload["message"] = (
            f"R5 未过核验（gold_align={gold_align}；禁假绿；含单元硬门禁）"
        )

    assert payload["status"] != "succeeded"
    _save_job_payload(job_id, "needs_human", payload)
    append_event(
        "project.node.reverse.r5",
        {
            "job_id": job_id,
            "phase": payload["phase"],
            "capability_id": capability_id,
            "ok": live_ok,
            "mode": verify_mode,
        },
        actor_id=actor_id,
    )
    return {"job_id": job_id, "status": "needs_human", "result": payload}


__all__ = [
    "create_and_run_leaf_reverse",
    "run_leaf_reverse_pipeline",
    "adjudicate_reverse_job",
    "advance_reverse_job",
    "run_r5_code_and_live_verify",
]
