"""
能力图缺口补跑状态回写 · 一键批次 · 清单结案。

作用：单缺口登记；批次串行/池队列；Job 终态回写；全部跑完写「缺口清单结案」。
业务关联：产品形态=清单可见 → 一键补跑 → 机制有则跑、无则不拦 → 结案判清单属实。
上游：run_cfm_gap_for_node · run_cfm_gaps_batch · run_explore 收尾续跑。
下游：缺口清单 · 缺口补跑/ · 缺口补跑批次.json · 缺口清单结案.json。
关联文档：browser-use缺口补跑三账号Worker池-平台落地方案 v1.1.1 · FD-BU-CFM。
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters.browser_use.cfm_io import (
    CFM_REL,
    FUNCTION_MAP_NAME,
    GAP_BATCH_NAME,
    GAP_RUNS_DIR,
    GAP_SET_NAME,
    GAP_VERDICT_NAME,
    atomic_write_json,
    ensure_cfm_dir,
    read_json,
)
from adapters.browser_use.cfm_leaf_write import leaf_cfm_write_lock
from adapters.browser_use.config import (
    cfm_gap_batch_max,
    cfm_gap_include_ai,
    cfm_gap_max_rounds,
)
from adapters.browser_use.paths import normalize_leaf_dir

_TERMINAL = frozenset(
    {"done", "skipped_no_block", "failed_no_block", "blocked", "cleared"}
)
_NON_TERMINAL = frozenset({"pending", "leased", "running", "failed_retryable"})


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_name(gap_id: str) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", str(gap_id or "gap"), flags=re.UNICODE)
    return (s[:80] or "gap").strip("._")


def _cfm_root(leaf: Path) -> Path:
    return leaf / "browser_use" / "v1" / CFM_REL


def load_gap_batch(leaf_dir: str | Path) -> dict[str, Any] | None:
    """功能：读当前缺口补跑批次（无则 None）。"""
    leaf = normalize_leaf_dir(leaf_dir)
    doc = read_json(_cfm_root(leaf) / GAP_BATCH_NAME)
    return doc if isinstance(doc, dict) else None


def load_gap_verdict(leaf_dir: str | Path) -> dict[str, Any] | None:
    """功能：读缺口清单结案。"""
    leaf = normalize_leaf_dir(leaf_dir)
    doc = read_json(_cfm_root(leaf) / GAP_VERDICT_NAME)
    return doc if isinstance(doc, dict) else None


def list_gap_rows(leaf_dir: str | Path) -> list[dict[str, Any]]:
    """功能：读缺口清单全部行（含 done/running）。"""
    leaf = normalize_leaf_dir(leaf_dir)
    gap_doc = read_json(_cfm_root(leaf) / GAP_SET_NAME) or {}
    return [g for g in (gap_doc.get("gaps") or []) if isinstance(g, dict)]


def list_schedulable_gaps(
    leaf_dir: str | Path,
    *,
    truncate: bool = True,
) -> list[dict[str, Any]]:
    """
    功能：从缺口清单取出可一键调度项（优先级排序）。

    业务含义：默认仅真实层 prior_only；AI 建议须 GAP_INCLUDE_AI。
    truncate=True 时截到 GAP_BATCH_MAX（兼容旧调用）；建批应先 False 再切。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    include_ai = cfm_gap_include_ai()
    out: list[dict[str, Any]] = []
    for g in list_gap_rows(leaf):
        st = str(g.get("schedule_state") or "open")
        if st in {"done", "running", "blocked"}:
            continue
        origin = str(g.get("origin") or "from_prior")
        if origin == "ai_suggested" and not include_ai:
            continue
        out.append(g)
    out.sort(key=lambda x: (0 if x.get("priority") == "required" else 1, str(x.get("gap_id") or "")))
    if truncate:
        return out[: max(1, cfm_gap_batch_max())] if out else []
    return out


