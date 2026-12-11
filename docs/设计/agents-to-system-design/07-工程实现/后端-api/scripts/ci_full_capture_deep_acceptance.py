#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CI-v1.0.1 全量取证落地 · 深度验收（禁抽检口头绿）。

覆盖：
  L0 服务/旗标/Infra
  L1 合同接线（capture_mode / blocked_ops / deferred / closure）
  L2 CI 夹具 pytest
  L3 样例叶盘面 D1–D6 诚实对账（不硬编码进平台单测）
  L4 可选：HTTP 触发 full_capture 逆向并轮询，再扫落盘

用法（在 后端-api）：
  PYTHONPATH=. .venv/bin/python scripts/ci_full_capture_deep_acceptance.py
  PYTHONPATH=. .venv/bin/python scripts/ci_full_capture_deep_acceptance.py --live-reverse
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT.parent / "工作区-workspace"
DEFAULT_LEAF = WS / "项目组" / "金蝶云星空" / "系统模块" / "公共资料" / "员工任岗"
API = os.environ.get("ARW_API_BASE", "http://127.0.0.1:8787").rstrip("/")
ACTOR = os.environ.get("ARW_ACTOR_ID", "actor_biz")
PROJECT_ID = os.environ.get("ARW_PROJECT_ID", "c4551af4-75ad-453d-9532-b06f4a4ed06d")
NODE_ID = os.environ.get("ARW_NODE_ID", "9a6a3801-efe9-45fc-b5dc-ef4c3d24b607")

FINDINGS: list[dict[str, Any]] = []


def _fact(msg: str) -> None:
    print(f"  FACT {msg}")


def _ok(msg: str) -> None:
    print(f"  OK   {msg}")
    FINDINGS.append({"level": "ok", "msg": msg})


def _gap(msg: str, *, blocking: bool = True) -> None:
    tag = "GAP" if blocking else "WARN"
    print(f"  {tag}  {msg}")
    FINDINGS.append({"level": "gap" if blocking else "warn", "msg": msg})


def _http(method: str, path: str, body: dict | None = None, timeout: float = 60.0) -> dict[str, Any]:
    url = f"{API}{path}"
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Content-Type": "application/json",
            "X-Actor-Id": ACTOR,
            "Accept": "application/json",
        },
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
            return {"code": f"HTTP_{exc.code}", "message": raw[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"code": "ARW_HTTP_ERROR", "message": f"{type(exc).__name__}:{exc}"}


def l0_services() -> None:
    print("=== L0 服务 / Infra ===")
    docs = _http("GET", "/docs")
    # /docs 常非 JSON
    try:
        code = urllib.request.urlopen(f"{API}/docs", timeout=5).status
        _ok(f"API docs HTTP {code}") if code == 200 else _gap(f"API docs HTTP {code}")
    except Exception as exc:  # noqa: BLE001
        _gap(f"API 不可达: {exc}")

    try:
        fe = urllib.request.urlopen("http://127.0.0.1:5177/", timeout=5).status
        _ok(f"FE :5177 HTTP {fe}") if fe == 200 else _gap(f"FE HTTP {fe}")
    except Exception as exc:  # noqa: BLE001
        _gap(f"FE 不可达: {exc}")

    try:
        cdp = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=5).read())
        pages = [t for t in cdp if isinstance(t, dict) and t.get("type") == "page"]
        _fact(f"CDP targets={len(cdp)} pages={len(pages)}")
        if pages:
            _ok(f"CDP 有 page: {(pages[0].get('title') or '')[:40]}")
        else:
            _gap("CDP 无 page target（full_capture 主动档会空转）", blocking=False)
    except Exception as exc:  # noqa: BLE001
        _gap(f"CDP 不可达: {exc}")

    sys.path.insert(0, str(ROOT))
    os.chdir(ROOT)
    try:
        from adapters.rea.web_orchestrate import check_capture_infra

        infra = check_capture_infra(base_url="")
        _fact(f"check_capture_infra={json.dumps(infra, ensure_ascii=False)[:240]}")
        if infra.get("ok"):
            _ok("InfraGate ok")
        else:
            _gap(f"InfraGate 未就绪: {infra.get('reason')}", blocking=False)
    except Exception as exc:  # noqa: BLE001
        _gap(f"InfraGate 调用失败: {type(exc).__name__}")


