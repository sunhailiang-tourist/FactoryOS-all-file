"""
BrowserExplore 应用服务。

作用：把 HTTP 请求转 Port；门禁/摘要/索引/Brief 观察 API。
业务关联：独立开关摸路 Job；逆前 L1 可观测（FD M-API）。
上游：controller。
下游：adapters.browser_use.port / qualify / explore_brief。
关联文档：PLAT-BU-v1.0.2 · FD-BU-UPSTREAM-v1.0.2 §6.5。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from adapters.browser_use.errors import ExploreError
from adapters.browser_use.explore_brief import assemble_explore_brief, brief_to_explore_spec
from adapters.browser_use.paths import normalize_leaf_dir
from adapters.browser_use.port import cancel as port_cancel
from adapters.browser_use.port import fetch_artifact as port_fetch
from adapters.browser_use.port import start as port_start
from adapters.browser_use.port import status as port_status
from adapters.browser_use.behavior_guidance import project_behavior_guidance
from adapters.browser_use.prior_compare import write_prior_compare
from adapters.browser_use.qualify import (
    EXPLORE_TRACE_REL,
    PRIOR_COMPARE_REL,
    normalize_step_intent,
    qualify_leaf_l1,
)
from app.features.projects import service as projects_service
from app.features.projects.reverse_jobs import _capability_path_names
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import capability_leaf_relpath, workspace_root


def _map(exc: ExploreError) -> ArwError:
    code = exc.code
    if code == "explore_feature_off":
        return ArwError("ARW_CONFLICT", exc.message, data={"explore_error_code": code})
    if code == "explore_cdp_busy":
        return ArwError("ARW_CONFLICT", exc.message, data={"explore_error_code": code, **exc.data})
    if code == "explore_leaf_unresolved" or code == "llm_unavailable":
        return ArwError("ARW_INVALID_ARGUMENT", exc.message, data={"explore_error_code": code, **exc.data})
    if code.startswith("infra_"):
        return ArwError(
            "ARW_UPSTREAM_TIMEOUT",
            exc.message,
            data={"explore_error_code": code, **exc.data},
        )
    return ArwError("ARW_AGENT_FAILED", exc.message, data={"explore_error_code": code, **exc.data})


def start_explore(explore_spec: dict[str, Any]) -> dict[str, Any]:
    try:
        return port_start(explore_spec)
    except ExploreError as e:
        raise _map(e) from e


def get_status(job_id: str) -> dict[str, Any]:
    try:
        return port_status(job_id)
    except ExploreError as e:
        raise _map(e) from e


def cancel_job(job_id: str) -> dict[str, Any]:
    try:
        return port_cancel(job_id)
    except ExploreError as e:
        raise _map(e) from e


def get_artifact(job_id: str) -> dict[str, Any]:
    try:
        return port_fetch(job_id)
    except ExploreError as e:
        raise _map(e) from e


def _leaf_dir_for_node(project_id: str, node: dict[str, Any]) -> Path:
    """
    功能：解析叶盘路径（只读，不 mkdir 逆向脚手架）。

    业务含义：gate/summary/brief 不得因观察 API 创建 R1…R6 空壳。
    """
    node_id = str(node.get("id") or "")
    names = _capability_path_names(project_id=project_id, node=node, node_id=node_id)
    rel = capability_leaf_relpath(
        project_name=names["project_name"],
        module_name=names["module_name"],
        function_name=names["function_name"],
    )
    return normalize_leaf_dir(workspace_root() / rel)


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def resolve_node_leaf(project_id: str, node_id: str) -> tuple[dict[str, Any], Path, dict[str, str]]:
    """
    功能：取功能叶节点 + 叶盘 + path_names。

    上游：gate / summary / brief-preview。
    """
    node = projects_service.get_node(project_id, node_id)
    if node.get("kind") != "function":
        raise ArwError("ARW_VALIDATION_ERROR", "仅功能叶可查 Browser-use L1")
    names = _capability_path_names(project_id=project_id, node=node, node_id=node_id)
    leaf = _leaf_dir_for_node(project_id, node)
    return node, leaf, names


def gate_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """
    功能：叶级合格 L1 门禁探测（AC-UP-09）。

    业务含义：与逆前门禁同一谓词；不创建 Job。
    """
    node, leaf, names = resolve_node_leaf(project_id, node_id)
    gate = qualify_leaf_l1(leaf)
    return {
        **gate,
        "project_id": project_id,
        "node_id": node_id,
        "node_name": node.get("name"),
        "path_names": names,
        "leaf_dir": str(leaf),
        "leaf_exists": leaf.is_dir(),
    }


_INTENT_LABEL = {
    "read": "查询",
    "create": "新建",
    "update": "修改",
    "delete": "删除",
}

_COMPARE_STATUS_ZH = {
    "match": "与先验一致",
    "partial": "部分命中",
    "conflict": "与先验不一致",
    "skipped": "未做对比",
}


def summary_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """
    功能：gate + trace/compare 只读摘要（资料库 Tab / 工作台）。

    业务含义：展示用功能名；意图按 Q6 枚举归类；对比按当前归一化规则重算落盘，
    避免历史 prior_compare 因旧精确匹配而假冲突。
    """
    node, leaf, names = resolve_node_leaf(project_id, node_id)
    gate = qualify_leaf_l1(leaf)
    trace = _load_json(leaf / EXPLORE_TRACE_REL)
    compare = None
    if isinstance(trace, dict):
        # 用当前 Brief 期望 + 归一化意图重写对比，保证摘要与门禁同源
        brief_doc = assemble_explore_brief(
            leaf_dir=leaf,
            leaf_ref={
                "project_id": project_id,
                "node_id": node_id,
                "project_name": names["project_name"],
                "module_name": names["module_name"],
                "function_name": names["function_name"],
                "artifact_root": str(leaf),
            },
            project_id=project_id,
        )
        write_prior_compare(
            leaf,
            trace=trace,
            expect_intents=list(brief_doc.get("expect_intents") or []),
            expect_controls=list(brief_doc.get("expect_controls") or []),
        )
        compare = _load_json(leaf / PRIOR_COMPARE_REL)
        # 门禁引用可能因刚写 compare 变化，重算一次；并按真值刷新 handoff
        gate = qualify_leaf_l1(leaf)
        project_behavior_guidance(
            leaf,
            require_qualified=False,
            allow_fixture=False,
        )
        gate = qualify_leaf_l1(leaf)
    else:
        compare = _load_json(leaf / PRIOR_COMPARE_REL)

    trace_summary = None
    if isinstance(trace, dict):
        phases = trace.get("phases") if isinstance(trace.get("phases"), list) else []
        steps = trace.get("steps") if isinstance(trace.get("steps"), list) else []
        _crud = {"read", "create", "update", "delete"}
        ok_norm = sorted(
            {
                normalize_step_intent(str(s.get("intent") or ""))
                for s in steps
                if isinstance(s, dict) and s.get("ok") is True and s.get("intent")
            }
            & _crud
        )
        intent_coverage = [
            {
                "intent": intent,
                "label": _INTENT_LABEL.get(intent, intent),
                "ok": intent in ok_norm,
            }
            for intent in ("read", "create", "update", "delete")
        ]
        status = str(trace.get("status") or "")
        success = bool(trace.get("success"))
        trace_summary = {
            "status": status,
            "status_zh": {
                "completed": "已完成",
                "failed": "失败",
                "running": "执行中",
            }.get(status, status or "未知"),
            "success": success,
            "success_zh": "成功" if success else "未成功",
            "job_id": trace.get("job_id"),
            "function_name": names["function_name"],
            "module_name": names["module_name"],
            "phase_names": [
                str(p.get("name") or "")
                for p in phases
                if isinstance(p, dict) and p.get("name")
            ],
            "ok_intents": ok_norm,
            "ok_intents_zh": [_INTENT_LABEL.get(i, i) for i in ok_norm],
            "intent_coverage": intent_coverage,
            "controls_count": len(trace.get("controls_found") or [])
            if isinstance(trace.get("controls_found"), list)
            else 0,
        }
    compare_summary = None
    if isinstance(compare, dict):
        st = str(compare.get("status") or "")
        conflicts_raw = list(compare.get("conflicts") or []) if isinstance(
            compare.get("conflicts"), list
        ) else []
        conflicts_zh = []
        for c in conflicts_raw[:12]:
            if not isinstance(c, dict):
                continue
            kind = str(c.get("kind") or "")
            expect = str(c.get("expect") or "")
            if kind == "intent":
                conflicts_zh.append(
                    f"缺「{_INTENT_LABEL.get(expect, expect)}」"
                )
            elif kind == "control":
                conflicts_zh.append(f"缺控件「{expect}」")
            else:
                conflicts_zh.append(str(c.get("detail") or expect or kind))
        items = list(compare.get("items") or []) if isinstance(compare.get("items"), list) else []
        matched = [i for i in items if isinstance(i, dict) and i.get("verdict") == "match"]
        compare_summary = {
            "status": st,
            "status_zh": _COMPARE_STATUS_ZH.get(st, st or "未知"),
            "skipped_reason": compare.get("skipped_reason"),
            "conflicts_count": len(conflicts_raw),
            "matched_count": len(matched),
            "items_count": len(items),
            "conflicts": conflicts_raw[:12],
            "conflicts_zh": conflicts_zh,
            "matched_zh": [
                (
                    f"「{_INTENT_LABEL.get(str(i.get('expect')), str(i.get('expect')))}」"
                    if i.get("kind") == "intent"
                    else f"控件「{i.get('expect')}」"
                )
                for i in matched
                if isinstance(i, dict)
            ][:12],
        }
    from adapters.browser_use.cfm_pipeline import cfm_summary_blob
    from adapters.browser_use.config import cfm_write_on_summary

    # 默认不在 summary 写能力图；仅显式开关开启时刷新 Align
    if cfm_write_on_summary() and isinstance(trace, dict) and str(trace.get("status") or "") == "completed":
        from adapters.browser_use.cfm_pipeline import run_cfm_after_explore

        run_cfm_after_explore(leaf, trace=trace)

    cfm = cfm_summary_blob(leaf, l1_qualified=bool(gate.get("qualified")))

    return {
        "project_id": project_id,
        "node_id": node_id,
        "node_name": node.get("name"),
        "function_name": names["function_name"],
        "module_name": names["module_name"],
        "path_names": names,
        "leaf_dir": str(leaf),
        "gate": gate,
        "trace_summary": trace_summary,
        "prior_compare_summary": compare_summary,
        "cfm": cfm,
    }


def brief_preview_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """
    功能：白名单 ExploreBrief 预览（不落密钥）。
    """
    node, leaf, names = resolve_node_leaf(project_id, node_id)
    leaf_ref = {
        "project_id": project_id,
        "node_id": node_id,
        "project_name": names["project_name"],
        "module_name": names["module_name"],
        "function_name": names["function_name"],
        "artifact_root": str(leaf),
    }
    brief = assemble_explore_brief(leaf_dir=leaf, leaf_ref=leaf_ref, project_id=project_id)
    from adapters.browser_use.cfm_pipeline import prepare_cfm_before_explore

    prep = prepare_cfm_before_explore(leaf, leaf_ref=leaf_ref, brief=brief)
    if isinstance(prep.get("brief"), dict):
        brief = prep["brief"]
    return {
        "project_id": project_id,
        "node_id": node_id,
        "brief": brief,
        "explore_spec_preview": brief_to_explore_spec(brief),
        "cfm_prepare": {"ok": prep.get("ok"), "compile_status": prep.get("compile_status")},
    }


def start_explore_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """
    功能：锁单叶启动摸路（工作台执行面）。

    业务含义：Brief → ExploreSpec → Port.start；凭据由运行时注入，落盘脱敏。
    """
    _node, _leaf, _names = resolve_node_leaf(project_id, node_id)
    preview = brief_preview_for_node(project_id, node_id)
    spec = dict(preview.get("explore_spec_preview") or {})
    return start_explore(spec)


def compile_cfm_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """功能：手动 Compile(+Enrich) 能力图。"""
    _node, leaf, names = resolve_node_leaf(project_id, node_id)
    leaf_ref = {
        "project_id": project_id,
        "node_id": node_id,
        "project_name": names["project_name"],
        "module_name": names["module_name"],
        "function_name": names["function_name"],
        "artifact_root": str(leaf),
    }
    from adapters.browser_use.cfm_pipeline import prepare_cfm_before_explore

    return prepare_cfm_before_explore(leaf, leaf_ref=leaf_ref)


def get_cfm_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """功能：读能力图摘要。"""
    _node, leaf, _names = resolve_node_leaf(project_id, node_id)
    gate = qualify_leaf_l1(leaf)
    from adapters.browser_use.cfm_pipeline import cfm_summary_blob
    from adapters.browser_use.cfm_io import CFM_REL, GAP_SET_NAME, read_json

    blob = cfm_summary_blob(leaf, l1_qualified=bool(gate.get("qualified")))
    gaps = read_json(leaf / "browser_use" / "v1" / CFM_REL / GAP_SET_NAME) or {}
    return {"cfm": blob, "gap_set": gaps, "gate": gate}


def _start_cfm_gap_job(
    project_id: str,
    node_id: str,
    leaf: Path,
    names: dict[str, str],
    gap_id: str,
    hit: dict[str, Any],
    *,
    batch_id: str | None = None,
    all_gaps: list[dict[str, Any]] | None = None,
    slot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    功能：组装单缺口补跑 Spec 并 start_explore。

    业务含义：参考包突出该 gap；可选池槽注入 CDP/凭据；失败由调用方决定是否 skipped_no_block。
    """
    from adapters.browser_use.cfm_gap_pool import slot_worker_env
    from adapters.browser_use.cfm_reference import build_explore_reference, merge_ref_into_brief_hints

    leaf_ref = {
        "project_id": project_id,
        "node_id": node_id,
        "project_name": names["project_name"],
        "module_name": names["module_name"],
        "function_name": names["function_name"],
        "artifact_root": str(leaf),
    }
    gaps = all_gaps
    if gaps is None:
        from adapters.browser_use.cfm_io import CFM_REL, GAP_SET_NAME, read_json

        gaps_doc = read_json(leaf / "browser_use" / "v1" / CFM_REL / GAP_SET_NAME) or {}
        gaps = list(gaps_doc.get("gaps") or [])
    brief = assemble_explore_brief(leaf_dir=leaf, leaf_ref=leaf_ref, project_id=project_id)
    ref = build_explore_reference(leaf, gaps=gaps, single_gap_id=gap_id, write=True)
    display = str(hit.get("display") or hit.get("capability_id") or "")
    hints = list(brief.get("hints") or [])
    hints.insert(0, f"本轮重点验证 {display}")
    brief["hints"] = hints[:12]
    brief = merge_ref_into_brief_hints(brief, ref)
    if slot:
        brief["credentials_ref"] = str(slot.get("slot_id") or "slot")
        uname = str(slot.get("username") or "")
        if uname:
            hints2 = list(brief.get("hints") or [])
            hints2 = [h for h in hints2 if "若未登录" not in str(h)]
            hints2.append(f"若未登录：用账号「{uname}」与本槽密码登录后进入目标功能")
            brief["hints"] = hints2[:12]
    spec = brief_to_explore_spec(brief)
    if slot:
        browser = dict(spec.get("browser") or {})
        browser["cdp_url"] = str(slot.get("cdp_url") or "")
        spec["browser"] = browser
        target = dict(spec.get("target") or {})
        cred = dict(target.get("credentials") or {})
        cred["username"] = str(slot.get("username") or "")
        # 密码仅进 _worker_env，不进 spec 落盘
        cred.pop("password", None)
        target["credentials"] = cred
        target["credentials_ref"] = str(slot.get("slot_id") or "")
        spec["target"] = target
        spec["_worker_env"] = slot_worker_env(slot)
        spec["_pool_slot"] = {
            "slot_id": slot.get("slot_id"),
            "cdp_url": slot.get("cdp_url"),
            "user_data_dir": slot.get("user_data_dir"),
            "username": slot.get("username"),
        }
    started = start_explore(spec)
    job_id = str(started.get("job_id") or "")
    lease = None
    if slot and job_id:
        from datetime import datetime, timezone

        ts = datetime.now(timezone.utc).isoformat()
        lease = {
            "slot_id": slot.get("slot_id"),
            "job_id": job_id,
            "username_redacted": str(slot.get("username") or "")[:2] + "***",
            "cdp_url": slot.get("cdp_url"),
            "leased_at": ts,
            "heartbeat_at": ts,
            "attempt": 1,
        }
    if job_id:
        from adapters.browser_use.cfm_gap_run import mark_gap_run_started

        mark_gap_run_started(
            leaf,
            gap_id=str(gap_id),
            job_id=job_id,
            capability_id=str(hit.get("capability_id") or ""),
            display=display,
            batch_id=batch_id,
            lease=lease,
        )
    started["cfm_gap_id"] = gap_id
    started["cfm_gap_display"] = display
    if batch_id:
        started["cfm_batch_id"] = batch_id
    if slot:
        started["pool_slot_id"] = slot.get("slot_id")
    return started