def mark_verdict_stale(leaf_dir: str | Path, *, superseded_by: str) -> dict[str, Any] | None:
    """
    功能：新批创建时将旧结案标 stale。

    业务含义：FE 不得把 stale 结案当成本批成功。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    d = ensure_cfm_dir(leaf)
    path = d / GAP_VERDICT_NAME
    doc = read_json(path)
    if not isinstance(doc, dict):
        return None
    doc["stale"] = True
    doc["superseded_by"] = superseded_by
    doc["stale_at"] = _now()
    atomic_write_json(path, doc)
    return doc


def create_gap_batch(
    leaf_dir: str | Path,
    *,
    project_id: str,
    node_id: str,
    gaps: list[dict[str, Any]] | None = None,
    mode: str = "serial",
    pool_k: int = 1,
    write_affinity: bool = True,
    candidates_full: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    功能：创建一键补跑批次（覆盖写盘）；不启动 Job。

    业务含义：快照=可调度全集（可截断）；新批 stale 旧结案；空清单立即结案。
    """
    from adapters.browser_use.cfm_gap_pool import classify_mutate

    leaf = normalize_leaf_dir(leaf_dir)
    d = ensure_cfm_dir(leaf)
    full = candidates_full if candidates_full is not None else list_schedulable_gaps(leaf, truncate=False)
    max_n = max(1, cfm_gap_batch_max())
    selected = gaps if gaps is not None else full[:max_n]
    truncated = len(full) > len(selected)
    omitted = [str(g.get("gap_id") or "") for g in full[len(selected) :]] if truncated else []
    batch_id = f"batch-{uuid.uuid4().hex[:12]}"
    mark_verdict_stale(leaf, superseded_by=batch_id)
    items = []
    for g in selected:
        cid = str(g.get("capability_id") or "")
        display = str(g.get("display") or cid or "")
        items.append(
            {
                "gap_id": str(g.get("gap_id") or ""),
                "capability_id": cid,
                "display": display,
                "priority": g.get("priority") or "optional",
                "origin": g.get("origin") or "from_prior",
                "mutate_class": classify_mutate(cid, display),
                "state": "pending",
                "job_id": None,
                "result": None,
                "skip_reason": None,
                "lease": None,
            }
        )
    snapshot = [str(i["gap_id"]) for i in items]
    batch = {
        "schema_version": "arw.cfm.gap_batch.v1",
        "batch_id": batch_id,
        "status": "running" if items else "completed",
        "mode": mode if mode in {"serial", "pool"} else "serial",
        "pool_k": int(pool_k) if mode == "pool" else 1,
        "write_affinity": bool(write_affinity),
        "enqueue_snapshot": snapshot,
        "list_row_count": len(list_gap_rows(leaf)),
        "schedulable_count": len(full),
        "truncated": truncated,
        "omitted_gap_ids": omitted,
        "project_id": project_id,
        "node_id": node_id,
        "created_at": _now(),
        "finished_at": None if items else _now(),
        "policy_zh": (
            "一键池并行补跑；写亲和；机制不可用则跳过不拦；全终态后写清单结案"
            if mode == "pool"
            else "一键串行补跑；机制不可用则跳过不拦；全部终态后写清单结案"
        ),
        "items": items,
    }
    with leaf_cfm_write_lock(leaf):
        atomic_write_json(d / GAP_BATCH_NAME, batch)
        if not items:
            write_gap_list_verdict(leaf, batch, _locked=True, force=True)
    return batch


