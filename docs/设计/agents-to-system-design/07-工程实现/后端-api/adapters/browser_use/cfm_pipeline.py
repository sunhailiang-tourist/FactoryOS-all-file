"""
CFM 摸路前后编排入口。

作用：Compile→Enrich→参考包→（摸后）Align；异常不阻断旧 L1。
业务关联：FD-BU-CFM §8。
上游：phase_runner / start_explore / summary。
下游：能力图/*。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_align import align_cfm
from adapters.browser_use.cfm_compile import compile_cfm_prior_map
from adapters.browser_use.cfm_enrich import enrich_cfm_suggestions
from adapters.browser_use.cfm_io import CFM_REL, COMPILE_REPORT_NAME, read_json
from adapters.browser_use.cfm_reference import build_explore_reference, merge_ref_into_brief_hints
from adapters.browser_use.config import cfm_enabled, cfm_enrich_enabled, cfm_write_on_summary
from adapters.browser_use.paths import normalize_leaf_dir


def _field_hints_from_leaf(leaf: Path) -> list[str]:
    rmap = read_json(leaf / "先验" / "资源图" / "v1" / "包.json") or {}
    out: list[str] = []
    for item in rmap.get("field_allowlist") or []:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
        elif isinstance(item, dict):
            lab = item.get("display") or item.get("name") or item.get("label")
            if lab:
                out.append(str(lab).strip())
    return out


def prepare_cfm_before_explore(
    leaf_dir: str | Path,
    *,
    leaf_ref: dict[str, Any] | None = None,
    brief: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    功能：摸路前 Compile(+Enrich)+参考包；可浅并 Brief。

    失败返回 ok=False，不抛给主链。
    """
    if not cfm_enabled():
        return {"ok": True, "skipped": True, "brief": brief}
    leaf = normalize_leaf_dir(leaf_dir)
    try:
        prior, report = compile_cfm_prior_map(leaf, leaf_ref=leaf_ref, write=True)
        suggestions = {"capabilities": [], "insufficiency_notes": []}
        if cfm_enrich_enabled():
            suggestions, _er = enrich_cfm_suggestions(leaf, prior, write=True, allow_llm=True)
        ref = build_explore_reference(
            leaf,
            prior_map=prior,
            ai_suggestions=suggestions,
            field_hints=_field_hints_from_leaf(leaf),
            write=True,
        )
        out_brief = brief
        if isinstance(brief, dict):
            out_brief = merge_ref_into_brief_hints(brief, ref)
        return {
            "ok": True,
            "compile_status": report.get("compile_status"),
            "ref": ref,
            "brief": out_brief,
        }
    except Exception as exc:  # noqa: BLE001 — 降级不挡摸路
        return {"ok": False, "error": str(exc), "brief": brief}


