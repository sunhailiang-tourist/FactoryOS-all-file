# -*- coding: utf-8 -*-
"""
resource_map · Capture Plan 全量耗尽（一次 Job 串行跑完 pending）。

作用：编排层在同一次逆向内循环派发单 op 给捕获层；队内仍一动作一观测。
业务关联：落地-PLAT-FULL-v1.0.1；required 优先；合同失败 deferred 不杀队。
上游：reverse_jobs（checked + ledger/plan 之后）。
下游：run_web_rea_orchestrate（每次仅一 active_op）；plan/ledger 回写。
绝对门禁：永不 raise；关闸 ARW_CAPTURE_DRAIN=0 ≡ 旧行为；写默认跳过（除非 full_capture）。
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Callable

from adapters.rea.scenario_cli_wire import is_contract_failure_reason
from app.features.resource_map.capture_plan import (
    is_write_op,
    mark_op_status,
    select_active_op,
)
from app.features.resource_map.checklist import is_full_fire_enabled, normalize_capture_mode


def _env_truthy(name: str, default: str = "0") -> bool:
    raw = str(os.environ.get(name, default) or default).strip().lower()
    return raw in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = str(os.environ.get(name, "") or "").strip()
    if raw.isdigit():
        return int(raw)
    return default


def is_drain_enabled() -> bool:
    """功能：是否一次 Job 耗尽队列；默认开。"""
    return _env_truthy("ARW_CAPTURE_DRAIN", "1")


def allow_writes(*, capture_mode: str | None = None) -> bool:
    """
    功能：是否允许写/导出类进入主动 scenario。
    业务含义：full_capture ⇒ 允许；否则仅显式 env=1。
    """
    if normalize_capture_mode(capture_mode) == "full_capture" or is_full_fire_enabled(
        capture_mode=capture_mode
    ):
        return True
    return _env_truthy("ARW_WEB_REA_ALLOW_WRITES", "0")


_CONTRACT_OR_LOCATE = frozenset(
    {
        "locator_kind_unsupported",
        "locate_failed",
        "invalid_request",
        "exit:1",
        "no_selector",
        "locate_failed",
        "scenario_schema_mismatch",
        "scenario_skip",
    }
)


def _is_non_fatal_capture_reason(reason: str) -> bool:
    r = str(reason or "").strip()
    if not r:
        return False
    if r in _CONTRACT_OR_LOCATE:
        return True
    if is_contract_failure_reason(r):
        return True
    low = r.lower()
    return any(x in low for x in _CONTRACT_OR_LOCATE)


def drain_capture_queue(
    *,
    leaf_dir: Path,
    plan: dict[str, Any],
    run_one_op: Callable[[str, dict[str, Any]], dict[str, Any]],
    gold_min: int = 2,
    on_progress: Callable[[dict[str, Any]], None] | None = None,
    capture_mode: str | None = None,
    required_total: int | None = None,
) -> dict[str, Any]:
    """
    功能：串行耗尽 pending；每轮 run_one_op(op_id, plan) 一次。
    返回：drain 报告；永不 raise。
    """
    mode = normalize_capture_mode(capture_mode)
    writes_ok = allow_writes(capture_mode=mode)
    report: dict[str, Any] = {
        "enabled": True,
        "attempted": 0,
        "captured": 0,
        "failed": 0,
        "skipped": 0,
        "deferred": 0,
        "stopped_reason": None,
        "remaining_pending": 0,
        "allow_writes": writes_ok,
        "capture_mode": mode,
        "ops": [],
    }
    try:
        if not is_drain_enabled():
            report["enabled"] = False
            report["stopped_reason"] = "drain_disabled"
            return report

        leaf = Path(leaf_dir)
        req_n = int(required_total or 0)
        default_max = max(20, req_n + 5) if mode == "full_capture" else 20
        max_ops = max(1, _env_int("ARW_CAPTURE_DRAIN_MAX_OPS", default_max))
        if mode == "full_capture" and req_n > 0:
            max_ops = max(max_ops, req_n)
        budget = max(30, _env_int("ARW_CAPTURE_DRAIN_BUDGET_SEC", 900))
        max_fails = max(1, _env_int("ARW_CAPTURE_DRAIN_MAX_FAILS", 3))
        stop_on_no_sel = _env_truthy("ARW_CAPTURE_DRAIN_STOP_ON_NO_SELECTOR", "0")
        t0 = time.monotonic()
        consec_fail = 0
        plan_cur = dict(plan or {})

        while report["attempted"] < max_ops:
            if time.monotonic() - t0 >= budget:
                report["stopped_reason"] = "budget_exhausted"
                break

            active = select_active_op(plan_cur)
            if not active:
                report["stopped_reason"] = None
                break

            oid = str(active.get("op_id") or "").strip()
            if not oid:
                plan_cur = mark_op_status(
                    plan_cur, op_id="unknown", status="skipped", reason="empty_op_id", leaf_dir=leaf
                )
                report["skipped"] += 1
                continue

            if is_write_op(active) and not writes_ok:
                plan_cur = mark_op_status(
                    plan_cur,
                    op_id=oid,
                    status="skipped",
                    reason="writes_not_authorized",
                    leaf_dir=leaf,
                )
                report["skipped"] += 1
                report["ops"].append({"op_id": oid, "status": "skipped", "reason": "writes_not_authorized"})
                if on_progress:
                    on_progress({"op_id": oid, "status": "skipped", "reason": "writes_not_authorized"})
                continue

            plan_cur = mark_op_status(plan_cur, op_id=oid, status="running", leaf_dir=leaf)
            report["attempted"] += 1
            if on_progress:
                on_progress(
                    {
                        "op_id": oid,
                        "status": "running",
                        "attempted": report["attempted"],
                        "max_ops": max_ops,
                    }
                )

            try:
                one = run_one_op(oid, plan_cur)
            except Exception as exc:  # noqa: BLE001
                one = {"ok": False, "reason": f"run_one_exception:{type(exc).__name__}"}

            if not isinstance(one, dict):
                one = {"ok": False, "reason": "invalid_run_one_result"}

            per = one.get("per_op") if isinstance(one.get("per_op"), dict) else {}
            reason = str(one.get("reason") or per.get("reason") or "")
            if one.get("skipped"):
                status = "skipped"
                report["skipped"] += 1
                consec_fail = 0
            elif bool(one.get("ok")) and bool(per.get("ok", one.get("ok"))):
                status = "captured"
                report["captured"] += 1
                consec_fail = 0
            elif _is_non_fatal_capture_reason(reason):
                status = "deferred"
                report["deferred"] += 1
                # 合同/locate 失败不计入杀队熔断
                consec_fail = 0
                if not reason:
                    reason = "deferred_contract_or_locate"
            else:
                status = "failed"
                report["failed"] += 1
                consec_fail += 1
                if not reason:
                    reason = "capture_failed"
                if stop_on_no_sel and reason in {"no_selector", "scenario_schema_mismatch"}:
                    plan_cur = mark_op_status(
                        plan_cur,
                        op_id=oid,
                        status="failed",
                        reason=reason,
                        leaf_dir=leaf,
                    )
                    report["ops"].append({"op_id": oid, "status": status, "reason": reason})
                    report["stopped_reason"] = "stop_on_no_selector"
                    break

            gold_n = int(per.get("gold") or 0)
            bind_n = int(per.get("bindings") or 0)
            plan_cur = mark_op_status(
                plan_cur,
                op_id=oid,
                status=status,
                scenario_path=str(per.get("scenario_path") or "") or None,
                binding_ok=bind_n > 0,
                gold_ok=gold_n >= int(gold_min),
                reason=reason if status != "captured" else "",
                leaf_dir=leaf,
            )
            report["ops"].append(
                {
                    "op_id": oid,
                    "status": status,
                    "reason": reason,
                    "gold": gold_n,
                    "bindings": bind_n,
                    "lane": active.get("lane"),
                }
            )
            if on_progress:
                on_progress({"op_id": oid, "status": status, "reason": reason})

            if consec_fail >= max_fails:
                report["stopped_reason"] = "max_consecutive_fails"
                break

        pending_n = sum(
            1
            for q in (plan_cur.get("queue") or [])
            if isinstance(q, dict) and q.get("status") in {"pending", "running"}
        )
        report["remaining_pending"] = pending_n
        report["plan"] = plan_cur
        if report["stopped_reason"] is None and pending_n == 0:
            report["stopped_reason"] = "queue_exhausted"
        return report
    except Exception as exc:  # noqa: BLE001
        report["stopped_reason"] = f"drain_error:{type(exc).__name__}"
        report["error"] = type(exc).__name__
        return report


__all__ = ["allow_writes", "drain_capture_queue", "is_drain_enabled"]
