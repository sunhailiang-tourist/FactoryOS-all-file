#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CI 全流程节点数据跟踪（禁捏造）。

对样例叶触发 full_capture 逆向，按节点读取：
  N0 环境/Infra · N1 Job 启动 · N2 盘面输入（flow/checklist/plan）
  N3 drain 计数 · N4 每 op locate/skip/scenario · N5 印证包/采后印证
  N6 bindings/units · N7 Agent-prior 对接字段 · N8 结案/G1
每步只写磁盘/API 实读字段，不 invent。

输出：工作区 meta 下 JSON 报告 + stdout。
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parent / "工作区-workspace"
LEAF = WS / "项目组" / "金蝶云星空" / "系统模块" / "公共资料" / "员工任岗"
OUT = WS / "meta" / "ci_full_flow_node_trace"
API = os.environ.get("ARW_API_BASE", "http://127.0.0.1:8787").rstrip("/")
ACTOR = os.environ.get("ARW_ACTOR_ID", "actor_biz")
PROJECT_ID = os.environ.get("ARW_PROJECT_ID", "c4551af4-75ad-453d-9532-b06f4a4ed06d")
NODE_ID = os.environ.get("ARW_NODE_ID", "9a6a3801-efe9-45fc-b5dc-ef4c3d24b607")

TRACE: dict[str, Any] = {
    "schema": "arw.ci.full_flow_node_trace.v1",
    "started_at": datetime.now(timezone.utc).isoformat(),
    "nodes": {},
    "verdicts": [],
}


def _v(node: str, ok: bool | None, msg: str, evidence: Any = None) -> None:
    TRACE["verdicts"].append(
        {"node": node, "ok": ok, "msg": msg, "evidence": evidence}
    )
    flag = "PASS" if ok is True else ("FAIL" if ok is False else "INFO")
    print(f"  [{flag}] {node}: {msg}")


def _http(method: str, path: str, body: dict | None = None, timeout: float = 120.0) -> dict[str, Any]:
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json", "X-Actor-Id": ACTOR, "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"code": f"HTTP_{exc.code}", "message": raw[:400]}
    except Exception as exc:  # noqa: BLE001
        return {"code": "ARW_HTTP_ERROR", "message": f"{type(exc).__name__}:{exc}"}


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"_read_error": type(exc).__name__, "path": str(path)}


def node0_env() -> None:
    print("=== N0 环境 / Infra ===")
    sys.path.insert(0, str(ROOT))
    os.chdir(ROOT)
    from adapters.rea.web_orchestrate import check_capture_infra
    from adapters.rea.local_config import load_rea_local

    env_keys = [
        "ARW_CAPTURE_DRAIN",
        "ARW_WEB_REA_ALLOW_WRITES",
        "ARW_WEB_REA_DEEP",
        "ARW_WEB_REA_CDP",
        "ARW_WEB_REA_ENABLED",
        "ARW_WEB_REA_TIERS",
        "ARW_CAPTURE_DRAIN_MAX_OPS",
        "ARW_CAPTURE_DRAIN_BUDGET_SEC",
    ]
    env_snap = {k: os.environ.get(k) for k in env_keys}
    cfg = load_rea_local()
    infra = check_capture_infra(
        base_url="http://58.210.201.106:8090/k3cloud",
        project_id=PROJECT_ID,
    )
    # platform generic check: locate module exists
    locate_path = ROOT / "adapters" / "rea" / "locate_before_click.py"
    TRACE["nodes"]["N0"] = {
        "env": env_snap,
        "rea_local": {k: cfg.get(k) for k in ("rea_bin", "cdp_endpoint", "prefer_connect", "scenario_enabled")},
        "infra": infra,
        "locate_module_exists": locate_path.is_file(),
        "api_docs": _http("GET", "/docs").get("code") or "non_json_ok_if_reachable",
    }
    try:
        code = urllib.request.urlopen(f"{API}/docs", timeout=5).status
        _v("N0", code == 200, f"API docs HTTP {code}")
    except Exception as exc:  # noqa: BLE001
        _v("N0", False, f"API 不可达 {exc}")
    _v("N0", bool(infra.get("ok")), f"InfraGate ok={infra.get('ok')} reason={infra.get('reason')} target={infra.get('target_id')}", infra)
    _v("N0", locate_path.is_file(), f"locate_before_click 模块存在={locate_path.is_file()}")