def run_cfm_after_explore(
    leaf_dir: str | Path,
    *,
    trace: dict[str, Any],
    expect_intents: list[str] | None = None,
    expect_controls: list[str] | None = None,
) -> dict[str, Any]:
    """
    功能：摸路 completed 后 Align（强制缺口清单）。

    异常吞掉并返回 ok=False，不改 trace.success。
    """
    if not cfm_enabled():
        return {"ok": True, "skipped": True}
    if str(trace.get("status") or "") != "completed":
        return {"ok": True, "skipped": True, "reason": "trace_not_completed"}
    leaf = normalize_leaf_dir(leaf_dir)
    try:
        prior, _ = compile_cfm_prior_map(leaf, leaf_ref=dict(trace.get("leaf_ref") or {}), write=True)
        suggestions, _ = enrich_cfm_suggestions(leaf, prior, write=True, allow_llm=False)
        result = align_cfm(
            leaf,
            trace=trace,
            prior_map=prior,
            ai_suggestions=suggestions,
            expect_intents=expect_intents,
            expect_controls=expect_controls,
            write=True,
        )
        build_explore_reference(
            leaf,
            prior_map=prior,
            ai_suggestions=suggestions,
            gaps=list((result.get("gap_set") or {}).get("gaps") or []),
            field_hints=_field_hints_from_leaf(leaf),
            write=True,
        )
        # 若本 Job 是缺口补跑，回写缺口补跑/{id}.json 与清单状态
        job_id = str(trace.get("job_id") or "")
        if job_id:
            from adapters.browser_use.cfm_gap_run import finalize_gap_runs_for_job

            fin = finalize_gap_runs_for_job(
                leaf,
                job_id=job_id,
                function_map=result.get("function_map"),
            )
            result["gap_run_finalize"] = fin
            # 重新读缺口数（可能已关闭）
            from adapters.browser_use.cfm_io import GAP_SET_NAME, read_json

            gaps2 = read_json(leaf / "browser_use" / "v1" / CFM_REL / GAP_SET_NAME) or {}
            result["open_gaps"] = len(gaps2.get("gaps") or [])
        return {"ok": True, **{k: result[k] for k in ("coverage_real", "open_gaps") if k in result}}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def cfm_summary_blob(leaf_dir: str | Path, *, l1_qualified: bool) -> dict[str, Any]:
    """功能：summary API 用分层字段；默认不写盘。"""
    leaf = normalize_leaf_dir(leaf_dir)
    root = leaf / "browser_use" / "v1" / CFM_REL
    from adapters.browser_use.cfm_io import load_prior_map

    prior = load_prior_map(leaf)
    fmap = read_json(root / "对齐结果.json") or {}
    gaps = read_json(root / "缺口清单.json") or {}
    sug = read_json(root / "AI建议.json") or {}
    report = read_json(root / COMPILE_REPORT_NAME) or {}
    caps = list((prior or {}).get("capabilities") or [])
    business = [c for c in caps if isinstance(c, dict) and c.get("scope") == "leaf_business"]
    verified = 0
    for c in (fmap.get("capabilities") or []):
        if isinstance(c, dict) and c.get("origin") == "from_prior" and c.get("evidence") == "verified_ok":
            if c.get("scope") != "infra_or_noise":
                verified += 1
    notes = []
    for n in sug.get("insufficiency_notes") or []:
        if isinstance(n, dict) and n.get("text"):
            notes.append(str(n["text"]))
    gap_items = []
    for g in (gaps.get("gaps") or []) if isinstance(gaps, dict) else []:
        if not isinstance(g, dict):
            continue
        if str(g.get("schedule_state") or "open") in {"done"}:
            continue
        gap_items.append(
            {
                "gap_id": g.get("gap_id"),
                "capability_id": g.get("capability_id"),
                "display": g.get("display") or g.get("capability_id"),
                "priority": g.get("priority") or "optional",
                "origin": g.get("origin") or "from_prior",
                "schedule_state": g.get("schedule_state") or "open",
            }
        )
    gap_items.sort(key=lambda x: 0 if x.get("priority") == "required" else 1)
    from adapters.browser_use.cfm_gap_run import load_gap_batch, load_gap_verdict

    batch = load_gap_batch(leaf) or {}
    verdict = load_gap_verdict(leaf) or {}
    batch_summary = None
    if batch:
        items = [i for i in (batch.get("items") or []) if isinstance(i, dict)]
        active = next((i for i in items if i.get("state") == "running" and i.get("job_id")), None)
        batch_summary = {
            "batch_id": batch.get("batch_id"),
            "status": batch.get("status"),
            "mode": batch.get("mode") or "serial",
            "pool_k": batch.get("pool_k") or 1,
            "write_affinity": batch.get("write_affinity"),
            "truncated": bool(batch.get("truncated")),
            "omitted_gap_ids": list(batch.get("omitted_gap_ids") or [])[:40],
            "enqueue_snapshot": list(batch.get("enqueue_snapshot") or [])[:80],
            "list_row_count": batch.get("list_row_count"),
            "schedulable_count": batch.get("schedulable_count"),
            "repair_reason": batch.get("repair_reason"),
            "queued": len(items),
            "pending": sum(1 for i in items if i.get("state") == "pending"),
            "running": sum(1 for i in items if i.get("state") == "running"),
            "done_like": sum(
                1
                for i in items
                if str(i.get("state") or "")
                in {"done", "cleared", "skipped_no_block", "failed_no_block", "blocked"}
            ),
            "active_job_id": (active or {}).get("job_id"),
            "active_gap_id": (active or {}).get("gap_id"),
            "active_display": (active or {}).get("display"),
            "active_slot_id": ((active or {}).get("lease") or {}).get("slot_id")
            if isinstance((active or {}).get("lease"), dict)
            else None,
        }
    verdict_summary = None
    if verdict:
        verdict_summary = {
            "batch_id": verdict.get("batch_id"),
            "judged_at": verdict.get("judged_at"),
            "stale": bool(verdict.get("stale")),
            "superseded_by": verdict.get("superseded_by"),
            "needs_repair": bool(verdict.get("needs_repair")),
            "summary": verdict.get("summary"),
            "list_trustworthiness": verdict.get("list_trustworthiness"),
            "items": list(verdict.get("items") or [])[:30],
        }
    flow_graph = build_cfm_flow_graph(
        prior_map=prior or {},
        function_map=fmap if isinstance(fmap, dict) else {},
        gap_verdict=verdict if isinstance(verdict, dict) else {},
        gap_batch=batch if isinstance(batch, dict) else {},
        open_gap_items=gap_items,
    )
    return {
        "compile_status": (prior or {}).get("compile_status") or report.get("compile_status"),
        "coverage_real": fmap.get("coverage_real"),
        "hit_ai": fmap.get("hit_ai"),
        "open_gaps": len(gap_items),
        "real_count": len(business),
        "verified_count": verified,
        "ai_count": len(sug.get("capabilities") or []),
        "insufficiency_notes": notes[:20],
        "open_gap_items": gap_items[:30],
        "gap_batch": batch_summary,
        "gap_verdict": verdict_summary,
        "flow_graph": flow_graph,
        "l1_qualified": bool(l1_qualified),
        "dir": f"browser_use/v1/{CFM_REL}",
        "write_on_summary": cfm_write_on_summary(),
    }


