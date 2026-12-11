#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资料切片×活证印证闭环 · 就绪度审计 v1.2（机读 · 禁捏造）。

作用：对照 FD-CORR-v1.2.1 / 整改-v1.1，检查
  Pack → B0/B1/B3 → drain → C4b/C4 → J 回绑 → 默认 slice
在文档/代码/样例叶上的真实缺口；可选跑核心 pytest + deep 链。
业务关联：REA-资料切片与活证印证闭环-功能开发技术文档-FD；整改方案-2026-11-11。
上游：用户审计/回归；下游：授权实施验收。
绝对门禁：只报告磁盘与符号实据；审计过程不改业务码；不伪造绿。

用法：
  PYTHONPATH=. .venv/bin/python scripts/audit_data_rea_corroboration_readiness.py
  PYTHONPATH=. .venv/bin/python scripts/audit_data_rea_corroboration_readiness.py --pytest
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from app.platform.workspace import (  # noqa: E402
    LEAF_CAPTURE_PLAN_FILENAME,
    LEAF_GAP_LEDGER_FILENAME,
    LEAF_PACK_FILENAME,
    LEAF_PRIOR_DIRNAME,
    leaf_corroboration_pack_path,
    leaf_prior_dir,
    leaf_resource_map_v1_dir,
)

DOC = (
    ROOT.parent.parent  # agents-to-system-design
    / "02-技术架构"
    / "REA-资料切片与活证印证闭环-整改方案-2026-11-11.md"
)
DEFAULT_LEAF = (
    ROOT.parent
    / "工作区-workspace"
    / "项目组"
    / "金蝶云星空"
    / "系统模块"
    / "公共资料"
    / "业务员列表"
)
DEFAULT_PROJ = ROOT.parent / "工作区-workspace" / "项目组" / "金蝶云星空"

DOC_KEYWORDS_V11 = (
    "整改-v1.1",
    "Corroboration",
    "切片",
    "印证",
    "drain",
    "progressive",
    "checked_actions",
    "B0",
    "side_ops",
    "pack_miss_explicit",
    "H8",
    "title",
    "clickable",
    "C4b",
)


def _ok(msg: str) -> None:
    print(f"  OK  {msg}")


def _gap(msg: str) -> None:
    print(f" GAP  {msg}")


def _fact(msg: str) -> None:
    print(f" FACT {msg}")


def audit_docs() -> list[str]:
    gaps: list[str] = []
    print("=== 1) 整改文档 v1.1 ===")
    if not DOC.is_file():
        _gap(f"整改方案缺失: {DOC}")
        gaps.append("doc_missing")
        return gaps
    _ok(f"整改方案存在 · {DOC.stat().st_size} bytes")
    text = DOC.read_text(encoding="utf-8")
    for kw in DOC_KEYWORDS_V11:
        if kw not in text:
            _gap(f"文档缺关键词 {kw}")
            gaps.append(f"doc_kw:{kw}")
        else:
            _ok(f"文档含 {kw}")
    if "hypotheses.json" in text and "废止" not in text.split("hypotheses.json", 1)[0][-40:]:
        # 允许出现在「废止」叙述中
        if "废止该名" not in text and "禁 hypotheses" not in text:
            _gap("文档仍可能把 hypotheses.json 当产物")
            gaps.append("doc:hypotheses")
    return gaps


def _units_before_ledger_order(rj: str) -> bool:
    """True = 缺陷：build_gap_ledger 首次出现在 write_capability_units 之前。"""
    m_ledger = re.search(r"build_gap_ledger\s*\(", rj)
    m_units = re.search(r"write_capability_units\s*\(", rj)
    if not m_ledger or not m_units:
        return True
    return m_ledger.start() < m_units.start()