def node1_start_job() -> str:
    print("=== N1 启动 full_capture ===")
    body = {"async": True, "capture_mode": "full_capture"}
    started = _http("POST", f"/api/v1/projects/{PROJECT_ID}/nodes/{NODE_ID}/reverse", body)
    data = started.get("data") if isinstance(started.get("data"), dict) else {}
    job_id = str(data.get("job_id") or "")
    TRACE["nodes"]["N1"] = {"start_response_code": started.get("code"), "job_id": job_id, "status": data.get("status")}
    _v("N1", started.get("code") == "ARW_OK" and bool(job_id), f"code={started.get('code')} job_id={job_id}", TRACE["nodes"]["N1"])
    return job_id


def node_poll(job_id: str, timeout_sec: int = 900) -> dict[str, Any]:
    print("=== N1b 轮询至终态 ===")
    last: dict[str, Any] = {}
    t0 = time.time()
    samples: list[dict[str, Any]] = []
    while time.time() - t0 < timeout_sec:
        snap = _http("GET", f"/api/v1/projects/jobs/{job_id}", timeout=30)
        last = snap.get("data") if isinstance(snap.get("data"), dict) else {}
        st = str(last.get("status") or "")
        result = last.get("result") if isinstance(last.get("result"), dict) else {}
        art = result.get("artifacts") if isinstance(result.get("artifacts"), dict) else {}
        sample = {
            "t": round(time.time() - t0, 1),
            "status": st,
            "capture_mode": art.get("capture_mode"),
            "infra_ok": art.get("infra_ok"),
            "attempted": art.get("attempted"),
            "captured": art.get("captured"),
            "deferred": art.get("deferred"),
            "failed": art.get("failed"),
            "drain_stopped_reason": art.get("drain_stopped_reason"),
            "blocked_n": len(art.get("blocked_ops") or []) if isinstance(art.get("blocked_ops"), list) else None,
        }
        samples.append(sample)
        print(f"  poll {sample}")
        if st and st not in {"running", "queued", "pending"}:
            break
        time.sleep(4)
    TRACE["nodes"]["N1b"] = {"final_status": last.get("status"), "poll_samples": samples[-12:], "result_keys": list((last.get("result") or {}).keys()) if isinstance(last.get("result"), dict) else []}
    _v("N1b", str(last.get("status") or "") not in {"", "running", "queued"}, f"终态 status={last.get('status')}")
    return last