def build_cfm_flow_graph(
    *,
    prior_map: dict[str, Any],
    function_map: dict[str, Any],
    gap_verdict: dict[str, Any] | None = None,
    gap_batch: dict[str, Any] | None = None,
    open_gap_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    功能：把对齐结果投影为工作台「业务链路图谱」机读结构。

    业务含义：主链/旁路/缺口分栏；补跑清除项标 from_gap_run=true。
    上游：cfm_summary_blob。下游：前端 BusinessFlowGraphPanel。
    """
    fmap_caps = {
        str(c.get("capability_id")): c
        for c in (function_map.get("capabilities") or [])
        if isinstance(c, dict) and c.get("capability_id")
    }
    prior_caps = [
        c
        for c in (prior_map.get("capabilities") or [])
        if isinstance(c, dict) and c.get("capability_id") and c.get("scope") != "infra_or_noise"
    ]
    cleared_ids = {
        str(it.get("capability_id") or "")
        for it in (gap_verdict or {}).get("items") or []
        if isinstance(it, dict) and str(it.get("verdict") or "") == "cleared"
    }
    # 批次进行中：cleared 项也算补跑新增（结案前即可上图谱标注）
    for it in (gap_batch or {}).get("items") or []:
        if isinstance(it, dict) and str(it.get("state") or "") == "cleared":
            cid = str(it.get("capability_id") or "")
            if cid:
                cleared_ids.add(cid)
    open_ids = {
        str(g.get("capability_id") or "")
        for g in (open_gap_items or [])
        if isinstance(g, dict)
    }

    nodes: list[dict[str, Any]] = []
    for c in prior_caps:
        cid = str(c.get("capability_id"))
        aligned = fmap_caps.get(cid) or {}
        evidence = str(aligned.get("evidence") or "hypothesized")
        align_result = str(aligned.get("align_result") or "prior_only")
        verified = evidence == "verified_ok"
        from_gap = cid in cleared_ids and verified
        status = (
            "verified_gap_run"
            if from_gap
            else "verified"
            if verified
            else "open_gap"
            if cid in open_ids or align_result in {"prior_only", "suggest_only"}
            else "seen"
            if evidence in {"seen", "attempted"}
            else "pending"
        )
        nodes.append(
            {
                "capability_id": cid,
                "display": c.get("display") or aligned.get("display") or cid,
                "role_in_flow": c.get("role_in_flow") or aligned.get("role_in_flow") or "hint_only",
                "priority": c.get("priority") or aligned.get("priority") or "optional",
                "origin": c.get("origin") or "from_prior",
                "evidence": evidence,
                "align_result": align_result,
                "status": status,
                "from_gap_run": from_gap,
                "badge_zh": "补跑新增" if from_gap else ("已验证" if verified else ("缺口" if status == "open_gap" else "")),
            }
        )
    # 观察有、先验无：附到图谱旁路（不进真实层）
    for c in fmap_caps.values():
        cid = str(c.get("capability_id") or "")
        if not cid or any(n["capability_id"] == cid for n in nodes):
            continue
        if str(c.get("align_result") or "") != "observed_only":
            continue
        nodes.append(
            {
                "capability_id": cid,
                "display": c.get("display") or cid,
                "role_in_flow": c.get("role_in_flow") or "side_op",
                "priority": "optional",
                "origin": "observed",
                "evidence": c.get("evidence") or "seen",
                "align_result": "observed_only",
                "status": "observed_only",
                "from_gap_run": False,
                "badge_zh": "观察新增",
            }
        )

    edges_raw = list(prior_map.get("edges") or []) or list(function_map.get("edges") or [])
    edges: list[dict[str, Any]] = []
    for e in edges_raw:
        if not isinstance(e, dict):
            continue
        fr, to = str(e.get("from") or ""), str(e.get("to") or "")
        if not fr or not to:
            continue
        edges.append({"from": fr, "to": to, "kind": e.get("kind") or "flow"})

    main = [n for n in nodes if n.get("role_in_flow") == "main_chain"]
    side = [n for n in nodes if n.get("role_in_flow") == "side_op"]
    other = [n for n in nodes if n.get("role_in_flow") not in {"main_chain", "side_op"}]
    return {
        "schema_version": "arw.cfm.flow_graph.v1",
        "nodes": nodes,
        "edges": edges,
        "lanes": {
            "main_chain": main,
            "side_op": side,
            "other": other,
        },
        "stats": {
            "total": len(nodes),
            "verified": sum(1 for n in nodes if n.get("status") in {"verified", "verified_gap_run"}),
            "from_gap_run": sum(1 for n in nodes if n.get("from_gap_run")),
            "open_gap": sum(1 for n in nodes if n.get("status") == "open_gap"),
        },
    }