def audit_code_wiring() -> list[str]:
    gaps: list[str] = []
    print("=== 2) 代码接线（Agent→REA→结案）· 对照 v1.1 ===")
    rj = (ROOT / "app/features/projects/reverse_jobs.py").read_text(encoding="utf-8")
    wo = (ROOT / "adapters/rea/web_orchestrate.py").read_text(encoding="utf-8")
    gl = (ROOT / "app/features/resource_map/gap_ledger.py").read_text(encoding="utf-8")
    cl = (ROOT / "app/features/projects/closure.py").read_text(encoding="utf-8")

    required_rj = [
        "build_gap_ledger",
        "ensure_capture_plan",
        "drain_capture_queue",
        "run_web_rea_orchestrate",
        "resolve_closure_mode",
        "units_not_all_verified",
    ]
    for sym in required_rj:
        if sym in rj:
            _ok(f"reverse_jobs 有 {sym}")
        else:
            _gap(f"reverse_jobs 无 {sym}")
            gaps.append(f"rj:{sym}")

    if "build_corroboration_pack" in rj and "corroboration_pack=" in rj:
        _ok("reverse_jobs 已挂 Pack 构建并传入编排")
    elif "corroborat" in rj.lower() or "corroboration" in rj:
        _ok("reverse_jobs 已挂印证（部分）")
        if "build_corroboration_pack" not in rj:
            _gap("reverse_jobs 缺 build_corroboration_pack（WP-A）")
            gaps.append("rj:no_pack_build")
        if "corroboration_pack=" not in rj:
            _gap("reverse_jobs 未把 Pack 传入 orchestrate（C4b）")
            gaps.append("rj:no_pack_inject")
    else:
        _gap("reverse_jobs 未挂 corroboration（WP-C4 未落地）")
        gaps.append("rj:corroboration")

    if "corroboration_loop" not in rj:
        _gap("reverse_jobs 缺 artifacts.corroboration_loop（D5）")
        gaps.append("rj:no_corroboration_loop")
    else:
        _ok("reverse_jobs 含 corroboration_loop")

    if _units_before_ledger_order(rj):
        _gap("B0 未落地：build_gap_ledger 早于 write_capability_units（陈旧空 ledger 根因）")
        gaps.append("rj:ledger_before_units")
    else:
        _ok("B0 顺序：units 写入后再建/刷 ledger")

    # J 捕后回绑：write_capability_units 至少两次（骨架 + 捕后）
    if rj.count("write_capability_units(") < 2:
        _gap("reverse_jobs 疑缺捕后回绑（write_capability_units < 2）")
        gaps.append("rj:no_post_capture_rebind")
    else:
        _ok("reverse_jobs 含骨架+捕后 units 写入")

    if "side_ops" in gl or "business_flow_reference" in gl:
        _ok("gap_ledger 已并 side_ops/business_flow_reference")
    else:
        _gap("gap_ledger 未吃 side_ops（WP-B1）")
        gaps.append("gap:no_side_ops")

    # 正确形态：catalog_miss 且无 by_id 才空队；有 units/side_ops 不得因 catalog_miss 清空
    if "catalog_miss and not by_id" in gl:
        _ok("gap_ledger catalog_miss 仅在无源时空队（与并集共存）")
    else:
        _gap("gap_ledger 未见 catalog_miss∧¬by_id 守卫（或已改写需复核）")
        gaps.append("gap:catalog_miss_guard")

    # clickable title fallback
    if re.search(r"clickable.*title|title.*clickable\.text|text.*=.*title", gl, re.I | re.S):
        _ok("gap_ledger 似有 title→clickable")
    else:
        # 粗检：是否在缺 text 时用 title
        if "clickable.text" in gl or '"text": title' in gl:
            _ok("gap_ledger 含 clickable.text 赋值痕迹")
        else:
            _gap("gap_ledger 未见 title→clickable.text（WP-B3）")
            gaps.append("gap:no_title_clickable")

    if "corroboration_ref" in wo and "prior_hints" in wo:
        _ok("web_orchestrate 含 corroboration_ref + prior_hints（C4b）")
    elif "openapi" in wo or "sql_index" in wo or "corroboration" in wo.lower():
        _ok("web_orchestrate 已读 openapi/sql/corroboration（部分）")
        if "corroboration_ref" not in wo:
            _gap("web_orchestrate 缺 corroboration_ref（C4b）")
            gaps.append("wo:no_corr_ref")
    else:
        _gap("web_orchestrate 不读切片 Pack（WP-B4/C4b 未落地）")
        gaps.append("wo:prior_inject")

    if "capture_plan" in wo and "response_body" in wo:
        _ok("web_orchestrate 支持 plan + response_body")
    else:
        _gap("web_orchestrate 缺 plan/response_body")
        gaps.append("wo:plan_body")

    if "skip.json" in wo or "scenario_skip" in wo:
        _ok("web_orchestrate 含 SKIP 诚实落盘（C1）")
    else:
        _gap("web_orchestrate 未见 SKIP/skip.json（C1）")
        gaps.append("wo:no_skip_honest")

    corr_mods = [
        ROOT / "app/features/resource_map/corroborate.py",
        ROOT / "app/features/resource_map/corroboration_pack.py",
    ]
    if all(p.is_file() for p in corr_mods):
        _ok("印证引擎 + Pack 模块存在")
    else:
        missing = [p.name for p in corr_mods if not p.is_file()]
        _gap(f"印证模块缺失: {missing}")
        gaps.append("mod:corroboration")

    # D0/D1：默认仍 full = 未落地
    if 'return "slice"' in cl and "缺省" in cl and "full" in cl:
        # 粗：看默认返回
        pass
    from app.features.projects.closure import resolve_closure_mode

    default_mode = resolve_closure_mode(request_body=None, job_payload=None)
    _fact(f"resolve_closure_mode 默认={default_mode}")
    if default_mode != "slice":
        _gap("结案默认仍非 slice（WP-D1/H8 未落地）")
        gaps.append("closure:default_not_slice")
    else:
        _ok("结案默认 slice")
    if "progressive" not in cl:
        _gap("closure 未规范 progressive→slice（WP-D0）")
        gaps.append("closure:no_progressive_alias")
    else:
        _ok("closure 含 progressive 别名")

    return gaps


