# -*- coding: utf-8 -*-
"""
resource_map · Capture Plan（一动作一观测取证队列）。

作用：按 ledger 建队/续捕；保证同时 running≤1；read_before_write 排序。
业务关联：FD-v1.2.2 §3；REA-场景合同闸与主动捕获可靠化-FD。
上游：gap_ledger；reverse_jobs（checked 后）。
下游：web_orchestrate(active_op)；ledger 回写。
关联文档：REA-平台通用逆向闭环-功能开发技术文档-FD-v1.0。
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.rea.scenario_cli_wire import is_contract_failure_reason
from app.features.resource_map.pack import atomic_write_json, out_dir_for_leaf

SCHEMA = "arw.resource_map.capture_plan.v1"
STATUSES = frozenset({"pending", "running", "captured", "failed", "skipped", "deferred"})

_READ_RE = re.compile(r"(lookup|view|query|查询|查看|列表|list|read|get)", re.I)
_WRITE_RE = re.compile(
    r"(save|submit|delete|export|draft|entry|分录|保存|提交|删除|导出|新增|修改|写入)",
    re.I,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def plan_path_for_leaf(leaf_dir: Path) -> Path:
    """功能：捕获计划.json 路径。"""
    from app.platform.workspace import LEAF_CAPTURE_PLAN_FILENAME

    return out_dir_for_leaf(leaf_dir) / LEAF_CAPTURE_PLAN_FILENAME


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def is_write_op(op: dict[str, Any] | None) -> bool:
    """
    功能：判定是否写/导出类 op（用于 drain 写授权闸）。
    业务含义：默认不自动跑写；仅 allow_writes 时执行。
    """
    if not isinstance(op, dict):
        return False
    blob = f"{op.get('op_id') or ''} {op.get('title') or ''}"
    return bool(_WRITE_RE.search(blob))


def _rank_op(op: dict[str, Any]) -> tuple[int, int, str]:
    """
    功能：排序键 = lane(required先) → read/other/write → op_id。
    业务含义：optional 目录洪水不得抢 required 调度（CI-B/D）。
    """
    oid = str(op.get("op_id") or "")
    title = str(op.get("title") or "")
    blob = f"{oid} {title}"
    lane = str(op.get("lane") or "").strip().lower()
    lane_band = 0 if lane == "required" or op.get("required") is True else 1
    if _READ_RE.search(blob):
        rw_band = 0
    elif _WRITE_RE.search(blob):
        rw_band = 2
    else:
        rw_band = 1
    return (lane_band, rw_band, oid.lower())


def _should_enqueue(op: dict[str, Any]) -> tuple[bool, str]:
    """返回 (入队?, skip_reason)。"""
    if op.get("unit_status") == "unit_verified" and op.get("has_gold"):
        return False, "already_verified"
    next_action = str(op.get("next_action") or "")
    if next_action in {"capture_scenario", "recapture"}:
        return True, ""
    if not op.get("has_binding"):
        return True, ""
    return False, "not_needed"


def _env_force_reset() -> bool:
    return str(os.environ.get("ARW_CAPTURE_PLAN_RESET", "") or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _env_requeue_contract_failed() -> bool:
    """功能：合同类 failed 是否在 ensure 时重入 pending；默认开。"""
    raw = str(os.environ.get("ARW_CAPTURE_REQUEUE_CONTRACT_FAILED", "1") or "1").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _maybe_requeue_contract_failed(row: dict[str, Any]) -> dict[str, Any]:
    """
    功能：合同/入参类失败重置为 pending，避免适配器修复后队列永久冻死。
    业务含义：不碰 captured；非合同 failed 默认保留。
    """
    out = dict(row)
    if not _env_requeue_contract_failed():
        return out
    if str(out.get("status") or "") != "failed":
        return out
    if not is_contract_failure_reason(str(out.get("reason") or "")):
        return out
    out["status"] = "pending"
    out["reason"] = "requeued_contract_failure"
    out["scenario_path"] = None
    out["har_path"] = None
    out["binding_ok"] = False
    out["gold_ok"] = False
    return out


def ensure_capture_plan(
    *,
    leaf_dir: Path,
    ledger: dict,
    force_reset: bool = False,
) -> dict[str, Any]:
    """
    功能：读或建 捕获计划.json；续捕保留 captured；返回 plan dict。
    业务含义：一动作一观测队列；catalog 空 ledger → 空 queue 合法。
    """
    try:
        leaf = Path(leaf_dir)
        path = plan_path_for_leaf(leaf)
        reset = bool(force_reset) or _env_force_reset()
        existing = None if reset else _read_json(path)
        ops = [o for o in (ledger.get("ops") or []) if isinstance(o, dict)]

        by_existing: dict[str, dict[str, Any]] = {}
        if isinstance(existing, dict):
            for item in existing.get("queue") or []:
                if isinstance(item, dict) and item.get("op_id"):
                    by_existing[str(item["op_id"])] = dict(item)

        candidates: list[dict[str, Any]] = []
        for op in ops:
            ok, skip_reason = _should_enqueue(op)
            oid = str(op.get("op_id") or "").strip()
            if not oid:
                continue
            if oid in by_existing and by_existing[oid].get("status") in {"captured", "running", "failed", "skipped"}:
                # 续捕：保留终态/路径；合同类 failed 可重入 pending
                row = _maybe_requeue_contract_failed(dict(by_existing[oid]))
                row["title"] = str(op.get("title") or row.get("title") or oid)
                candidates.append(row)
                continue
            if not ok:
                if skip_reason == "already_verified":
                    candidates.append(
                        {
                            "seq": 0,
                            "op_id": oid,
                            "title": str(op.get("title") or oid),
                            "status": "skipped",
                            "scenario_path": None,
                            "har_path": None,
                            "binding_ok": True,
                            "gold_ok": True,
                            "reason": skip_reason,
                        }
                    )
                continue
            prev = by_existing.get(oid) or {}
            lane = str(op.get("lane") or ("required" if op.get("required") else "optional"))
            candidates.append(
                {
                    "seq": 0,
                    "op_id": oid,
                    "title": str(op.get("title") or oid),
                    "status": str(prev.get("status") or "pending"),
                    "scenario_path": prev.get("scenario_path"),
                    "har_path": prev.get("har_path"),
                    "binding_ok": bool(prev.get("binding_ok")),
                    "gold_ok": bool(prev.get("gold_ok")),
                    "reason": str(prev.get("reason") or ""),
                    "lane": lane,
                    "required": bool(op.get("required") if "required" in op else lane == "required"),
                    "_rank": _rank_op({**op, "lane": lane}),
                }
            )

        # 稳定排序：read → other → write；同级 op_id
        pending_like = [c for c in candidates if c.get("status") in {"pending", "running"} or "_rank" in c]
        terminal = [c for c in candidates if c.get("status") in {"captured", "failed", "skipped"} and "_rank" not in c]
        pending_like.sort(key=lambda c: c.get("_rank") or _rank_op(c))
        queue: list[dict[str, Any]] = []
        seq = 1
        for c in pending_like + terminal:
            c = dict(c)
            c.pop("_rank", None)
            if c.get("status") not in STATUSES:
                c["status"] = "pending"
            c["seq"] = seq
            seq += 1
            queue.append(c)

        # 至多一个 running：若多个，仅保留 seq 最小
        running = [q for q in queue if q.get("status") == "running"]
        if len(running) > 1:
            keep = min(running, key=lambda x: int(x.get("seq") or 0))
            for q in queue:
                if q.get("status") == "running" and q.get("op_id") != keep.get("op_id"):
                    q["status"] = "pending"
                    q["reason"] = "demoted_extra_running"

        active_seq = None
        for q in queue:
            if q.get("status") == "running":
                active_seq = q.get("seq")
                break

        plan = {
            "schema": SCHEMA,
            "updated_at": _utc_now(),
            "policy": {
                "one_action_one_observe": True,
                "read_before_write": True,
            },
            "queue": queue,
            "active_seq": active_seq,
        }
        atomic_write_json(path, plan)
        plan["path"] = str(path)
        return plan
    except Exception as exc:  # noqa: BLE001
        return {
            "schema": SCHEMA,
            "updated_at": _utc_now(),
            "policy": {"one_action_one_observe": True, "read_before_write": True},
            "queue": [],
            "active_seq": None,
            "ok": False,
            "reason": f"capture_plan_error:{type(exc).__name__}",
        }


def select_active_op(plan: dict) -> dict | None:
    """
    功能：返回唯一应 running 的 queue 项；已有 running 直接返回；
    否则优先 required 的 pending，再 optional（可用 ARW_CAPTURE_OPTIONAL=0 跳过 optional）。
    """
    if not isinstance(plan, dict):
        return None
    queue = [q for q in (plan.get("queue") or []) if isinstance(q, dict)]
    for q in queue:
        if q.get("status") == "running":
            return q
    allow_optional = str(os.environ.get("ARW_CAPTURE_OPTIONAL", "1") or "1").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }
    pending = [q for q in queue if q.get("status") == "pending"]
    pending.sort(key=lambda x: (_rank_op(x), int(x.get("seq") or 0)))
    for q in pending:
        lane = str(q.get("lane") or "").strip().lower()
        if lane == "optional" or (q.get("required") is False):
            if not allow_optional:
                continue
            # 若仍有 required pending，先不碰 optional
            if any(
                (str(p.get("lane") or "") == "required" or p.get("required") is True)
                and p.get("status") == "pending"
                for p in queue
            ):
                continue
        return q
    return None


def mark_op_status(
    plan: dict,
    *,
    op_id: str,
    status: str,
    scenario_path: str | None = None,
    har_path: str | None = None,
    binding_ok: bool | None = None,
    gold_ok: bool | None = None,
    reason: str = "",
    leaf_dir: Path | None = None,
) -> dict:
    """
    功能：推进状态；保证 running 至多 1 个；可选落盘。
    """
    plan = dict(plan or {})
    oid = str(op_id or "").strip()
    st = str(status or "").strip()
    if st not in STATUSES:
        st = "failed"
        reason = reason or "invalid_status"
    queue = [dict(q) for q in (plan.get("queue") or []) if isinstance(q, dict)]
    if st == "running":
        for q in queue:
            if q.get("status") == "running" and str(q.get("op_id")) != oid:
                q["status"] = "pending"
                q["reason"] = "demoted_extra_running"
    found = False
    for q in queue:
        if str(q.get("op_id")) != oid:
            continue
        found = True
        q["status"] = st
        if scenario_path is not None:
            q["scenario_path"] = scenario_path
        if har_path is not None:
            q["har_path"] = har_path
        if binding_ok is not None:
            q["binding_ok"] = bool(binding_ok)
        if gold_ok is not None:
            q["gold_ok"] = bool(gold_ok)
        if reason:
            q["reason"] = reason
        if st == "running":
            plan["active_seq"] = q.get("seq")
        break
    if not found and oid:
        queue.append(
            {
                "seq": len(queue) + 1,
                "op_id": oid,
                "title": oid,
                "status": st,
                "scenario_path": scenario_path,
                "har_path": har_path,
                "binding_ok": bool(binding_ok) if binding_ok is not None else False,
                "gold_ok": bool(gold_ok) if gold_ok is not None else False,
                "reason": reason,
            }
        )
        if st == "running":
            plan["active_seq"] = queue[-1]["seq"]
    if st != "running":
        still = next((q for q in queue if q.get("status") == "running"), None)
        plan["active_seq"] = still.get("seq") if still else None
    plan["queue"] = queue
    plan["updated_at"] = _utc_now()
    plan["schema"] = SCHEMA
    if leaf_dir is not None:
        out = plan_path_for_leaf(Path(leaf_dir))
        atomic_write_json(out, {k: v for k, v in plan.items() if k != "path"})
        plan["path"] = str(out)
    return plan


__all__ = [
    "SCHEMA",
    "ensure_capture_plan",
    "is_write_op",
    "mark_op_status",
    "plan_path_for_leaf",
    "select_active_op",
]