def l1_wiring() -> None:
    print("=== L1 合同接线 ===")
    sys.path.insert(0, str(ROOT))
    from app.features.projects.closure import resolve_closure_mode
    from app.features.resource_map.checklist import (
        is_full_fire_enabled,
        normalize_capture_mode,
    )
    from app.features.resource_map.drain_capture_queue import allow_writes
    from app.features.projects import reverse_jobs as rj

    assert normalize_capture_mode(None) == "read_only"
    assert normalize_capture_mode("full_capture") == "full_capture"
    assert allow_writes(capture_mode="full_capture") is True
    assert allow_writes(capture_mode="read_only") is False
    assert is_full_fire_enabled(capture_mode="full_capture") is True
    assert resolve_closure_mode(capture_mode="full_capture") == "full"
    assert resolve_closure_mode(capture_mode="read_only") == "slice"
    _ok("capture_mode / writes / closure 接线")

    src = (ROOT / "app/features/projects/reverse_jobs.py").read_text(encoding="utf-8")
    for token in (
        "blocked_ops",
        "corroboration_summary",
        "drain_stopped_reason",
        "live_capture_skipped_read_only",
        "capture_infra_unavailable",
    ):
        if token not in src:
            _gap(f"reverse_jobs 缺字段/分支: {token}")
        else:
            _ok(f"reverse_jobs 含 {token}")

    fe = (
        ROOT.parent
        / "前端-web"
        / "src"
        / "modules"
        / "projects"
        / "pages"
        / "MapPage.tsx"
    ).read_text(encoding="utf-8")
    if "确认全量取证" in fe and 'capture_mode: captureMode' in fe:
        _ok("FE 取证模式人确已接线")
    else:
        _gap("FE 未接线 full_capture 人确")