def run_cfm_gap_for_node(project_id: str, node_id: str, gap_id: str) -> dict[str, Any]:
    """
    功能：单条缺口补跑（兼容；主路径改为一键批次）。

    业务含义：与主跑串行占 CDP；非静默 autorun。
    """
    _node, leaf, names = resolve_node_leaf(project_id, node_id)
    from adapters.browser_use.cfm_io import CFM_REL, GAP_SET_NAME, read_json

    gaps_doc = read_json(leaf / "browser_use" / "v1" / CFM_REL / GAP_SET_NAME) or {}
    gaps = list(gaps_doc.get("gaps") or [])
    hit = next((g for g in gaps if str(g.get("gap_id")) == str(gap_id)), None)
    if not hit:
        raise ArwError("ARW_BU_CFM_GAP_NOT_FOUND", f"缺口不存在: {gap_id}")
    return _start_cfm_gap_job(project_id, node_id, leaf, names, gap_id, hit, all_gaps=gaps)


def _fill_pool_slots(
    *,
    project_id: str,
    node_id: str,
    leaf: Path,
    names: dict[str, str],
    batch: dict[str, Any],
    slots: list[dict[str, Any]],
    selected: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    功能：按空闲槽 + 写亲和尽量启满并行 Job。

    返回：本次新启动的 job 摘要列表。
    """
    from adapters.browser_use.cfm_gap_pool import free_slots, pick_next_for_pool
    from adapters.browser_use.cfm_gap_run import load_gap_batch, mark_batch_item_skipped

    started: list[dict[str, Any]] = []
    write_aff = bool(batch.get("write_affinity", True))
    while True:
        batch = load_gap_batch(leaf) or batch
        free = free_slots(batch, slots)
        if not free:
            break
        nxt = pick_next_for_pool(batch, write_affinity=write_aff)
        if not nxt:
            break
        gap_id = str(nxt.get("gap_id") or "")
        slot = free[0]
        try:
            job = _start_cfm_gap_job(
                project_id,
                node_id,
                leaf,
                names,
                gap_id,
                nxt,
                batch_id=str(batch.get("batch_id") or ""),
                all_gaps=selected,
                slot=slot,
            )
            if job.get("job_id"):
                started.append(job)
            else:
                mark_batch_item_skipped(
                    leaf, gap_id=gap_id, reason="start 无 job_id", state="skipped_no_block"
                )
        except Exception as exc:  # noqa: BLE001
            mark_batch_item_skipped(
                leaf, gap_id=gap_id, reason=str(exc), state="skipped_no_block"
            )
    return started


def run_cfm_gaps_batch_for_node(project_id: str, node_id: str) -> dict[str, Any]:
    """
    功能：一键补跑开放缺口（建批次 → 串行或池并行启跑）。

    业务含义：只给清单 + 一键；机制不可用跳过不拦；全终态后写清单结案。
    池模式须硬门禁通过；失败则降级串行（不阻断一键补跑，避免前端闪断）。
    """
    _node, leaf, names = resolve_node_leaf(project_id, node_id)
    from adapters.browser_use.cfm_gap_pool import evaluate_pool_gates
    from adapters.browser_use.cfm_gap_run import (
        complete_batch_if_done,
        create_gap_batch,
        list_schedulable_gaps,
        load_gap_batch,
        mark_batch_item_skipped,
        next_pending_gap,
    )
    from adapters.browser_use.config import cfm_gap_pool_enabled, cfm_gap_pool_strict

    existing = load_gap_batch(leaf)
    if isinstance(existing, dict) and existing.get("status") == "running":
        raise ArwError(
            "ARW_CONFLICT",
            "本叶已有进行中的一键补跑批次，请等待完成或取消后再启",
            data={"batch_id": existing.get("batch_id")},
        )

    candidates = list_schedulable_gaps(leaf, truncate=False)
    mode = "serial"
    pool_k = 1
    write_aff = True
    slots: list[dict[str, Any]] = []
    gate_notes: list[str] = []
    if cfm_gap_pool_enabled():
        gate = evaluate_pool_gates(leaf_dir=leaf)
        gate_notes = list(gate.get("notes") or []) + list(gate.get("reasons") or [])
        if gate.get("ok"):
            mode = "pool"
            pool_k = int(gate.get("k") or 1)
            slots = list(gate.get("slots") or [])
            write_aff = bool(gate.get("write_affinity", True))
        else:
            # 门禁失败：绝不阻断「一键补跑」本身（否则前端 overlay 闪断 + 未登记码变 500）。
            # STRICT 只表示「不许假装开池」，一律降级串行并在 message 带原因。
            mode = "serial"
            pool_k = 1
            slots = []
            why = "；".join(gate.get("reasons") or ["unknown"])
            gate_notes.append(
                ("STRICT 开池拒绝，降级串行：" if cfm_gap_pool_strict() else "开池门禁未过，降级串行：")
                + why
            )

    selected = candidates  # create_gap_batch 内部再按 MAX 截断
    batch = create_gap_batch(
        leaf,
        project_id=project_id,
        node_id=node_id,
        gaps=None,
        mode=mode,
        pool_k=pool_k,
        write_affinity=write_aff,
        candidates_full=candidates,
    )
    selected = [
        i
        for i in (batch.get("items") or [])
        if isinstance(i, dict)
    ]
    if not selected:
        verdict = complete_batch_if_done(leaf)
        return {
            "cfm_batch_id": batch.get("batch_id"),
            "batch_status": "completed",
            "batch_mode": mode,
            "queued": 0,
            "started": False,
            "verdict": verdict,
            "message_zh": "无开放缺口可补跑；已写空结案",
            "pool_notes": gate_notes,
        }

    started_jobs: list[dict[str, Any]] = []
    if mode == "pool" and slots:
        started_jobs = _fill_pool_slots(
            project_id=project_id,
            node_id=node_id,
            leaf=leaf,
            names=names,
            batch=batch,
            slots=slots,
            selected=selected,
        )
    else:
        started_job: dict[str, Any] | None = None
        while True:
            batch = load_gap_batch(leaf) or batch
            nxt = next_pending_gap(batch)
            if not nxt:
                break
            gap_id = str(nxt.get("gap_id") or "")
            try:
                started_job = _start_cfm_gap_job(
                    project_id,
                    node_id,
                    leaf,
                    names,
                    gap_id,
                    nxt,
                    batch_id=str(batch.get("batch_id") or ""),
                    all_gaps=selected,
                )
                break
            except Exception as exc:  # noqa: BLE001 — 不拦批次
                mark_batch_item_skipped(
                    leaf,
                    gap_id=gap_id,
                    reason=str(exc),
                    state="skipped_no_block",
                )
        if started_job:
            started_jobs = [started_job]

    verdict = complete_batch_if_done(leaf)
    trunc = bool(batch.get("truncated"))
    msg = (
        f"一键补跑已启动（mode={mode}，K={pool_k}）；单项失败跳过不拦"
        if started_jobs
        else "未能启动任何补跑（均已跳过不拦）；见结案"
    )
    if trunc:
        msg += f"；已截断 omitted={len(batch.get('omitted_gap_ids') or [])}"
    if gate_notes and mode == "serial" and cfm_gap_pool_enabled():
        msg += "；" + gate_notes[-1]
    out: dict[str, Any] = {
        "cfm_batch_id": batch.get("batch_id"),
        "batch_status": (load_gap_batch(leaf) or batch).get("status"),
        "batch_mode": mode,
        "pool_k": pool_k,
        "queued": len(selected),
        "started": bool(started_jobs),
        "started_count": len(started_jobs),
        "verdict": verdict,
        "message_zh": msg,
        "pool_notes": gate_notes,
        "truncated": trunc,
        "omitted_gap_ids": list(batch.get("omitted_gap_ids") or []),
    }
    if started_jobs:
        out.update(started_jobs[0])
        out["started_job_ids"] = [j.get("job_id") for j in started_jobs if j.get("job_id")]
    return out


def continue_cfm_gap_batch_after_job(
    leaf_dir: str | Path,
    *,
    finished_job_id: str,
    trace: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    功能：CDP 锁已释放后，推进一键补跑批次（失败不拦 → 下一条 → 结案）。

    业务含义：须在 phase_runner 释放 CDP 之后调用，否则必 busy。
    mode=pool 时本函数只 finalize/结案，领取由池调度器完成（防双领）。
    """
    from adapters.browser_use.cfm_gap_run import (
        complete_batch_if_done,
        load_gap_batch,
        mark_gap_job_failed_no_block,
        next_pending_gap,
    )
    from adapters.browser_use.paths import normalize_leaf_dir

    leaf = normalize_leaf_dir(leaf_dir)
    batch = load_gap_batch(leaf)
    if not isinstance(batch, dict) or batch.get("status") != "running":
        return {"continued": False, "reason": "no_running_batch"}

    tr = trace if isinstance(trace, dict) else {}
    st = str(tr.get("status") or "")
    if st and st != "completed":
        mark_gap_job_failed_no_block(
            leaf,
            job_id=str(finished_job_id),
            reason=f"trace.status={st}; code={tr.get('error_code') or ''}",
        )

    project_id = str(batch.get("project_id") or "")
    node_id = str(batch.get("node_id") or "")
    if not project_id or not node_id:
        return {"continued": False, "reason": "batch_missing_node_ref"}

    try:
        _node, leaf2, names = resolve_node_leaf(project_id, node_id)
        leaf = leaf2
    except Exception as exc:  # noqa: BLE001
        return {"continued": False, "reason": f"resolve_failed:{exc}"}

    batch = load_gap_batch(leaf) or batch
    mode = str(batch.get("mode") or "serial")

    # 池模式：只结案/补槽，不走串行 next_pending 双领
    if mode == "pool":
        from adapters.browser_use.cfm_gap_pool import evaluate_pool_gates

        gate = evaluate_pool_gates(leaf_dir=leaf)
        slots = list(gate.get("slots") or []) if gate.get("ok") else []
        # 门禁失败时仍尝试用批次已记录的 lease cdp 空闲续跑：降级为不再开新槽
        started = []
        if slots:
            started = _fill_pool_slots(
                project_id=project_id,
                node_id=node_id,
                leaf=leaf,
                names=names,
                batch=batch,
                slots=slots,
                selected=list(batch.get("items") or []),
            )
        verdict = complete_batch_if_done(leaf)
        return {
            "continued": bool(started),
            "mode": "pool",
            "started_count": len(started),
            "job_id": (started[0].get("job_id") if started else None),
            "cfm_batch_id": batch.get("batch_id"),
            "batch_done": verdict is not None,
            "verdict": verdict,
        }

    from adapters.browser_use.cfm_gap_run import mark_batch_item_skipped

    started_job: dict[str, Any] | None = None
    while True:
        batch = load_gap_batch(leaf) or batch
        nxt = next_pending_gap(batch)
        if not nxt:
            verdict = complete_batch_if_done(leaf)
            return {"continued": False, "batch_done": True, "verdict": verdict, "mode": "serial"}
        gap_id = str(nxt.get("gap_id") or "")
        try:
            started_job = _start_cfm_gap_job(
                project_id,
                node_id,
                leaf,
                names,
                gap_id,
                nxt,
                batch_id=str(batch.get("batch_id") or ""),
            )
            break
        except Exception as exc:  # noqa: BLE001
            mark_batch_item_skipped(
                leaf,
                gap_id=gap_id,
                reason=str(exc),
                state="skipped_no_block",
            )

    return {
        "continued": bool(started_job and started_job.get("job_id")),
        "mode": "serial",
        "job_id": (started_job or {}).get("job_id"),
        "cfm_gap_id": (started_job or {}).get("cfm_gap_id"),
        "cfm_batch_id": batch.get("batch_id"),
    }


def list_leaves_index(project_id: str) -> dict[str, Any]:
    """
    功能：Browser-use 观察索引（仅已摸路落盘的叶）。

    业务含义：扫磁盘 explore_trace 真源；无执行结果 → 空列表；
    结构固定 模块 → 功能；禁止用地图全量叶冒充摸路数据。
    """
    from app.features.projects.reverse_jobs import _real_system_project_name
    from app.platform.workspace import SYSTEM_MODULES_DIRNAME, PROJECT_GROUPS_DIRNAME

    projects_service.get_project(project_id)
    project_name = _real_system_project_name(project_id)
    modules_root = (
        workspace_root()
        / PROJECT_GROUPS_DIRNAME
        / project_name
        / SYSTEM_MODULES_DIRNAME
    )

    # 功能名 → 地图节点（用于挂 node_id；无匹配则仍展示盘面结果）
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT f.id AS id, f.name AS name, f.lifecycle AS lifecycle, m.name AS module_name
            FROM map_nodes f
            LEFT JOIN map_nodes m ON m.project_id=f.project_id AND m.id=f.parent_id
            WHERE f.project_id=? AND f.kind='function'
            """,
            (project_id,),
        ).fetchall()
    finally:
        conn.close()
    by_mod_fn: dict[tuple[str, str], dict[str, Any]] = {}
    for r in rows:
        key = (str(r["module_name"] or "未分组模块"), str(r["name"] or ""))
        by_mod_fn[key] = {
            "node_id": str(r["id"]),
            "lifecycle": r["lifecycle"],
        }

    leaves: list[dict[str, Any]] = []
    modules_map: dict[str, list[dict[str, Any]]] = {}
    if modules_root.is_dir():
        for trace_path in modules_root.glob(f"*/*/{EXPLORE_TRACE_REL}"):
            # .../系统模块/{模块}/{功能}/browser_use/v1/explore_trace.json
            leaf_dir = trace_path.parents[2]
            function_name = leaf_dir.name
            module_name = leaf_dir.parent.name
            gate = qualify_leaf_l1(leaf_dir)
            meta = by_mod_fn.get((module_name, function_name)) or {}
            item = {
                "node_id": meta.get("node_id") or "",
                "name": function_name,
                "module_name": module_name,
                "function_name": function_name,
                "lifecycle": meta.get("lifecycle"),
                "qualified": bool(gate.get("qualified")),
                "reasons": list(gate.get("reasons") or [])[:8],
                "q_bits": gate.get("q_bits") or {},
                "prior_compare_ref": gate.get("prior_compare_ref"),
                "explore_trace_ref": EXPLORE_TRACE_REL,
                "handoff_ref": gate.get("handoff_ref"),
                "leaf_dir": str(leaf_dir),
            }
            leaves.append(item)
            modules_map.setdefault(module_name, []).append(item)

    for items in modules_map.values():
        items.sort(key=lambda x: str(x.get("function_name") or ""))
    modules = [
        {
            "module_name": mod,
            "leaf_count": len(items),
            "qualified_count": sum(1 for x in items if x.get("qualified")),
            "leaves": items,
        }
        for mod, items in sorted(modules_map.items(), key=lambda kv: kv[0])
    ]
    leaves.sort(key=lambda x: (str(x.get("module_name") or ""), str(x.get("function_name") or "")))
    return {
        "project_id": project_id,
        "count": len(leaves),
        "qualified_count": sum(1 for x in leaves if x.get("qualified")),
        "modules": modules,
        "leaves": leaves,
    }