def analyze_disk_and_job(last: dict[str, Any]) -> None:
    print("=== N2–N8 盘面 / Job 实读 ===")
    result = last.get("result") if isinstance(last.get("result"), dict) else {}
    art = result.get("artifacts") if isinstance(result.get("artifacts"), dict) else {}

    flow = _read_json(LEAF / "R1" / "business_flow.json")
    plan = _read_json(LEAF / "先验" / "资源图" / "v1" / "捕获计划.json")
    ledger = _read_json(LEAF / "先验" / "资源图" / "v1" / "缺口台账.json")
    pack = _read_json(LEAF / "先验" / "印证包" / "v1.json")
    report = _read_json(LEAF / "R1" / "web_rea" / "v1" / "report.json")
    bindings = _read_json(LEAF / "R1" / "unit_bindings.json")

    # N2 inputs
    queue = (plan or {}).get("queue") if isinstance(plan, dict) else None
    queue = queue if isinstance(queue, list) else []
    by_st: dict[str, int] = {}
    for q in queue:
        if isinstance(q, dict):
            by_st[str(q.get("status") or "?")] = by_st.get(str(q.get("status") or "?"), 0) + 1
    TRACE["nodes"]["N2_inputs"] = {
        "leaf": str(LEAF),
        "flow_present": isinstance(flow, dict),
        "flow_nodes": len((flow or {}).get("nodes") or []) if isinstance(flow, dict) else 0,
        "flow_side_ops": len((flow or {}).get("side_ops") or []) if isinstance(flow, dict) else 0,
        "plan_queue_len": len(queue),
        "plan_by_status": by_st,
        "ledger_ops": len((ledger or {}).get("ops") or []) if isinstance(ledger, dict) else 0,
        "ledger_summary": (ledger or {}).get("summary") if isinstance(ledger, dict) else None,
    }
    _v(
        "N2",
        isinstance(flow, dict) and len(queue) > 0,
        f"flow_nodes={TRACE['nodes']['N2_inputs']['flow_nodes']} side_ops={TRACE['nodes']['N2_inputs']['flow_side_ops']} queue={len(queue)} by_status={by_st}",
        TRACE["nodes"]["N2_inputs"],
    )

    # N3 drain counters from job artifacts (source of truth for this run)
    TRACE["nodes"]["N3_drain"] = {
        "capture_mode": art.get("capture_mode"),
        "infra_ok": art.get("infra_ok"),
        "infra": art.get("infra"),
        "required_total": art.get("required_total"),
        "attempted": art.get("attempted"),
        "captured": art.get("captured"),
        "deferred": art.get("deferred"),
        "failed": art.get("failed"),
        "drain_stopped_reason": art.get("drain_stopped_reason"),
        "capture_drain": art.get("capture_drain"),
        "capture_fallback_reason": art.get("capture_fallback_reason"),
    }
    _v(
        "N3",
        art.get("capture_mode") == "full_capture" and art.get("infra_ok") is True,
        f"mode={art.get('capture_mode')} infra_ok={art.get('infra_ok')} attempted={art.get('attempted')} captured={art.get('captured')} deferred={art.get('deferred')} failed={art.get('failed')} stop={art.get('drain_stopped_reason')}",
        TRACE["nodes"]["N3_drain"],
    )

    # N4 per-op locate/skip
    scen_root = LEAF / "R1" / "web_rea" / "v1" / "scenarios"
    per_op: list[dict[str, Any]] = []
    if scen_root.is_dir():
        for d in sorted(scen_root.iterdir()):
            if not d.is_dir():
                continue
            locate = _read_json(d / "locate.json")
            skip = _read_json(d / "skip.json") or _read_json(d / "scenario.skip.json")
            files = [p.name for p in d.iterdir() if p.is_file()]
            per_op.append(
                {
                    "op_id": d.name,
                    "files": files,
                    "locate_ok": (locate or {}).get("ok") if isinstance(locate, dict) else None,
                    "locate_reason": (locate or {}).get("reason") if isinstance(locate, dict) else None,
                    "locate_upgraded": (locate or {}).get("upgraded") if isinstance(locate, dict) else None,
                    "skip_reason": (skip or {}).get("reason") if isinstance(skip, dict) else None,
                }
            )
    locate_ok_n = sum(1 for x in per_op if x.get("locate_ok") is True)
    locate_fail_n = sum(1 for x in per_op if x.get("locate_ok") is False)
    TRACE["nodes"]["N4_per_op"] = {
        "scenario_dirs": len(per_op),
        "locate_ok": locate_ok_n,
        "locate_fail": locate_fail_n,
        "ops": per_op,
    }
    _v(
        "N4",
        len(per_op) > 0,
        f"scenario_dirs={len(per_op)} locate_ok={locate_ok_n} locate_fail={locate_fail_n}",
        {"sample": per_op[:8]},
    )

    # N5 corroboration
    corr_dir = LEAF / "R1" / "web_rea" / "v1" / "corroboration"
    corr_files = list(corr_dir.glob("*.json")) if corr_dir.is_dir() else []
    TRACE["nodes"]["N5_corroboration"] = {
        "pack_present": isinstance(pack, dict),
        "pack_openapi": (pack or {}).get("openapi", {}).get("status") if isinstance(pack, dict) and isinstance(pack.get("openapi"), dict) else None,
        "pack_sql": (pack or {}).get("sql", {}).get("status") if isinstance(pack, dict) and isinstance(pack.get("sql"), dict) else None,
        "corr_file_count": len(corr_files),
        "corr_names": [p.name for p in corr_files[:30]],
        "job_corroboration_summary": art.get("corroboration_summary"),
        "report_reasons": (report or {}).get("reasons") if isinstance(report, dict) else None,
        "bindings_projected": (report or {}).get("bindings_projected") if isinstance(report, dict) else None,
    }
    _v(
        "N5",
        isinstance(pack, dict) or len(corr_files) > 0,
        f"pack={isinstance(pack, dict)} corr_files={len(corr_files)} summary={art.get('corroboration_summary')}",
        TRACE["nodes"]["N5_corroboration"],
    )

    # N6 bindings / units
    bind_n = 0
    if isinstance(bindings, dict):
        units = bindings.get("units") or bindings.get("bindings") or bindings
        if isinstance(units, list):
            bind_n = len(units)
        elif isinstance(units, dict):
            bind_n = len(units)
    TRACE["nodes"]["N6_bindings"] = {
        "unit_bindings_present": bindings is not None,
        "binding_count_approx": bind_n,
        "units_summary": art.get("units_summary"),
        "capability_units_path": art.get("capability_units"),
    }
    _v("N6", True, f"bindings_present={bindings is not None} approx_count={bind_n} units_summary={art.get('units_summary')}", TRACE["nodes"]["N6_bindings"])

    # N7 Agent/prior 对接（只读盘面字段，不编造对接成功）
    prior_hints = []
    if scen_root.is_dir():
        for d in scen_root.iterdir():
            if d.is_dir() and (d / "prior_hints.json").is_file():
                prior_hints.append(d.name)
    TRACE["nodes"]["N7_agent_prior"] = {
        "corroboration_pack_path": art.get("corroboration_path"),
        "corroboration_pack_meta": art.get("corroboration_pack"),
        "ops_with_prior_hints": prior_hints[:40],
        "prior_hints_count": len(prior_hints),
        "forbid_note": "印证不得免证写 binding；以 skip/locate/captured 为准",
    }
    _v(
        "N7",
        art.get("corroboration_path") not in (None, "", "skipped") or len(prior_hints) > 0 or isinstance(pack, dict),
        f"pack_path={art.get('corroboration_path')} prior_hints_ops={len(prior_hints)}",
        TRACE["nodes"]["N7_agent_prior"],
    )

    # N8 G1 / closure honesty
    g1 = [
        "capture_mode",
        "infra_ok",
        "required_total",
        "attempted",
        "captured",
        "deferred",
        "failed",
        "blocked_ops",
        "corroboration_summary",
        "drain_stopped_reason",
    ]
    present = [k for k in g1 if k in art]
    missing = [k for k in g1 if k not in art]
    pending = [q for q in queue if isinstance(q, dict) and q.get("status") in {"pending", "running"}]
    captured_q = [q for q in queue if isinstance(q, dict) and q.get("status") == "captured"]
    TRACE["nodes"]["N8_closure"] = {
        "g1_present": present,
        "g1_missing": missing,
        "blocked_ops": art.get("blocked_ops"),
        "job_status": last.get("status"),
        "blockers": result.get("blockers"),
        "pending_ops": [q.get("op_id") for q in pending],
        "captured_ops": [q.get("op_id") for q in captured_q],
        "live_verify": _read_json(LEAF / "R5" / "live_verify.json"),
    }
    _v("N8", len(missing) == 0, f"G1 missing={missing} pending={len(pending)} captured_ops={len(captured_q)} status={last.get('status')}", {"missing": missing, "pending": TRACE["nodes"]["N8_closure"]["pending_ops"][:12]})

    # 平台通用抽检：核心文件无厂商 path
    bad = []
    for rel in (
        "adapters/rea/locate_before_click.py",
        "app/features/resource_map/checklist.py",
        "app/features/resource_map/drain_capture_queue.py",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for needle in ("/k3cloud/", "DynamicFormService", "BD_NEWSTAFF", "金蝶"):
            if needle in text:
                bad.append(f"{rel}:{needle}")
    TRACE["nodes"]["N9_platform_generic"] = {"hits": bad}
    _v("N9", len(bad) == 0, f"平台核心专属符号 hits={bad}")


def final_verdict() -> int:
    print("=== 总判定（仅基于上述实读） ===")
    fails = [v for v in TRACE["verdicts"] if v.get("ok") is False]
    n3 = TRACE["nodes"].get("N3_drain") or {}
    n4 = TRACE["nodes"].get("N4_per_op") or {}
    n8 = TRACE["nodes"].get("N8_closure") or {}
    captured = int(n3.get("captured") or 0)
    attempted = int(n3.get("attempted") or 0)
    locate_ok = int(n4.get("locate_ok") or 0)
    pending = n8.get("pending_ops") or []

    summary = {
        "hard_env_ok": not any(v["node"] == "N0" and v.get("ok") is False for v in TRACE["verdicts"]),
        "job_finished": str((TRACE["nodes"].get("N1b") or {}).get("final_status") or "") not in {"", "running", "queued"},
        "full_capture_mode": n3.get("capture_mode") == "full_capture",
        "infra_ok": n3.get("infra_ok") is True,
        "attempted": attempted,
        "captured": captured,
        "locate_ok": locate_ok,
        "pending_remaining": len(pending),
        "g1_complete": not (n8.get("g1_missing") or []),
        "platform_generic": not (TRACE["nodes"].get("N9_platform_generic") or {}).get("hits"),
        "dod_d1_required_all_attempted": attempted > 0 and len(pending) == 0,
        "dod_capture_success_any": captured > 0,
        "fail_verdicts": fails,
    }
    # 诚实总判
    if not summary["hard_env_ok"] or not summary["job_finished"] or not summary["full_capture_mode"]:
        summary["overall"] = "NOT_READY"
        summary["overall_reason"] = "环境/Job/模式未就绪"
    elif not summary["infra_ok"]:
        summary["overall"] = "INFRA_BLOCKED"
        summary["overall_reason"] = "InfraGate 未通过"
    elif not summary["dod_capture_success_any"]:
        summary["overall"] = "ORCH_LIVE_BUT_ZERO_CAPTURE"
        summary["overall_reason"] = (
            f"编排已跑 attempted={attempted} captured=0 locate_ok={locate_ok}；"
            "页内可点控件未升级成功或目标页无对应按钮（需开单页），不得宣称全量达标"
        )
    elif not summary["dod_d1_required_all_attempted"]:
        summary["overall"] = "PARTIAL"
        summary["overall_reason"] = f"有捕获但仍有 pending={pending[:10]}"
    else:
        summary["overall"] = "DOD_MET_SAMPLE_LEAF"
        summary["overall_reason"] = "样例叶 D1 尝试完整且有捕获（仍非全项目所有叶）"

    TRACE["summary"] = summary
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    OUT.mkdir(parents=True, exist_ok=True)
    out_path = OUT / f"trace-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    TRACE["finished_at"] = datetime.now(timezone.utc).isoformat()
    out_path.write_text(json.dumps(TRACE, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"报告落盘: {out_path}")
    return 0 if summary["overall"] in {"DOD_MET_SAMPLE_LEAF", "PARTIAL"} and summary["hard_env_ok"] else 1


def main() -> int:
    print("=== CI 全流程节点跟踪（实读） ===")
    node0_env()
    job_id = node1_start_job()
    if not job_id:
        return final_verdict()
    last = node_poll(job_id, timeout_sec=int(os.environ.get("ARW_TRACE_TIMEOUT", "900")))
    analyze_disk_and_job(last)
    return final_verdict()


if __name__ == "__main__":
    raise SystemExit(main())