def mark_gap_run_started(
    leaf_dir: str | Path,
    *,
    gap_id: str,
    job_id: str,
    capability_id: str | None = None,
    display: str | None = None,
    batch_id: str | None = None,
    lease: dict[str, Any] | None = None,
) -> Path:
    """
    功能：缺口补跑启动登记；更新缺口清单中该条为 running；同步批次项。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    d = ensure_cfm_dir(leaf)
    with leaf_cfm_write_lock(leaf):
        gap_set_path = d / GAP_SET_NAME
        gap_doc = read_json(gap_set_path) or {
            "schema_version": "arw.cfm.gap_set.v1",
            "gaps": [],
            "round": 0,
        }
        gaps = list(gap_doc.get("gaps") or [])
        round_n = int(gap_doc.get("round") or 0)
        for g in gaps:
            if isinstance(g, dict) and str(g.get("gap_id")) == str(gap_id):
                g["schedule_state"] = "running"
                g["active_job_id"] = job_id
                break
        gap_doc["gaps"] = gaps
        gap_doc["updated_at"] = _now()
        atomic_write_json(gap_set_path, gap_doc)

        run_doc = {
            "schema_version": "arw.cfm.gap_run.v1",
            "gap_id": gap_id,
            "capability_id": capability_id,
            "display": display,
            "job_id": job_id,
            "batch_id": batch_id,
            "schedule_state": "running",
            "round": round_n,
            "started_at": _now(),
            "finished_at": None,
            "result": None,
        }
        path = d / GAP_RUNS_DIR / f"{_safe_name(gap_id)}.json"
        atomic_write_json(path, run_doc)

        batch = load_gap_batch(leaf)
        if isinstance(batch, dict) and batch.get("status") == "running":
            if batch_id is None or str(batch.get("batch_id")) == str(batch_id):
                for it in batch.get("items") or []:
                    if isinstance(it, dict) and str(it.get("gap_id")) == str(gap_id):
                        it["state"] = "running"
                        it["job_id"] = job_id
                        if lease:
                            it["lease"] = dict(lease)
                        break
                atomic_write_json(d / GAP_BATCH_NAME, batch)
    return path


def mark_batch_item_skipped(
    leaf_dir: str | Path,
    *,
    gap_id: str,
    reason: str,
    state: str = "skipped_no_block",
) -> dict[str, Any] | None:
    """
    功能：机制不可用/启动失败 → 标记跳过且不拦批次。

    业务含义：恢复清单为 open，继续下一条。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    d = ensure_cfm_dir(leaf)
    batch = load_gap_batch(leaf)
    if not isinstance(batch, dict):
        return None
    for it in batch.get("items") or []:
        if isinstance(it, dict) and str(it.get("gap_id")) == str(gap_id):
            it["state"] = state
            it["skip_reason"] = (reason or "")[:400]
            it["result"] = state
            break
    atomic_write_json(d / GAP_BATCH_NAME, batch)

    gap_set_path = d / GAP_SET_NAME
    gap_doc = read_json(gap_set_path) or {"gaps": []}
    for g in gap_doc.get("gaps") or []:
        if isinstance(g, dict) and str(g.get("gap_id")) == str(gap_id):
            if str(g.get("schedule_state")) == "running":
                g["schedule_state"] = "open"
            g.pop("active_job_id", None)
            g["last_result"] = state
            g["last_skip_reason"] = (reason or "")[:200]
            break
    gap_doc["updated_at"] = _now()
    atomic_write_json(gap_set_path, gap_doc)
    return batch