def _rebuild_facts(leaf: Path) -> dict[str, Any]:
    """tmp 重建 ledger/plan；不写产线盘。"""
    import shutil

    from app.features.resource_map.capture_plan import ensure_capture_plan
    from app.features.resource_map.gap_ledger import build_gap_ledger

    pack_p = leaf_resource_map_v1_dir(leaf) / LEAF_PACK_FILENAME
    pack = json.loads(pack_p.read_text(encoding="utf-8")) if pack_p.is_file() else {}
    tmp = Path(tempfile.mkdtemp(prefix="arw_audit_"))
    try:
        if (leaf / "R1").is_dir():
            shutil.copytree(leaf / "R1", tmp / "R1")
        src_prior = leaf_prior_dir(leaf)
        if src_prior.is_dir():
            shutil.copytree(src_prior, leaf_prior_dir(tmp))
        led = build_gap_ledger(
            leaf_dir=tmp,
            r1_dir=tmp / "R1" if (tmp / "R1").is_dir() else None,
            pack=pack,
            object_keys={"form_id": "BD_OPERATOR"},
            coverage=pack.get("coverage") if isinstance(pack.get("coverage"), dict) else None,
        )
        plan = ensure_capture_plan(leaf_dir=tmp, ledger=led, force_reset=True)
        ops = [o for o in (led.get("ops") or []) if isinstance(o, dict)]
        null_click = sum(
            1
            for o in ops
            if not (
                (o.get("clickable") or {}).get("text")
                or (o.get("clickable") or {}).get("selector")
                or (o.get("clickable") or {}).get("role")
            )
        )
        queue = plan.get("queue") or []
        pending = [q for q in queue if isinstance(q, dict) and q.get("status") == "pending"]
        return {
            "rebuild_ops": len(ops),
            "null_clickable": null_click,
            "pending": len(pending),
            "catalog_miss": bool((led.get("summary") or {}).get("catalog_miss")),
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def audit_leaf(leaf: Path, proj: Path) -> list[str]:
    gaps: list[str] = []
    print(f"=== 3) 样例叶实盘 · {leaf} ===")
    if not leaf.is_dir():
        _gap("叶目录不存在")
        gaps.append("leaf_missing")
        return gaps

    rm = leaf_resource_map_v1_dir(leaf)
    pack_p = rm / LEAF_PACK_FILENAME
    gap_p = rm / LEAF_GAP_LEDGER_FILENAME
    plan_p = rm / LEAF_CAPTURE_PLAN_FILENAME
    lv_p = leaf / "R5/live_verify.json"
    units_p = leaf / "R1/capability_units.json"
    checked_p = leaf / "R1/checked_actions.json"
    bref_p = leaf / "R1/business_flow_reference.json"

    for p, label in (
        (pack_p, "pack"),
        (gap_p, "gap_ledger"),
        (plan_p, "capture_plan"),
        (lv_p, "live_verify"),
    ):
        if p.is_file():
            _ok(f"{label} 存在")
        else:
            _gap(f"{label} 缺失")
            gaps.append(f"leaf:{label}")

    disk_ops = 0
    if gap_p.is_file():
        gap = json.loads(gap_p.read_text(encoding="utf-8"))
        summary = gap.get("summary") if isinstance(gap.get("summary"), dict) else {}
        disk_ops = int(summary.get("total") or 0)
        _fact(f"gap.summary={summary}")
        if disk_ops == 0 and summary.get("catalog_miss"):
            _fact("盘面 catalog_miss 且 ops=0（待对照 rebuild；陈旧盘不单独判红）")

    units_n = 0
    if units_p.is_file():
        ud = json.loads(units_p.read_text(encoding="utf-8"))
        units = ud.get("units") if isinstance(ud.get("units"), list) else []
        units_n = len(units)
        _fact(f"capability_units={units_n}")
        _ok("capability_units 存在")
    else:
        _gap("无 capability_units")
        gaps.append("leaf:no_units")

    if checked_p.is_file():
        _ok("checked_actions 存在")
    else:
        _fact("checked_actions 不存在（本叶走 reference 路径）")

    side_n = 0
    if bref_p.is_file():
        bf = json.loads(bref_p.read_text(encoding="utf-8"))
        flow = bf.get("flow") if isinstance(bf.get("flow"), dict) else bf
        side = flow.get("side_ops") if isinstance(flow.get("side_ops"), list) else []
        side_n = len(side)
        _fact(f"business_flow_reference.side_ops={side_n}")
    else:
        _fact("无 business_flow_reference")

    if pack_p.is_file():
        pack = json.loads(pack_p.read_text(encoding="utf-8"))
        cov = pack.get("coverage") if isinstance(pack.get("coverage"), dict) else {}
        hits = ((pack.get("sql_match") or {}) if isinstance(pack.get("sql_match"), dict) else {}).get(
            "tables_hit"
        ) or []
        _fact(f"coverage={cov.get('state')} miss={cov.get('channels_miss')} op_hints={len(pack.get('op_hints') or [])}")
        _fact(f"sql_tables_hit={hits}")
        if cov.get("state") == "S0" or not hits:
            _fact("叶 pack 盘面未对齐（A2 以代码探针为准，陈旧盘记 FACT）")

    if plan_p.is_file():
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        qn = len(plan.get("queue") or [])
        _fact(f"capture_plan.queue={qn}")
        if qn == 0:
            _fact("Capture Plan 盘面空队（对照 rebuild.pending）")

    corr = leaf_corroboration_pack_path(leaf)
    if corr.is_file():
        _ok(f"{LEAF_PRIOR_DIRNAME}/印证包/v1.json 存在")
    else:
        _fact("盘面尚无 Pack（将探针 build_corroboration_pack）")

    if (leaf / "R1/web_rea").exists():
        _ok("R1/web_rea 存在")
    else:
        _fact("无 R1/web_rea（待下次 drain；不挡 code_loop_ready）")

    if lv_p.is_file():
        lv = json.loads(lv_p.read_text(encoding="utf-8"))
        _fact(f"r5 ok={lv.get('ok')} closure={lv.get('closure_mode')} reasons={lv.get('reasons')}")
        from app.features.projects.closure import resolve_closure_mode

        if resolve_closure_mode(request_body=None, job_payload=None) == "slice":
            _ok("代码默认 slice；盘面旧 full 活证仅作历史 FACT")
        elif str(lv.get("closure_mode") or "full") == "full" and any(
            str(r).startswith("units_not_all_verified") for r in (lv.get("reasons") or [])
        ):
            gaps.append("leaf:r5_full_block")
            _gap("R5 被 full 单元门拖红且默认仍非 slice")

    # B0 机读：disk vs rebuild（代码能力真源）
    reb: dict[str, Any] = {}
    try:
        reb = _rebuild_facts(leaf)
        _fact(
            f"rebuild_ops={reb['rebuild_ops']} pending={reb['pending']} "
            f"null_clickable={reb['null_clickable']}/{reb['rebuild_ops']} catalog_miss={reb['catalog_miss']}"
        )
        if units_n > 0 and disk_ops == 0 and reb["rebuild_ops"] > 0:
            _ok(
                f"B0 代码可重建：units={units_n} disk_ops=0 → rebuild_ops={reb['rebuild_ops']}（盘陈旧可下次 Job 刷）"
            )
        elif units_n > 0 and disk_ops == 0 and reb["rebuild_ops"] == 0:
            gaps.append("leaf:stale_ledger_vs_rebuild")
            _gap(f"H9：units={units_n} 且 rebuild 仍 0（并集未落地）")
        if reb["rebuild_ops"] > 0 and reb["null_clickable"] == reb["rebuild_ops"]:
            gaps.append("leaf:all_clickable_null")
            _gap("WP-B3：重建后 clickable 全 null → scenario 将 SKIP")
        elif reb["rebuild_ops"] > 0 and reb["null_clickable"] == 0:
            _ok("B3：重建后 clickable 可构率满")
        if side_n > 0 and reb["rebuild_ops"] == 0 and units_n == 0:
            gaps.append("leaf:side_ops_unused")
            _gap("有 side_ops 但 rebuild 仍 0（并集未吃 side_ops）")
        if reb.get("pending", 0) > 0:
            _ok(f"重建后 Capture Plan pending={reb['pending']}")
    except Exception as exc:  # noqa: BLE001
        _gap(f"rebuild 探测失败 {type(exc).__name__}")
        gaps.append("rebuild:error")

    # Pack 探针（不写产线盘）
    try:
        from app.features.resource_map.corroboration_pack import build_corroboration_pack

        tmp = Path(tempfile.mkdtemp(prefix="arw_corr_"))
        try:
            titles = []
            if units_p.is_file():
                ud = json.loads(units_p.read_text(encoding="utf-8"))
                titles = [
                    str(u.get("title") or "")
                    for u in (ud.get("units") or [])
                    if isinstance(u, dict)
                ]
            probe = build_corroboration_pack(
                project_dir=proj,
                leaf_dir=tmp,
                object_keys={"form_id": "BD_OPERATOR"},
                form_id="BD_OPERATOR",
                titles=titles,
            )
            if probe.get("ok") and not probe.get("skipped"):
                _ok(
                    f"Pack 探针 ok openapi={(probe.get('openapi') or {}).get('status')} "
                    f"sql={(probe.get('sql') or {}).get('status')}"
                )
            elif probe.get("skipped"):
                _fact("Pack 探针 skipped（ARW_CORROBORATION=0）")
            else:
                gaps.append("leaf:corroboration_probe")
                _gap(f"Pack 探针失败 {probe.get('reason')}")
        finally:
            import shutil

            shutil.rmtree(tmp, ignore_errors=True)
    except Exception as exc:  # noqa: BLE001
        gaps.append("leaf:corroboration_probe")
        _gap(f"Pack 探针异常 {type(exc).__name__}")

    try:
        from app.features.resource_map import openapi_index, sql_index
        from app.features.resource_map.corroboration_pack import sync_pack_sql_hit

        apis = openapi_index.load_apis(proj)
        tabs = sql_index.load_table_names(proj)
        has_op = openapi_index.has_exact_form(apis, "BD_OPERATOR")
        sql_hit = sql_index.resolve_existing(proj, "T_BD_OPERATOR", index=tabs)
        _fact(f"project openapi_n={len(apis)} BD_OPERATOR_exact={has_op}")
        _fact(f"project sql T_BD_OPERATOR resolve={sql_hit}")
        if sql_hit and pack_p.is_file():
            pack = json.loads(pack_p.read_text(encoding="utf-8"))
            hits = ((pack.get("sql_match") or {}) if isinstance(pack.get("sql_match"), dict) else {}).get(
                "tables_hit"
            ) or []
            if not hits:
                # A2 代码探针：tmp 复制 pack 后 sync
                tmp2 = Path(tempfile.mkdtemp(prefix="arw_a2_"))
                try:
                    import shutil

                    leaf_resource_map_v1_dir(tmp2).mkdir(parents=True)
                    shutil.copy2(pack_p, leaf_resource_map_v1_dir(tmp2) / LEAF_PACK_FILENAME)
                    sync_pack_sql_hit(
                        tmp2,
                        proj,
                        {"form_id": "BD_OPERATOR"},
                    )
                    synced = json.loads(
                        (leaf_resource_map_v1_dir(tmp2) / LEAF_PACK_FILENAME).read_text(
                            encoding="utf-8"
                        )
                    )
                    synced_hits = (
                        (synced.get("sql_match") or {})
                        if isinstance(synced.get("sql_match"), dict)
                        else {}
                    ).get("tables_hit") or []
                    if synced_hits:
                        _ok(f"A2 代码可同步 sql_match.tables_hit={synced_hits}（盘面陈旧）")
                    else:
                        gaps.append("index:sql_resolve_but_pack_empty")
                        _gap("SQL 能 resolve 但 A2 sync 后仍空")
                finally:
                    import shutil

                    shutil.rmtree(tmp2, ignore_errors=True)
    except Exception as exc:  # noqa: BLE001
        _gap(f"索引探测失败 {type(exc).__name__}")
        gaps.append("index:error")

    return gaps


def run_pytest_core() -> tuple[int, str]:
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "tests/test_drain_capture_queue.py",
        "tests/test_gap_ledger_capture_plan.py",
        "tests/test_gap_ledger_side_ops_clickable.py",
        "tests/test_corroboration_pack.py",
        "tests/test_corroborate.py",
        "tests/test_closure_mode.py",
        "tests/test_web_rea_plan_and_strong.py",
        "tests/test_web_rea_orchestrate.py",
        "tests/test_resource_map_core.py",
        "tests/test_gold_rows_from_har.py",
        "tests/test_units_advance_and_r5.py",
        "tests/test_r5_capability_ct.py",
        "tests/test_r5_package_init_local_db.py",
        "-q",
        "--tb=line",
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    tail = "\n".join((proc.stdout or "").strip().splitlines()[-8:])
    return proc.returncode, tail


def main() -> int:
    ap = argparse.ArgumentParser(description="资料×REA 印证闭环就绪度审计 v1.2（FD-CORR-v1.2.1）")
    ap.add_argument("--leaf", type=Path, default=DEFAULT_LEAF)
    ap.add_argument("--project", type=Path, default=DEFAULT_PROJ)
    ap.add_argument("--pytest", action="store_true", help="附带跑核心 pytest")
    args = ap.parse_args()

    print("=== ARW 资料切片×活证印证闭环 · 就绪度审计 v1.2（FD-CORR-v1.2.1） ===")
    gaps: list[str] = []
    gaps.extend(audit_docs())
    gaps.extend(audit_code_wiring())
    gaps.extend(audit_leaf(Path(args.leaf), Path(args.project)))

    pytest_rc = None
    if args.pytest:
        print("=== 4) 核心 pytest ===")
        pytest_rc, tail = run_pytest_core()
        print(tail)
        if pytest_rc != 0:
            gaps.append("pytest_failed")
            _gap(f"pytest exit={pytest_rc}")
        else:
            _ok("核心 pytest 绿")

    print("=== 5) deep_reverse_chain_check ===")
    deep = subprocess.run(
        [sys.executable, str(ROOT / "scripts/deep_reverse_chain_check.py")],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    print((deep.stdout or "").strip())
    if deep.returncode != 0:
        gaps.append("deep_failed")
        _gap("deep_reverse_chain_check 失败")
    else:
        _ok("deep_reverse_chain_check 通过")

    uniq = sorted(set(gaps))
    print("=== 汇总 ===")
    print(
        json.dumps(
            {
                "schema": "arw.audit.corroboration_readiness.v1_2",
                "gap_count": len(uniq),
                "gaps": uniq,
                "pytest_rc": pytest_rc,
                "code_loop_ready": len(uniq) == 0,
            },
            ensure_ascii=False,
        )
    )
    if uniq:
        print("=== 结论：代码闭环未就绪（相对 FD-CORR-v1.2.1）；文档合同另判 ===")
        return 2
    print("=== 结论：相对 FD-CORR-v1.2.1 门禁已就绪 ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
