"""
缺口补跑三账号 Worker 池调度。

作用：开池硬门禁 · Slot · 写亲和 · mode=pool 领取下一条（禁用串行双领）。
业务关联：一键补跑批次；默认关；额度探针失败拒池。
上游：run_cfm_gaps_batch_for_node · continue/on_job_finished。
下游：_start_cfm_gap_job（带 slot）· cfm_gap_run 结案。
关联文档：browser-use缺口补跑三账号Worker池-平台落地方案 v1.1.1。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from adapters.browser_use.config import (
    cfm_gap_pool_account_ok,
    cfm_gap_pool_enabled,
    cfm_gap_pool_max,
    cfm_gap_pool_min_keys,
    cfm_gap_pool_strict,
    cfm_gap_pool_write_affinity,
    cfm_gap_pool_write_ok,
    jiedieusers_residual_detected,
    llm_api_key_pool,
    parse_jindie_users_json,
    site_login_config,
)
from adapters.browser_use.cfm_quota_gate import probe_llm_quota, recent_quota_circuit
from adapters.browser_use.infra_gate import check_cdp


# 写类 / 读类能力粗分（unknown 按 write）
_WRITE_CAPS = frozenset(
    {
        "allocate",
        "cancelallocate",
        "cancelassign",
        "batchsave",
        "draft",
        "save",
        "submit",
        "audit",
        "unaudit",
        "workflowaudit",
        "delete",
        "disable",
        "enable",
    }
)
_READ_CAPS = frozenset(
    {
        "billquery",
        "executebillquery",
        "querybusinessinfo",
        "lookup",
        "showdetails",
        "donothing",
        "none",
        "switchorg",
        "view",
        "read",
    }
)


def classify_mutate(capability_id: str | None, display: str | None = None) -> str:
    """
    功能：标注缺口 mutate_class。

    返回：read | write | unknown（unknown 调度按 write）。
    """
    cid = str(capability_id or "").strip().lower()
    disp = str(display or "").strip().lower()
    if cid in _READ_CAPS:
        return "read"
    if cid in _WRITE_CAPS:
        return "write"
    for token in ("查询", "查看", "同步", "元数据"):
        if token in disp:
            return "read"
    for token in ("保存", "提交", "审核", "分配", "撤销", "删除", "暂存"):
        if token in disp:
            return "write"
    return "unknown"


def _cdp_reachable(cdp_url: str) -> bool:
    try:
        check_cdp(cdp_url)
        return True
    except Exception:  # noqa: BLE001
        return False


def evaluate_pool_gates(*, leaf_dir: str | Path | None = None) -> dict[str, Any]:
    """
    功能：开池硬门禁全检。

    返回：{ok, mode_allowed, k, slots, reasons[], notes[]}。
    """
    reasons: list[str] = []
    notes: list[str] = []
    if not cfm_gap_pool_enabled():
        return {
            "ok": False,
            "mode_allowed": False,
            "k": 0,
            "slots": [],
            "reasons": ["GAP_POOL=0"],
            "notes": notes,
        }
    if jiedieusers_residual_detected():
        reasons.append("检测到残缺 JIEDIEUSERS，禁止作池真源")
    slots = parse_jindie_users_json()
    if len(slots) < 2:
        reasons.append("JINDIE_USERS_JSON 有效槽 < 2")
    # H2 互异
    cdps = [s["cdp_url"] for s in slots]
    dirs = [os.path.realpath(s["user_data_dir"]) for s in slots]
    if len(cdps) != len(set(cdps)):
        reasons.append("cdp_url 存在重复")
    if len(dirs) != len(set(dirs)):
        reasons.append("user_data_dir 存在重复")
    # H3：不可达则自动拉起本机 Chrome，再探针
    if slots and not reasons:
        from adapters.browser_use.chrome_pool_launcher import ensure_pool_chromes

        notes.extend(ensure_pool_chromes(slots))
    reachable: list[dict[str, Any]] = []
    for s in slots:
        if _cdp_reachable(str(s["cdp_url"])):
            reachable.append(s)
        else:
            notes.append(f"CDP 不可达: {s['cdp_url']}")
    slots = reachable
    k = min(len(slots), cfm_gap_pool_max())
    if k < 2:
        reasons.append(f"有效并行槽 K={k} < 2")
    keys = llm_api_key_pool()
    if len(keys) < cfm_gap_pool_min_keys():
        reasons.append(f"LLM Key 数 {len(keys)} < MIN_KEYS={cfm_gap_pool_min_keys()}")
    probe = probe_llm_quota()
    if not probe.get("ok"):
        reasons.append(f"额度探针失败: {probe.get('detail')}")
    else:
        notes.append(str(probe.get("detail") or "探针 ok"))
    circuit = recent_quota_circuit(leaf_dir=leaf_dir)
    if not circuit.get("ok"):
        reasons.append(f"近期额度熔断: {circuit.get('detail')}")
    else:
        notes.append(str(circuit.get("detail") or ""))
    site = site_login_config()
    if not (site.get("username") and site.get("password")):
        reasons.append("单账号回退凭据缺失（H6）")
    if not cfm_gap_pool_account_ok():
        reasons.append("未置 ARW_BU_CFM_GAP_POOL_ACCOUNT_OK=1（H7）")
    if not cfm_gap_pool_write_affinity() and not cfm_gap_pool_write_ok():
        reasons.append("WRITE_AFFINITY=0 且 WRITE_OK≠1（H8）")
    ok = not reasons
    return {
        "ok": ok,
        "mode_allowed": ok,
        "k": k if ok else 0,
        "slots": slots[:k] if ok else [],
        "reasons": reasons,
        "notes": [n for n in notes if n],
        "strict": cfm_gap_pool_strict(),
        "write_affinity": cfm_gap_pool_write_affinity(),
    }


def count_running_mutate(batch: dict[str, Any], *, classes: set[str]) -> int:
    """功能：统计批次中 running/leased 且 mutate_class∈classes 的条数。"""
    n = 0
    for it in batch.get("items") or []:
        if not isinstance(it, dict):
            continue
        if str(it.get("state") or "") not in {"running", "leased"}:
            continue
        mc = str(it.get("mutate_class") or "unknown")
        if mc in classes:
            n += 1
    return n


def pick_next_for_pool(
    batch: dict[str, Any],
    *,
    write_affinity: bool,
) -> dict[str, Any] | None:
    """
    功能：池模式按写亲和挑选下一条 pending。

    业务含义：亲和开时若已有 write|unknown 在跑，只领 read。
    """
    if not isinstance(batch, dict) or batch.get("status") != "running":
        return None
    write_running = count_running_mutate(batch, classes={"write", "unknown"}) if write_affinity else 0
    pending = [
        it
        for it in (batch.get("items") or [])
        if isinstance(it, dict) and str(it.get("state") or "") == "pending"
    ]
    if not pending:
        return None
    if write_affinity and write_running >= 1:
        for it in pending:
            if str(it.get("mutate_class") or "unknown") == "read":
                return it
        return None
    return pending[0]


def free_slots(
    batch: dict[str, Any],
    slots: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """功能：尚未被 running/leased 占用的 slot 列表。"""
    used: set[str] = set()
    for it in batch.get("items") or []:
        if not isinstance(it, dict):
            continue
        if str(it.get("state") or "") not in {"running", "leased"}:
            continue
        lease = it.get("lease") if isinstance(it.get("lease"), dict) else {}
        sid = str(lease.get("slot_id") or "")
        if sid:
            used.add(sid)
        cdp = str(lease.get("cdp_url") or "")
        if cdp:
            used.add(cdp)
    free: list[dict[str, Any]] = []
    for s in slots:
        if s["slot_id"] in used or s["cdp_url"] in used:
            continue
        free.append(s)
    return free


def slot_worker_env(slot: dict[str, Any]) -> dict[str, str]:
    """
    功能：构造子进程私有环境（含密码；勿写入叶盘/Job JSON）。

    上游：port._spawn_worker extra_env。
    """
    user = str(slot.get("username") or "")
    password = str(slot.get("password") or "")
    return {
        "JINDIE_USERNAME": user,
        "JINDIE_PASSWORD": password,
        "ARW_WEB_USER": user,
        "ARW_WEB_PASSWORD": password,
        "TARGET_USERNAME": user,
        "TARGET_PASSWORD": password,
        "ARW_BU_CFM_GAP_POOL_SLOT": str(slot.get("slot_id") or ""),
    }