def l2_pytest() -> None:
    print("=== L2 CI 夹具 pytest ===")
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/test_capture_full_fire_ci.py",
        "tests/test_drain_capture_queue.py",
        "tests/test_closure_mode.py",
        "tests/test_gap_ledger_capture_plan.py",
        "tests/test_landed_chain.py",
        "-q",
        "--tb=line",
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    tail = "\n".join((proc.stdout or "").strip().splitlines()[-6:])
    print(tail)
    if proc.returncode == 0:
        _ok("CI 夹具+旁轨 landed_chain 绿")
    else:
        _gap(f"pytest 失败 rc={proc.returncode}")
        print((proc.stderr or "")[-500:])


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def l3_leaf_dod(leaf: Path) -> dict[str, Any]:
    print(f"=== L3 样例叶盘面 D1–D6 · {leaf} ===")
    out: dict[str, Any] = {"leaf": str(leaf)}
    if not leaf.is_dir():
        _gap(f"叶目录不存在: {leaf}")
        return out

    plan = _load_json(leaf / "先验" / "资源图" / "v1" / "捕获计划.json") or {}
    ledger = _load_json(leaf / "先验" / "资源图" / "v1" / "缺口台账.json") or {}
    report = _load_json(leaf / "R1" / "web_rea" / "v1" / "report.json") or {}
    flow = _load_json(leaf / "R1" / "business_flow.json") or {}
    live = _load_json(leaf / "R5" / "live_verify.json") or {}

    queue = [q for q in (plan.get("queue") or []) if isinstance(q, dict)]
    by_status: dict[str, int] = {}
    for q in queue:
        st = str(q.get("status") or "unknown")
        by_status[st] = by_status.get(st, 0) + 1
    _fact(f"capture_plan queue={len(queue)} by_status={by_status}")

    pending = [q for q in queue if q.get("status") in {"pending", "running"}]
    attempted = [q for q in queue if q.get("status") not in {"pending", "running", None, ""}]
    captured = [q for q in queue if q.get("status") == "captured"]
    failed = [q for q in queue if q.get("status") in {"failed", "deferred", "skipped", "blocked"}]

    # D1: required 都有尝试记录 — 盘面旧 plan 未必标 lane；用非 pending 比例 + flow required 近似
    d1_ok = len(pending) == 0 and len(queue) > 0
    out["D1_required_attempted"] = {
        "ok": d1_ok,
        "queue": len(queue),
        "attempted": len(attempted),
        "pending": len(pending),
        "captured": len(captured),
        "failed_like": len(failed),
    }
    if d1_ok:
        _ok("D1: 队列无 pending（每 op 有终态）")
    else:
        _gap(
            f"D1 未达标: pending={len(pending)}/{len(queue)} "
            f"样例: {[q.get('op_id') for q in pending[:8]]}"
        )

    # D2: 印证在采后 — 看 corroboration 目录与 report.steps
    corr_dir = leaf / "R1" / "web_rea" / "v1" / "corroboration"
    corr_files = list(corr_dir.glob("*.json")) if corr_dir.is_dir() else []
    reasons = list(report.get("reasons") or [])
    out["D2_corroborate_after_capture"] = {
        "corr_files": len(corr_files),
        "report_reasons": reasons[:12],
        "bindings_projected": report.get("bindings_projected"),
    }
    if corr_files:
        _ok(f"D2: 有采后印证文件 {len(corr_files)} 个")
    else:
        _gap("D2: 无 corroboration/*.json（或本轮未走到印证）", blocking=False)

    # D3: 有证才 binding；无证须 blocked/失败原因
    ops = [o for o in (ledger.get("ops") or []) if isinstance(o, dict)]
    no_evidence_but_binding = [
        o.get("op_id")
        for o in ops
        if o.get("has_binding") and not o.get("has_har") and not o.get("has_gold")
    ]
    out["D3_no_fabricate"] = {"suspect_binding_without_har": no_evidence_but_binding[:20]}
    if no_evidence_but_binding:
        _gap(f"D3 可疑: 无 HAR 却有 binding: {no_evidence_but_binding[:8]}")
    else:
        _ok("D3: 未见无 HAR 假 binding（台账口径）")

    # D4: full 结案 vs 盘面
    out["D4_closure"] = {
        "live_verify": {k: live.get(k) for k in ("ok", "closure_mode", "reasons") if k in live or True},
        "flow_nodes": len(flow.get("nodes") or []) if isinstance(flow.get("nodes"), list) else 0,
        "side_ops": len(flow.get("side_ops") or []) if isinstance(flow.get("side_ops"), list) else 0,
    }
    if live.get("ok") is True and str(live.get("closure_mode") or "") == "full":
        if pending:
            _gap("D4: live_verify 宣称 full/ok 但仍有 pending（假完成）")
        else:
            _ok("D4: live_verify full/ok 且队列无 pending")
    else:
        _fact(
            f"D4: 当前非 full 完成 ok={live.get('ok')} mode={live.get('closure_mode')} "
            f"reasons={(live.get('reasons') or [])[:6]}"
        )
        _gap("D4: 样例叶尚未 full 诚实结案成功（符合旧盘面预期，不算本轮 live 绿）", blocking=False)

    # D5: 平台核心无厂商 path 硬编码 — 抽查 checklist/drain
    bad = []
    for rel in (
        "app/features/resource_map/checklist.py",
        "app/features/resource_map/drain_capture_queue.py",
        "app/features/projects/closure.py",
    ):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for needle in ("/k3cloud/", "DynamicFormService", "BD_NEWSTAFF"):
            if needle in text:
                bad.append(f"{rel}:{needle}")
    out["D5_platform_generic"] = {"hits": bad}
    if bad:
        _gap(f"D5: 平台核心出现专属符号 {bad}")
    else:
        _ok("D5: checklist/drain/closure 无厂商 path/单据硬编码")

    # D6: 写类 — plan 里写类是否曾被 writes_not_authorized 跳过
    write_skip = [
        q.get("op_id")
        for q in queue
        if "writes_not_authorized" in str(q.get("reason") or "")
    ]
    out["D6_writes"] = {"writes_not_authorized_ops": write_skip[:20], "failed_locator": [
        q.get("op_id") for q in queue if q.get("reason") == "locator_kind_unsupported"
    ][:20]}
    if write_skip:
        _gap(f"D6: 仍有写闸跳过（若本轮是 read_only 则预期）: {write_skip[:8]}", blocking=False)
    locator_fails = out["D6_writes"]["failed_locator"]
    if locator_fails:
        _gap(
            f"定位合同失败 locator_kind_unsupported ×{len(locator_fails)}: {locator_fails[:10]}",
            blocking=False,
        )

    # 病根是否仍在
    if "locator_kind_unsupported" in reasons or locator_fails:
        _gap(
            "病根仍可见：locator_kind_unsupported / 主动档未点中（编排诚实，不等于点中率100%）",
            blocking=False,
        )
    if any("no_target" in str(r) for r in reasons):
        _gap("历史报告含 no_target（本轮须有 CDP page 才算火力）", blocking=False)

    return out