def finalize_gap_runs_for_job(
    leaf_dir: str | Path,
    *,
    job_id: str,
    function_map: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    功能：摸路 Job 成功结束后，按能力验证结果回写缺口补跑记录与清单状态；同步批次项。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    root = _cfm_root(leaf)
    runs_dir = root / GAP_RUNS_DIR
    if not runs_dir.is_dir():
        return {"updated": 0}

    with leaf_cfm_write_lock(leaf):
        fmap = function_map or read_json(root / FUNCTION_MAP_NAME) or {}
        verified_ids = {
            str(c.get("capability_id"))
            for c in (fmap.get("capabilities") or [])
            if isinstance(c, dict) and c.get("evidence") == "verified_ok"
        }

        gap_set_path = root / GAP_SET_NAME
        gap_doc = read_json(gap_set_path) or {"gaps": [], "round": 0}
        gaps = list(gap_doc.get("gaps") or [])
        max_rounds = cfm_gap_max_rounds()
        updated = 0
        touched_gap_ids: list[str] = []

        for path in runs_dir.glob("*.json"):
            doc = read_json(path)
            if not isinstance(doc, dict):
                continue
            if str(doc.get("job_id") or "") != str(job_id):
                continue
            if str(doc.get("schedule_state") or "") not in {"running", "scheduled"}:
                continue
            cid = str(doc.get("capability_id") or "")
            gap_id = str(doc.get("gap_id") or "")
            ok = cid in verified_ids
            round_n = int(doc.get("round") or 0) + 1
            result = "verified_ok" if ok else "still_open"
            state = "done" if ok else ("blocked" if round_n >= max_rounds else "done")
            doc["schedule_state"] = state
            doc["finished_at"] = _now()
            doc["round"] = round_n
            doc["result"] = result
            atomic_write_json(path, doc)
            touched_gap_ids.append(gap_id)

            new_gaps: list[dict[str, Any]] = []
            for g in gaps:
                if not isinstance(g, dict):
                    continue
                if str(g.get("gap_id")) != gap_id:
                    new_gaps.append(g)
                    continue
                if ok:
                    updated += 1
                    continue
                g["schedule_state"] = "blocked" if round_n >= max_rounds else "open"
                g.pop("active_job_id", None)
                g["last_job_id"] = job_id
                g["last_result"] = result
                g["round"] = round_n
                new_gaps.append(g)
                updated += 1
            gaps = new_gaps

        gap_doc["gaps"] = gaps
        gap_doc["round"] = int(gap_doc.get("round") or 0) + 1
        gap_doc["updated_at"] = _now()
        if gap_set_path.parent.is_dir():
            atomic_write_json(gap_set_path, gap_doc)

        batch = load_gap_batch(leaf)
        if isinstance(batch, dict) and batch.get("status") == "running":
            for it in batch.get("items") or []:
                if not isinstance(it, dict):
                    continue
                if str(it.get("job_id") or "") != str(job_id) and str(it.get("gap_id")) not in touched_gap_ids:
                    continue
                if str(it.get("state")) != "running" and str(it.get("job_id") or "") != str(job_id):
                    continue
                cid = str(it.get("capability_id") or "")
                if cid in verified_ids:
                    it["state"] = "cleared"
                    it["result"] = "verified_ok"
                else:
                    it["state"] = "done"
                    it["result"] = "still_open"
            atomic_write_json(root / GAP_BATCH_NAME, batch)

    return {"updated": updated, "open_gaps": len(gaps), "touched_gap_ids": touched_gap_ids}


def mark_gap_job_failed_no_block(
    leaf_dir: str | Path,
    *,
    job_id: str,
    reason: str,
) -> dict[str, Any] | None:
    """
    功能：补跑 Job 非 completed → 不拦批次，记 failed_no_block。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    root = _cfm_root(leaf)
    batch = load_gap_batch(leaf)
    if not isinstance(batch, dict) or batch.get("status") != "running":
        return None
    gap_id = None
    for it in batch.get("items") or []:
        if isinstance(it, dict) and str(it.get("job_id") or "") == str(job_id):
            gap_id = str(it.get("gap_id") or "")
            it["state"] = "failed_no_block"
            it["result"] = "failed_no_block"
            it["skip_reason"] = (reason or "")[:400]
            break
    if not gap_id:
        return batch
    atomic_write_json(root / GAP_BATCH_NAME, batch)

    runs = root / GAP_RUNS_DIR / f"{_safe_name(gap_id)}.json"
    run = read_json(runs)
    if isinstance(run, dict) and str(run.get("job_id") or "") == str(job_id):
        run["schedule_state"] = "failed_no_block"
        run["result"] = "failed_no_block"
        run["finished_at"] = _now()
        run["note"] = (reason or "")[:400]
        atomic_write_json(runs, run)

    gap_doc = read_json(root / GAP_SET_NAME) or {"gaps": []}
    for g in gap_doc.get("gaps") or []:
        if isinstance(g, dict) and str(g.get("gap_id")) == gap_id:
            g["schedule_state"] = "open"
            g.pop("active_job_id", None)
            g["last_result"] = "failed_no_block"
            break
    gap_doc["updated_at"] = _now()
    atomic_write_json(root / GAP_SET_NAME, gap_doc)
    return batch


def next_pending_gap(batch: dict[str, Any] | None) -> dict[str, Any] | None:
    """功能：取批次下一条 pending。"""
    if not isinstance(batch, dict) or batch.get("status") != "running":
        return None
    for it in batch.get("items") or []:
        if isinstance(it, dict) and str(it.get("state") or "") == "pending":
            return it
    return None


def batch_all_terminal(batch: dict[str, Any] | None) -> bool:
    """功能：批次条目是否均终态。"""
    if not isinstance(batch, dict):
        return True
    items = [i for i in (batch.get("items") or []) if isinstance(i, dict)]
    if not items:
        return True
    return all(str(i.get("state") or "") in _TERMINAL for i in items)


def batch_integrity_ok(batch: dict[str, Any] | None) -> tuple[bool, str]:
    """
    功能：结案前完整性检查。

    业务含义：终态数须等于 enqueue_snapshot；无非终态。
    """
    if not isinstance(batch, dict):
        return False, "no_batch"
    if str(batch.get("status") or "") not in {"running", "needs_repair"}:
        if str(batch.get("status") or "") == "completed":
            return True, "already_completed"
        return False, f"bad_status:{batch.get('status')}"
    snap = [str(x) for x in (batch.get("enqueue_snapshot") or [])]
    items = [i for i in (batch.get("items") or []) if isinstance(i, dict)]
    if snap:
        by_id = {str(i.get("gap_id") or ""): i for i in items}
        for gid in snap:
            it = by_id.get(gid)
            if not it:
                return False, f"missing_item:{gid}"
            st = str(it.get("state") or "")
            if st in _NON_TERMINAL or st not in _TERMINAL:
                return False, f"non_terminal:{gid}:{st}"
        if len(snap) != sum(1 for gid in snap if str(by_id[gid].get("state") or "") in _TERMINAL):
            return False, "snap_len_mismatch"
    elif not batch_all_terminal(batch):
        return False, "not_all_terminal"
    return True, "ok"


def write_gap_list_verdict(
    leaf_dir: str | Path,
    batch: dict[str, Any] | None = None,
    *,
    _locked: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """
    功能：全部补跑终态后，判断缺口清单是否属实并落盘。

    业务含义（钉死）:
      - confirmed_gap：补跑已执行且仍未 verified → 清单该项属实
      - cleared：补跑后 verified → 首轮漏摸或清单过严（该项不属实为「仍缺」）
      - inconclusive：跳过/失败未完成有效补跑 → 真伪未决（不拦）
      - 未全终态 → needs_repair，禁止冒充 completed（除非 force 空批）
    """
    leaf = normalize_leaf_dir(leaf_dir)
    d = ensure_cfm_dir(leaf)

    def _write() -> dict[str, Any]:
        nonlocal_batch = batch if isinstance(batch, dict) else load_gap_batch(leaf) or {}
        ok_i, why = batch_integrity_ok(nonlocal_batch)
        if not force and not ok_i and why not in {"already_completed", "ok"}:
            nonlocal_batch["status"] = "needs_repair"
            nonlocal_batch["repair_reason"] = why
            atomic_write_json(d / GAP_BATCH_NAME, nonlocal_batch)
            return {
                "schema_version": "arw.cfm.gap_verdict.v1",
                "batch_id": nonlocal_batch.get("batch_id"),
                "stale": False,
                "needs_repair": True,
                "repair_reason": why,
                "judged_at": _now(),
                "summary": {},
                "items": [],
            }
        fmap = read_json(d / FUNCTION_MAP_NAME) or {}
        verified_ids = {
            str(c.get("capability_id"))
            for c in (fmap.get("capabilities") or [])
            if isinstance(c, dict) and c.get("evidence") == "verified_ok"
        }

        items_out: list[dict[str, Any]] = []
        counts = {"confirmed_gap": 0, "cleared": 0, "inconclusive": 0, "skipped_no_block": 0}
        for it in nonlocal_batch.get("items") or []:
            if not isinstance(it, dict):
                continue
            st = str(it.get("state") or "")
            cid = str(it.get("capability_id") or "")
            gap_id = str(it.get("gap_id") or "")
            if st == "cleared" or (cid and cid in verified_ids and st in {"done", "cleared"}):
                verdict = "cleared"
                reason_zh = "补跑后已 verified：首轮未摸到或清单该项不应再记为开放缺口"
            elif st in {"skipped_no_block", "failed_no_block"}:
                verdict = "inconclusive"
                reason_zh = f"未完成有效补跑（{st}）：{it.get('skip_reason') or '机制不可用或不适合，已跳过不拦'}"
                counts["skipped_no_block"] += 1
            elif st == "done" and cid and cid not in verified_ids:
                verdict = "confirmed_gap"
                reason_zh = "补跑已执行仍未 verified：清单该项属实（能力仍缺）"
            elif st == "blocked":
                verdict = "confirmed_gap"
                reason_zh = "达轮次仍未 verified：清单该项属实"
            else:
                verdict = "inconclusive"
                reason_zh = f"状态={st or 'unknown'}：真伪未决"
            if verdict == "cleared":
                counts["cleared"] += 1
            elif verdict == "confirmed_gap":
                counts["confirmed_gap"] += 1
            elif verdict == "inconclusive" and st not in {"skipped_no_block", "failed_no_block"}:
                counts["inconclusive"] += 1
            elif verdict == "inconclusive":
                counts["inconclusive"] += 1
            items_out.append(
                {
                    "gap_id": gap_id,
                    "capability_id": cid,
                    "display": it.get("display"),
                    "batch_state": st,
                    "verdict": verdict,
                    "reason_zh": reason_zh,
                }
            )

        judged = counts["confirmed_gap"] + counts["cleared"]
        trust = (counts["confirmed_gap"] / judged) if judged else None
        doc = {
            "schema_version": "arw.cfm.gap_verdict.v1",
            "batch_id": nonlocal_batch.get("batch_id"),
            "stale": False,
            "judged_at": _now(),
            "policy_zh": (
                "属实=补跑后仍缺；清除=补跑后已验证；未决=跳过/失败未有效验证。"
                "结案不改 L1，不升格 AI→真实层。"
            ),
            "summary": counts,
            "list_trustworthiness": {
                "confirmed_rate": trust,
                "note_zh": "清单属实率 = confirmed_gap / (confirmed_gap + cleared)；分母为有效判定条数",
            },
            "items": items_out,
        }
        atomic_write_json(d / GAP_VERDICT_NAME, doc)
        if isinstance(nonlocal_batch, dict) and nonlocal_batch.get("items") is not None:
            nonlocal_batch["status"] = "completed"
            nonlocal_batch["finished_at"] = _now()
            nonlocal_batch["verdict_ref"] = GAP_VERDICT_NAME
            nonlocal_batch.pop("repair_reason", None)
            atomic_write_json(d / GAP_BATCH_NAME, nonlocal_batch)
        return doc

    if _locked:
        return _write()
    with leaf_cfm_write_lock(leaf):
        return _write()


def complete_batch_if_done(leaf_dir: str | Path) -> dict[str, Any] | None:
    """功能：若批次全终态则写结案并返回 verdict。"""
    leaf = normalize_leaf_dir(leaf_dir)
    batch = load_gap_batch(leaf)
    if not isinstance(batch, dict):
        return None
    existing = load_gap_verdict(leaf)
    if (
        batch.get("status") == "completed"
        and isinstance(existing, dict)
        and not existing.get("stale")
        and str(existing.get("batch_id") or "") == str(batch.get("batch_id") or "")
    ):
        return existing
    ok_i, _why = batch_integrity_ok(batch)
    if not ok_i:
        if batch.get("status") == "running" and not batch_all_terminal(batch):
            return None
        return write_gap_list_verdict(leaf, batch)
    return write_gap_list_verdict(leaf, batch)


def batch_needs_continue(leaf_dir: str | Path) -> bool:
    """功能：批次仍 running 且存在 pending（供 CDP 锁释放后续跑）。"""
    batch = load_gap_batch(leaf_dir)
    if not isinstance(batch, dict) or batch.get("status") != "running":
        return False
    return next_pending_gap(batch) is not None or not batch_all_terminal(batch)


def abort_running_batch(
    leaf_dir: str | Path,
    *,
    reason: str = "API 关闭停跑",
) -> dict[str, Any] | None:
    """
    功能：将本叶 running 批次标为 aborted，进行中条目 failed_no_block。

    业务含义：关闭服务后禁止 continue 再启下一条。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    d = ensure_cfm_dir(leaf)
    batch = load_gap_batch(leaf)
    if not isinstance(batch, dict) or str(batch.get("status") or "") != "running":
        return None
    with leaf_cfm_write_lock(leaf):
        batch = load_gap_batch(leaf) or batch
        if str(batch.get("status") or "") != "running":
            return batch
        for it in batch.get("items") or []:
            if not isinstance(it, dict):
                continue
            st = str(it.get("state") or "")
            if st in {"running", "leased"}:
                it["state"] = "failed_no_block"
                it["result"] = "failed_no_block"
                it["skip_reason"] = (reason or "")[:400]
            # pending 保留，便于下次一键重跑；status=aborted 阻止本批续跑
        batch["status"] = "aborted"
        batch["finished_at"] = _now()
        batch["abort_reason"] = (reason or "")[:400]
        atomic_write_json(d / GAP_BATCH_NAME, batch)
    return batch


def abort_all_running_batches(*, reason: str = "API 关闭停跑") -> int:
    """
    功能：扫描工作区，中止所有 running 缺口补跑批次。

    返回：中止批次数。
    """
    from app.platform.workspace import workspace_root
    from adapters.browser_use.cfm_io import CFM_REL, GAP_BATCH_NAME

    n = 0
    root = workspace_root()
    if not root.is_dir():
        return 0
    for batch_path in root.rglob(GAP_BATCH_NAME):
        # …/browser_use/v1/能力图/缺口补跑批次.json
        try:
            if CFM_REL not in batch_path.parts:
                continue
            # parents[0]=能力图, [1]=v1, [2]=browser_use, [3]=leaf
            leaf = batch_path.parents[3]
            doc = read_json(batch_path)
            if not isinstance(doc, dict) or str(doc.get("status") or "") != "running":
                continue
            if abort_running_batch(leaf, reason=reason):
                n += 1
        except Exception:  # noqa: BLE001
            continue
    return n