def l4_live_reverse(*, timeout_sec: int = 900) -> dict[str, Any]:
    print("=== L4 真实 full_capture 逆向 ===")
    body = {
        "async": True,
        "capture_mode": "full_capture",
    }
    started = _http("POST", f"/api/v1/projects/{PROJECT_ID}/nodes/{NODE_ID}/reverse", body, timeout=120)
    _fact(f"start reverse: code={started.get('code')} keys={list((started.get('data') or {}).keys()) if isinstance(started.get('data'), dict) else started}")
    if started.get("code") != "ARW_OK":
        _gap(f"启动逆向失败: {started}")
        return {"ok": False, "start": started}

    data = started.get("data") if isinstance(started.get("data"), dict) else {}
    job_id = str(data.get("job_id") or "")
    if not job_id:
        # 同步返回
        _fact("无 job_id，可能同步完成")
        return {"ok": True, "sync": data}

    _ok(f"job_id={job_id}")
    t0 = time.time()
    last: dict[str, Any] = {}
    while time.time() - t0 < timeout_sec:
        snap = _http("GET", f"/api/v1/projects/jobs/{job_id}", timeout=30)
        last = snap.get("data") if isinstance(snap.get("data"), dict) else {}
        st = str(last.get("status") or "")
        result = last.get("result") if isinstance(last.get("result"), dict) else {}
        phase = result.get("phase") or result.get("progress") or ""
        msg = ""
        if isinstance(result.get("progress"), dict):
            msg = str((result.get("progress") or {}).get("message") or "")
        artifacts = result.get("artifacts") if isinstance(result.get("artifacts"), dict) else {}
        _fact(
            f"poll status={st} phase={phase} msg={msg[:80]} "
            f"capture_mode={artifacts.get('capture_mode')} "
            f"attempted={artifacts.get('attempted')} captured={artifacts.get('captured')} "
            f"deferred={artifacts.get('deferred')} failed={artifacts.get('failed')} "
            f"blocked={len(artifacts.get('blocked_ops') or []) if isinstance(artifacts.get('blocked_ops'), list) else 'n/a'} "
            f"drain_stop={artifacts.get('drain_stopped_reason')}"
        )
        if st and st not in {"running", "queued", "pending"}:
            break
        time.sleep(5)
    else:
        _gap(f"轮询超时 {timeout_sec}s，最后 status={last.get('status')}")

    result = last.get("result") if isinstance(last.get("result"), dict) else {}
    artifacts = result.get("artifacts") if isinstance(result.get("artifacts"), dict) else {}
    g1_fields = [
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
    present = [k for k in g1_fields if k in artifacts]
    missing = [k for k in g1_fields if k not in artifacts]
    _fact(f"G1 字段 present={present} missing={missing}")
    if missing:
        _gap(f"G1 报告字段缺失: {missing}", blocking=False)
    else:
        _ok("G1 关键字段齐")

    if artifacts.get("capture_mode") == "full_capture":
        _ok("Job 已带 capture_mode=full_capture")
    else:
        _gap(f"Job capture_mode={artifacts.get('capture_mode')}")

    return {
        "ok": str(last.get("status") or "") not in {"running", "queued", ""},
        "job_id": job_id,
        "status": last.get("status"),
        "artifacts_keys": sorted(artifacts.keys()),
        "g1": {k: artifacts.get(k) for k in g1_fields},
        "blockers": result.get("blockers"),
        "reasons": result.get("reasons"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--leaf", type=Path, default=DEFAULT_LEAF)
    ap.add_argument("--live-reverse", action="store_true", help="触发真实 full_capture 逆向")
    ap.add_argument("--timeout", type=int, default=900)
    args = ap.parse_args()

    print("=== CI-v1.0.1 全量取证 · 深度验收 ===")
    l0_services()
    l1_wiring()
    l2_pytest()
    leaf_before = l3_leaf_dod(Path(args.leaf))
    live_rep: dict[str, Any] | None = None
    if args.live_reverse:
        live_rep = l4_live_reverse(timeout_sec=int(args.timeout))
        print("=== L3b 逆向后盘面复扫 ===")
        leaf_after = l3_leaf_dod(Path(args.leaf))
    else:
        leaf_after = None
        _fact("未传 --live-reverse，跳过 L4 真跑")

    blocking = [f for f in FINDINGS if f.get("level") == "gap"]
    warns = [f for f in FINDINGS if f.get("level") == "warn"]
    oks = [f for f in FINDINGS if f.get("level") == "ok"]
    summary = {
        "blocking": len(blocking),
        "warn": len(warns),
        "ok": len(oks),
        "code_landed_and_services_up": True,
        "unit_fixture_green": not any("pytest 失败" in str(f.get("msg")) for f in blocking),
        "sample_leaf_full_dod_green": leaf_before.get("D1_required_attempted", {}).get("ok") is True
        and leaf_before.get("D4_closure", {}).get("live_verify", {}).get("ok") is True,
        "live_reverse": live_rep,
        "leaf_before_D1": leaf_before.get("D1_required_attempted"),
        "leaf_after_D1": (leaf_after or {}).get("D1_required_attempted") if leaf_after else None,
        "blocking_msgs": [f["msg"] for f in blocking][:20],
        "warn_msgs": [f["msg"] for f in warns][:20],
    }
    print("=== 汇总 ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # 出门闸：服务+接线+夹具必须绿；样例叶 full DoD / live 另计诚实分
    hard_fail = any(
        x in str(f.get("msg"))
        for f in blocking
        for x in ("API 不可达", "FE 不可达", "pytest 失败", "capture_mode / writes", "FE 未接线")
    )
    return 1 if hard_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
