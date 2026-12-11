# -*- coding: utf-8 -*-
"""
Web-REA 受控编排总线（任意 Web · 厂商零耦合）。

作用：按 §11 在 R1 pack/gold 之后、expand/bind 之前可选执行 L0–L5；
      写出 R1/web_rea/v1/** + 投影 unit_bindings.json；失败记 reason，不假绿、不阻断旧 HAR 路径。
业务关联：架构落地-锁定-REA-Web §5/§11；FD-CORR C4b/C4（Pack 对照 + 印证，禁 path→binding）。
上游：reverse_jobs.run_leaf_reverse_pipeline（插入点）。
下游：unit_evidence.bind_units_evidence 消费 unit_bindings；R2–R5 相位不变。
绝对门禁：默认 on（全档）；可用 env/项目关闸；禁止写死厂商 API path；
         scenario JSON 不写明文密码；单步失败不影响其它 op；L5 仅在有有效 capture 后跑；
         Pack 仅 hints/score，禁止 api_binding.path=candidate.path；
         capture-browser-scenario 默认不传 --detail（兼容 REA 6.8.0；summary 须 CLI 支持+evidence_output）；
         scenario 出站须经 scenario_cli_wire 消毒；prior_hints 外置，禁止写入 CLI 入参。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol
from urllib.parse import urlparse

from adapters.rea.agentenv_bridge import try_build_agentenv
from adapters.rea.evidence_refs import build_evidence_ref, has_usable_response_body
from adapters.rea.har_inventory import build_har_inventory
from adapters.rea.local_config import cdp_reachable, load_rea_local, resolve_rea_bin
from adapters.rea.scenario_cli_wire import sanitize_scenario_for_cli
from adapters.rea.scenario_contract import (
    build_strong_web_scenario,
    scenario_as_launch,
    validate_strong_web_scenario,
)
from adapters.rea.web_rea_config import (
    DEFAULT_TIERS,
    is_web_rea_enabled,
    resolve_cdp_endpoint_hint,
    resolve_vendor,
    resolve_web_rea_tiers,
)
from app.features.projects.unit_evidence import BINDINGS_FILENAME
from app.features.resource_map.gold_from_capture import extract_gold_samples_from_capture

REPORT_SCHEMA = "arw.web_rea.report.v1"
OUTPUT_SCHEMA = "arw.web_rea.v1"

# §2 终锁 46 CLI（报告 used/skipped 清单真源）
LOCKED_WEB_CLI: tuple[str, ...] = (
    # A 被动观察 14
    "list-browser-targets",
    "inspect-web-page",
    "analyze-web-bundle",
    "observe-web-session",
    "observe-web-execution",
    "discover-webmcp-tools",
    "inspect-web-event-listeners",
    "capture-web-screenshot",
    "compare-web-captures",
    "compare-web-screenshots",
    "export-web-scripts",
    "trace-web-module-imports",
    "trace-web-source-location",
    "inspect-web-network-capture",
    # B scenario 1
    "capture-browser-scenario",
    # C JS 11
    "analyze-javascript-application",
    "recover-javascript-sources",
    "trace-application-feature",
    "trace-javascript-semantics",
    "compare-application-versions",
    "compare-javascript-export-shapes",
    "compare-source-to-bundle",
    "list-javascript-runtime-targets",
    "observe-javascript-runtime",
    "reconcile-javascript-runtime",
    "inspect-analysis-view",
    # D Electron 4
    "list-electron-targets",
    "inspect-electron-page",
    "capture-electron-scenario",
    "inspect-electron-fuses",
    # E 旁路 6
    "inspect-pcap-capture",
    "inspect-pcap-client",
    "inspect-packet-capture",
    "inspect-packet-fields",
    "capture-process",
    "compare-process-captures",
    # F Evidence 6
    "evidence-export",
    "evidence-import",
    "inspect-evidence-bundle",
    "compare",
    "build-reconstruction-obligation-ledger",
    "evaluate-reconstruction-coverage",
    # G AgentEnv 4
    "environment-build",
    "environment-export",
    "environment-serve",
    "environment-compare",
)

assert len(LOCKED_WEB_CLI) == 46


class VendorPlugin(Protocol):
    """
    功能：可选厂商插件（§11.3）；主路径禁止依赖具体实现。
    S4 前金蝶仍走现网 capture_form_scenario 双轨，不经本协议强制。
    """

    def discover_ops(self, page_evidence: dict[str, Any]) -> list[dict[str, Any]]:
        """从页证据发现候选 op（选择器/角色/文本）。"""

    def enrich_scenario(self, op: dict[str, Any], scenario: dict[str, Any]) -> dict[str, Any]:
        """按厂商习惯补强 scenario（不得写入明文密码）。"""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _write_json(path: Path, payload: dict[str, Any] | list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run_rea(
    rea_bin: str,
    args: list[str],
    *,
    timeout: float,
    cwd: Path | None = None,
) -> dict[str, Any]:
    """
    功能：受控调用 rea CLI；失败返回 ok=False + reason，绝不抛到主链。
    """
    cmd = [rea_bin, *args]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            cwd=str(cwd) if cwd else None,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "reason": "timeout", "cmd": cmd[-3:], "stdout": "", "stderr": ""}
    except OSError as exc:
        return {
            "ok": False,
            "reason": f"os_error:{type(exc).__name__}",
            "cmd": cmd[-3:],
            "stdout": "",
            "stderr": str(exc),
        }
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    parsed: Any = None
    text = stdout.strip()
    if text:
        try:
            parsed = json.loads(text.split("\n", 1)[0] if "\n" in text else text)
        except json.JSONDecodeError:
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "reason": "" if proc.returncode == 0 else f"exit:{proc.returncode}",
        "stdout": stdout[:200_000],
        "stderr": stderr[:50_000],
        "parsed": parsed,
        "cmd": args[:6],
    }


# capture-browser-scenario --detail 能力探测缓存（按 rea_bin）
_CAPTURE_DETAIL_HELP_CACHE: dict[str, bool] = {}


def _scenario_detail_mode() -> str:
    """
    功能：解析 ARW_WEB_REA_SCENARIO_DETAIL；默认 complete（不传 --detail）。
    业务含义：REA 6.8.0 无 capture --detail；官方默认亦为 complete。
    """
    raw = str(os.environ.get("ARW_WEB_REA_SCENARIO_DETAIL", "complete") or "complete").strip().lower()
    if raw in {"summary"}:
        return "summary"
    return "complete"


def _capture_scenario_cli_has_detail(rea_bin: str) -> bool:
    """功能：探测 `capture-browser-scenario --help` 是否广告 --detail。"""
    key = str(rea_bin or "")
    if not key:
        return False
    cached = _CAPTURE_DETAIL_HELP_CACHE.get(key)
    if cached is not None:
        return cached
    blob = ""
    try:
        proc = subprocess.run(
            [rea_bin, "capture-browser-scenario", "--help"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        blob = f"{proc.stdout or ''}{proc.stderr or ''}"
    except (OSError, subprocess.TimeoutExpired):
        blob = ""
    has = bool(re.search(r"(?m)^\s*--detail\b", blob)) or ("--detail <" in blob) or (
        "--detail <complete|summary>" in blob
    )
    # help 里常见行内广告：`--detail <complete|summary>`
    if not has:
        has = bool(re.search(r"--detail\s*<", blob))
    _CAPTURE_DETAIL_HELP_CACHE[key] = has
    return has


def _unknown_detail_flag(res: dict[str, Any] | None) -> bool:
    """功能：识别 Unknown flag: --detail（REA 6.8 capture 兼容）。"""
    if not isinstance(res, dict):
        return False
    parts: list[str] = []
    parsed = res.get("parsed")
    if isinstance(parsed, dict):
        parts.append(str(parsed.get("message") or ""))
        parts.append(str(parsed.get("error") or ""))
        parts.append(str(parsed.get("code") or ""))
    parts.append(str(res.get("stderr") or ""))
    parts.append(str(res.get("stdout") or ""))
    parts.append(str(res.get("reason") or ""))
    blob = " ".join(parts).lower()
    return "unknown flag" in blob and "--detail" in blob


def _build_capture_browser_scenario_args(
    *,
    scen_path: Path,
    evidence_output: Path | None,
    want_summary: bool,
    cli_has_detail: bool,
) -> list[str]:
    """
    功能：拼 capture-browser-scenario argv。
    合同：summary 仅当 CLI 支持 --detail，且必须带 --evidence_output（官方文档）。
    """
    args = ["capture-browser-scenario", str(scen_path), "--format", "json"]
    if want_summary and cli_has_detail and evidence_output is not None:
        evidence_output.parent.mkdir(parents=True, exist_ok=True)
        args.extend(
            [
                "--detail",
                "summary",
                "--evidence_output",
                str(Path(evidence_output).resolve()),
            ]
        )
    return args


def _run_capture_browser_scenario(
    *,
    rea_bin: str,
    scen_path: Path,
    evidence_dir: Path,
    timeout: float = 120,
) -> dict[str, Any]:
    """
    功能：调用 capture-browser-scenario；默认 complete；Unknown --detail 时剥参重试。
    业务含义：兼容 REA 6.8.0（无 flag）与新版（需 evidence_output）。
    """
    want_summary = _scenario_detail_mode() == "summary"
    cli_has = _capture_scenario_cli_has_detail(rea_bin) if want_summary else False
    evidence_out = Path(evidence_dir) / "scenario-evidence" if want_summary and cli_has else None
    args = _build_capture_browser_scenario_args(
        scen_path=Path(scen_path),
        evidence_output=evidence_out,
        want_summary=want_summary,
        cli_has_detail=cli_has,
    )
    res = _run_rea(rea_bin, args, timeout=timeout)
    if want_summary and cli_has and not res.get("ok") and _unknown_detail_flag(res):
        # 探测漏网 / 旧 shim：剥掉 detail 再跑一次
        args2 = _build_capture_browser_scenario_args(
            scen_path=Path(scen_path),
            evidence_output=None,
            want_summary=False,
            cli_has_detail=False,
        )
        res2 = _run_rea(rea_bin, args2, timeout=timeout)
        res2["detail_flag_stripped"] = True
        res2["prior_detail_error"] = (
            (res.get("parsed") or {}).get("message")
            if isinstance(res.get("parsed"), dict)
            else str(res.get("reason") or "")
        )
        return res2
    if evidence_out is not None:
        res["evidence_output"] = str(evidence_out.resolve())
    res["scenario_detail_mode"] = "summary" if (want_summary and cli_has) else "complete"
    return res


def _web_rea_root(r1_dir: Path) -> Path:
    return Path(r1_dir) / "web_rea" / "v1"


def _load_op_manifest(
    r1_dir: Path,
    *,
    explicit: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """
    功能：优先显式 op_manifest；否则从 checked_actions.parallel_actions 投影。
    业务含义：预核只提供发现，REA 负责核实调用方式；禁止编造厂商 path。
    """
    if explicit:
        return [dict(x) for x in explicit if isinstance(x, dict)]
    checked = _read_json(Path(r1_dir) / "checked_actions.json") or {}
    rows = checked.get("parallel_actions") or []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        oid = str(row.get("id") or row.get("op_id") or "").strip()
        title = str(row.get("title") or row.get("name") or oid).strip()
        if not oid and not title:
            continue
        out.append(
            {
                "op_id": oid or title,
                "title": title or oid,
                "selector": row.get("selector"),
                "role": row.get("role"),
                "text": row.get("text") or title,
                "steps": row.get("steps"),
            }
        )
    return out


def _iter_har_files(r1_dir: Path) -> list[Path]:
    """收集 R1 下可用 HAR（含 har/ 与顶层）。"""
    root = Path(r1_dir)
    found: list[Path] = []
    har_dir = root / "har"
    if har_dir.is_dir():
        for p in sorted(har_dir.iterdir()):
            if p.suffix.lower() in {".har", ".json"} and p.is_file():
                found.append(p)
    for p in sorted(root.glob("*.har")):
        if p.is_file() and p not in found:
            found.append(p)
    return found


def _url_path(url: str) -> str:
    try:
        parsed = urlparse(url)
        if parsed.path:
            return parsed.path
    except Exception:
        pass
    return url


def _extract_bindings_from_har(
    har_path: Path,
    ops: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    功能：从 HAR 条目确定性匹配 op（URL/postData 含 op_id 或 title）→ local_replay 绑定。
    绝对门禁：无命中不编造 path。
    """
    try:
        doc = json.loads(har_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        # 退化：纯文本命中
        try:
            text = har_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        return _extract_bindings_from_text(text, har_path, ops)

    entries = []
    if isinstance(doc, dict):
        log = doc.get("log") if isinstance(doc.get("log"), dict) else {}
        entries = list(log.get("entries") or [])
    if not entries:
        try:
            text = har_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        return _extract_bindings_from_text(text, har_path, ops)

    bindings: list[dict[str, Any]] = []
    seen: set[str] = set()
    for op in ops:
        oid = str(op.get("op_id") or "").strip()
        title = str(op.get("title") or "").strip()
        needles = [n for n in (oid, title) if n and n not in ("lookup",)]
        if not needles:
            continue
        hit_entry = None
        matched = None
        for ent in entries:
            if not isinstance(ent, dict):
                continue
            req = ent.get("request") if isinstance(ent.get("request"), dict) else {}
            url = str(req.get("url") or "")
            post = ""
            pd = req.get("postData")
            if isinstance(pd, dict):
                post = str(pd.get("text") or "")
            elif isinstance(pd, str):
                post = pd
            blob = f"{url}\n{post}"
            for n in needles:
                if n in blob:
                    hit_entry = ent
                    matched = n
                    break
            if hit_entry:
                break
        if not hit_entry or not matched:
            continue
        req = hit_entry.get("request") if isinstance(hit_entry.get("request"), dict) else {}
        url = str(req.get("url") or "")
        method = str(req.get("method") or "POST").upper()
        path = _url_path(url) or url or f"har:{har_path.name}"
        key = oid or title
        if key in seen:
            continue
        seen.add(key)
        status = None
        resp = hit_entry.get("response") if isinstance(hit_entry.get("response"), dict) else {}
        if resp:
            status = resp.get("status")
        bindings.append(
            {
                "op_id": oid or title,
                "gold_samples": 1,
                "har": str(har_path),
                "source": "web_rea.har_entry",
                "api_binding": {
                    "mode": "local_replay",
                    "method": method,
                    "path": path,
                    "recorded_response": {
                        "ok": True,
                        "source": "web_rea_har_entry",
                        "har_file": har_path.name,
                        "matched": matched,
                        "status": status,
                    },
                },
            }
        )
    return bindings


def _extract_bindings_from_text(
    text: str,
    har_path: Path,
    ops: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """文本 HAR 弱命中（与 unit_evidence 同口径，标注 source=web_rea）。"""
    out: list[dict[str, Any]] = []
    for op in ops:
        oid = str(op.get("op_id") or "").strip()
        title = str(op.get("title") or "").strip()
        needles = [n for n in (oid, title) if n and n not in ("lookup",)]
        if not needles:
            continue
        matched = next((n for n in needles if n in text), None)
        if not matched:
            continue
        m = re.search(r"https?://[^\s\"']+", text)
        url = m.group(0) if m else ""
        path = _url_path(url) if url else f"har:{har_path.name}"
        out.append(
            {
                "op_id": oid or title,
                "gold_samples": 1,
                "har": str(har_path),
                "source": "web_rea.har_text",
                "api_binding": {
                    "mode": "local_replay",
                    "method": "POST",
                    "path": path,
                    "recorded_response": {
                        "ok": True,
                        "source": "web_rea_har_text",
                        "har_file": har_path.name,
                        "matched": matched,
                    },
                },
            }
        )
    return out


def _merge_unit_bindings(
    r1_dir: Path,
    new_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    功能：投影写入 unit_bindings.json；已有 op_id 不覆盖（保护人工/旧绑定）。
    """
    path = Path(r1_dir) / BINDINGS_FILENAME
    existing_doc = _read_json(path) or {}
    existing_rows = [
        r for r in (existing_doc.get("bindings") or []) if isinstance(r, dict) and str(r.get("op_id") or "").strip()
    ]
    by_op: dict[str, dict[str, Any]] = {}
    for row in existing_rows:
        by_op[str(row["op_id"]).strip()] = row
    added = 0
    skipped_existing = 0
    for row in new_rows:
        oid = str(row.get("op_id") or "").strip()
        if not oid:
            continue
        if oid in by_op:
            skipped_existing += 1
            continue
        by_op[oid] = row
        added += 1
    payload = {
        "schema": "arw.unit_bindings.v1",
        "source": "web_rea_orchestrate",
        "updated_at": _utc_now(),
        "bindings": list(by_op.values()),
    }
    _write_json(path, payload)
    return {
        "path": str(path),
        "total": len(by_op),
        "added": added,
        "skipped_existing": skipped_existing,
    }


def _build_scenario_for_op(
    *,
    base_url: str,
    op: dict[str, Any],
    secret_user_env: str = "ARW_WEB_USER",
    secret_password_env: str = "ARW_WEB_PASSWORD",
    cdp_endpoint: str = "",
    cdp_reachable_flag: bool = False,
    target_id: str | None = None,
    executable_path: str | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    """
    功能：按 §13.E1 构造强 scenario；无 clickable → (None, reasons)。
    凭证：只引用环境变量名，不写明文。
    """
    scenario, reasons = build_strong_web_scenario(
        base_url=base_url,
        op=op,
        cdp_endpoint=cdp_endpoint or "http://127.0.0.1:9222",
        cdp_reachable=cdp_reachable_flag,
        target_id=target_id,
        executable_path=executable_path,
        secret_user_env=secret_user_env,
        secret_password_env=secret_password_env,
    )
    if scenario is None:
        return None, reasons or ["no_selector"]
    verr = validate_strong_web_scenario(scenario)
    # connect 缺 target 已在 build 回退 launch；其余硬缺则跳过
    hard = [r for r in verr if r in {"no_selector", "missing_response_body", "scenario_schema_mismatch"}]
    if hard:
        return None, hard
    return scenario, list(dict.fromkeys([*reasons, *[r for r in verr if r not in hard]]))


def _find_corroboration_pack_on_disk(r1_dir: Path) -> tuple[dict[str, Any] | None, str | None]:
    """功能：沿 R1 向上定位 先验/印证包/v1.json。"""
    from app.platform.workspace import leaf_corroboration_pack_path

    cur = Path(r1_dir)
    for _ in range(8):
        cand = leaf_corroboration_pack_path(cur)
        if cand.is_file():
            try:
                doc = json.loads(cand.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                doc = None
            if isinstance(doc, dict):
                doc.setdefault("path", str(cand))
                return doc, str(cand)
        if cur.parent == cur:
            break
        cur = cur.parent
    return None, None


def _resolve_corroboration_pack(
    r1_dir: Path,
    pack: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, str | None]:
    """
    功能：解析叶级 Corroboration Pack（入参优先；缺 path 时仍回填盘上路径）。
    业务含义：C4b 采前对照弹药；找不到不报错。
    """
    if isinstance(pack, dict) and not pack.get("skipped"):
        path = str(pack.get("path") or "").strip() or None
        if not path:
            _disk, disk_path = _find_corroboration_pack_on_disk(r1_dir)
            path = disk_path
            if path:
                pack = dict(pack)
                pack.setdefault("path", path)
        return pack, path
    return _find_corroboration_pack_on_disk(r1_dir)


def _prior_hints_from_pack(pack: dict[str, Any] | None) -> dict[str, Any] | None:
    """功能：从 Pack 生成 scenario.prior_hints（非 binding）。"""
    if not isinstance(pack, dict) or pack.get("skipped"):
        return None
    openapi = pack.get("openapi") if isinstance(pack.get("openapi"), dict) else {}
    sql = pack.get("sql") if isinstance(pack.get("sql"), dict) else {}
    cands = [
        {
            "method": c.get("method"),
            "path": c.get("path"),
            "summary": c.get("summary"),
        }
        for c in (openapi.get("candidates") or [])[:8]
        if isinstance(c, dict)
    ]
    return {
        "openapi_candidates_summary": cands,
        "sql_tables_hit": [str(t) for t in (sql.get("tables_hit") or [])[:12]],
        "openapi_status": openapi.get("status"),
        "sql_status": sql.get("status"),
        "note": "资料对照用；禁止写入 api_binding.path",
    }


def _mark_tool(report: dict[str, Any], name: str, *, used: bool, reason: str = "") -> None:
    inv = report.setdefault("inventory", {})
    used_list = inv.setdefault("used", [])
    skipped = inv.setdefault("skipped", {})
    if used:
        if name not in used_list:
            used_list.append(name)
        skipped.pop(name, None)
    else:
        if name not in used_list:
            skipped[name] = reason or "not_invoked"


def _init_report(*, tiers: frozenset[str], project_id: str, vendor: str) -> dict[str, Any]:
    skipped = {name: "pending" for name in LOCKED_WEB_CLI}
    return {
        "schema": REPORT_SCHEMA,
        "created_at": _utc_now(),
        "project_id": project_id,
        "vendor": vendor or None,
        "tiers_requested": sorted(tiers),
        "tiers_run": [],
        "ok": True,
        "reasons": [],
        "bindings_projected": 0,
        "inventory": {
            "locked_total": len(LOCKED_WEB_CLI),
            "used": [],
            "skipped": skipped,
        },
        "steps": [],
    }


def _tier_l0(
    *,
    rea_bin: str | None,
    r1_dir: Path,
    out_root: Path,
    base_url: str,
    cdp_endpoint: str,
    ops: list[dict[str, Any]],
    report: dict[str, Any],
    vendor_plugin: VendorPlugin | None,
    active_ops: list[dict[str, Any]] | None = None,
    plan_driven: bool = False,
    corroboration_pack: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """
    L0：看页 +（plan 驱动时）单 op scenario + HAR 检视 + 绑定投影。
    无 CDP 时：仍检视已有 HAR；无 plan 不批量主动点全 ops（G4）。
    Pack：仅 prior_hints + 采后 corroborate；禁 path→binding。
    """
    bindings: list[dict[str, Any]] = []
    page_dir = out_root / "page"
    network_dir = out_root / "network"
    scenarios_dir = out_root / "scenarios"
    page_dir.mkdir(parents=True, exist_ok=True)
    network_dir.mkdir(parents=True, exist_ok=True)
    scenarios_dir.mkdir(parents=True, exist_ok=True)

    target_id = ""
    cdp_ok = bool(cdp_endpoint) and cdp_reachable(cdp_endpoint)

    if rea_bin and cdp_ok:
        list_res = _run_rea(
            rea_bin,
            ["list-browser-targets", cdp_endpoint, "--format", "json"],
            timeout=30,
        )
        _write_json(page_dir / "list-browser-targets.json", {"result": list_res})
        _mark_tool(report, "list-browser-targets", used=list_res.get("ok", False), reason=str(list_res.get("reason") or ""))
        report["steps"].append({"tier": "L0", "tool": "list-browser-targets", "ok": list_res.get("ok")})
        parsed = list_res.get("parsed")
        # 解析：REA 6.x normalized_result.targets；兼容扁平 list/{targets:[]}
        candidates: list[Any] = []
        if isinstance(parsed, list):
            candidates = parsed
        elif isinstance(parsed, dict):
            norm = parsed.get("normalized_result")
            if isinstance(norm, dict) and isinstance(norm.get("targets"), list):
                candidates = norm["targets"]
            if not candidates:
                for key in ("targets", "pages", "items", "data"):
                    if isinstance(parsed.get(key), list):
                        candidates = parsed[key]
                        break
        page_candidates: list[dict[str, Any]] = []
        for item in candidates:
            if not isinstance(item, dict):
                continue
            typ = str(item.get("type") or "").strip().lower()
            if typ and typ not in {"page", "tab", ""}:
                continue
            page_candidates.append(item)
        scan = page_candidates or [c for c in candidates if isinstance(c, dict)]
        for item in scan:
            tid = str(item.get("id") or item.get("targetId") or item.get("target_id") or "").strip()
            url = str(item.get("url") or item.get("origin") or "")
            if not tid:
                continue
            if base_url and base_url.rstrip("/") not in url and urlparse(base_url).netloc not in url:
                continue
            target_id = tid
            break
        if not target_id and scan:
            first = scan[0]
            target_id = str(first.get("id") or first.get("targetId") or first.get("target_id") or "").strip()

        if target_id:
            insp = _run_rea(
                rea_bin,
                [
                    "inspect-web-page",
                    cdp_endpoint,
                    target_id,
                    "--format",
                    "json",
                    "--observation-ms",
                    "500",
                ],
                timeout=60,
            )
            _write_json(page_dir / "inspect-web-page.json", {"target_id": target_id, "result": insp})
            _mark_tool(report, "inspect-web-page", used=insp.get("ok", False), reason=str(insp.get("reason") or ""))
            report["steps"].append({"tier": "L0", "tool": "inspect-web-page", "ok": insp.get("ok")})
            if vendor_plugin and isinstance(insp.get("parsed"), dict):
                try:
                    extra = vendor_plugin.discover_ops(insp["parsed"])
                    for row in extra or []:
                        if isinstance(row, dict) and str(row.get("op_id") or "").strip():
                            ops.append(row)
                except Exception as exc:  # noqa: BLE001 — 插件失败不阻断
                    report["reasons"].append(f"vendor_discover_ops:{type(exc).__name__}")
        else:
            _mark_tool(report, "inspect-web-page", used=False, reason="no_target_id")
            report["reasons"].append("web_rea_unavailable:no_target")
    else:
        reason = "web_rea_unavailable:no_cdp" if not cdp_ok else "rea_cli_absent"
        if not rea_bin:
            reason = "rea_cli_absent"
        _mark_tool(report, "list-browser-targets", used=False, reason=reason)
        _mark_tool(report, "inspect-web-page", used=False, reason=reason)
        report["reasons"].append(reason)

    # HAR 检视（有文件即做；不依赖 CDP）
    har_files = _iter_har_files(r1_dir)
    if not har_files:
        _mark_tool(report, "inspect-web-network-capture", used=False, reason="no_har")
        report["reasons"].append("l0_no_har_for_inspect")
    else:
        any_ok = False
        for har in har_files[:8]:
            if rea_bin:
                res = _run_rea(
                    rea_bin,
                    ["inspect-web-network-capture", str(har), "har", "--format", "json"],
                    timeout=60,
                )
                _write_json(
                    network_dir / f"inspect-{har.stem}.json",
                    {"har": str(har), "result": {k: res.get(k) for k in ("ok", "reason", "returncode", "parsed")}},
                )
                if res.get("ok"):
                    any_ok = True
                report["steps"].append(
                    {"tier": "L0", "tool": "inspect-web-network-capture", "har": har.name, "ok": res.get("ok")}
                )
            # 无论 CLI 成败，从 HAR 投影绑定（有数据依据）
            bindings.extend(_extract_bindings_from_har(har, ops))
        _mark_tool(
            report,
            "inspect-web-network-capture",
            used=any_ok,
            reason="" if any_ok else ("har_bind_only" if bindings else "inspect_failed"),
        )

    # 主动 scenario：仅 plan 驱动的 active_ops（一动作一观测）；无 plan 不批量点
    scenario_used = False
    active = list(active_ops or []) if plan_driven else []
    report.setdefault("active", {"used": [], "per_op": {}, "skipped": {}})
    report.setdefault("passive", {"used": [], "skipped": {}})
    for name in ("list-browser-targets", "inspect-web-page", "inspect-web-network-capture", "observe-web-session"):
        if name in (report.get("inventory") or {}).get("used", []):
            report["passive"]["used"].append(name)

    if not plan_driven:
        report["active"]["skipped"]["capture-browser-scenario"] = "no_plan_skip_batch_active"
        _mark_tool(report, "capture-browser-scenario", used=False, reason="no_plan_skip_batch_active")
    elif not active:
        report["active"]["skipped"]["capture-browser-scenario"] = "plan_exhausted"
        _mark_tool(report, "capture-browser-scenario", used=False, reason="plan_exhausted")
        report["reasons"].append("plan_exhausted")

    for op in active:
        oid = str(op.get("op_id") or op.get("title") or "op").strip()
        op_dir = scenarios_dir / _safe_name(oid)
        op_dir.mkdir(parents=True, exist_ok=True)
        # CI-D1：纯 text → 页内 locate 升级；失败记 locate_failed（不进 kind=text）
        op_use = op if isinstance(op, dict) else {"op_id": oid}
        locate_rep: dict[str, Any] = {"skipped": True}
        try:
            from adapters.rea.locate_before_click import enrich_op_clickable_via_locate

            if cdp_ok and cdp_endpoint:
                op_use, locate_rep = enrich_op_clickable_via_locate(
                    op_use,
                    cdp_endpoint=cdp_endpoint,
                    target_id=str(target_id or ""),
                )
                _write_json(op_dir / "locate.json", locate_rep)
                if not locate_rep.get("ok") and not locate_rep.get("skipped"):
                    reason0 = str(locate_rep.get("reason") or "locate_failed")
                    lims = ["locate_before_click", reason0]
                    skip_doc = {
                        "ok": False,
                        "op_id": oid,
                        "reason": reason0,
                        "limitations": lims,
                        "locate": locate_rep,
                        "note": "CI-D1：页内 locate 失败；禁止 text locator 出站",
                    }
                    _write_json(op_dir / "skip.json", skip_doc)
                    _write_json(op_dir / "scenario.skip.json", skip_doc)
                    report["steps"].append(
                        {
                            "tier": "L0",
                            "tool": "locate-before-click",
                            "op_id": oid,
                            "ok": False,
                            "reason": reason0,
                        }
                    )
                    report["active"]["per_op"][oid] = {
                        "ok": False,
                        "skipped": True,
                        "reason": reason0,
                        "limitations": lims,
                        "locate": locate_rep,
                    }
                    if reason0 not in report["reasons"]:
                        report["reasons"].append(reason0)
                    continue
        except Exception as loc_exc:  # noqa: BLE001
            locate_rep = {"ok": False, "reason": "locate_failed", "detail": type(loc_exc).__name__}
            _write_json(op_dir / "locate.json", locate_rep)
        scenario, build_reasons = _build_scenario_for_op(
            base_url=base_url,
            op=op_use,
            cdp_endpoint=cdp_endpoint,
            cdp_reachable_flag=cdp_ok,
            target_id=target_id,
            executable_path=(
                str((load_rea_local() or {}).get("chrome_executable") or "").strip()
                or str((load_rea_local() or {}).get("chromium_path") or "").strip()
                or None
            ),
        )
        for br in build_reasons:
            if br and br not in report["reasons"]:
                report["reasons"].append(br)
        if scenario is None:
            reason0 = str((build_reasons or ["no_selector"])[0] or "no_selector")
            lims = ["scenario_skip", reason0]
            skip_doc = {
                "ok": False,
                "op_id": oid,
                "reason": reason0,
                "limitations": lims,
                "locate": locate_rep,
                "note": "CI-D.6：诚实 SKIP；禁止空壳冒充已捕",
            }
            _write_json(op_dir / "skip.json", skip_doc)
            _write_json(op_dir / "scenario.skip.json", skip_doc)
            try:
                from app.features.resource_map.corroborate import corroborate_live_vs_prior

                corr_skip = corroborate_live_vs_prior(
                    op_id=oid,
                    pack=corroboration_pack,
                    evidence_ref=None,
                    har_path=None,
                    scenario_dir=op_dir,
                )
            except Exception:  # noqa: BLE001
                corr_skip = {"ok": False, "limitations": lims}
            report["steps"].append(
                {
                    "tier": "L0",
                    "tool": "capture-browser-scenario",
                    "op_id": oid,
                    "ok": False,
                    "reason": reason0,
                    "limitations": lims,
                }
            )
            report["active"]["per_op"][oid] = {
                "ok": False,
                "skipped": True,
                "reason": reason0,
                "limitations": lims,
                "corroboration": {
                    k: corr_skip.get(k)
                    for k in ("ok", "openapi_score", "sql_field_hit", "limitations", "next_action", "path")
                },
            }
            continue
        if vendor_plugin:
            try:
                scenario = vendor_plugin.enrich_scenario(op, scenario)
            except Exception as exc:  # noqa: BLE001
                report["reasons"].append(f"vendor_enrich:{oid}:{type(exc).__name__}")
        hints = _prior_hints_from_pack(corroboration_pack)
        if hints:
            # C4b：印证提示外置；禁止写入 scenario 线缆
            _write_json(op_dir / "prior_hints.json", hints)
        wire, wire_issues = sanitize_scenario_for_cli(scenario if isinstance(scenario, dict) else None)
        if wire is None:
            reason_w = str((wire_issues or ["scenario_schema_mismatch"])[0] or "scenario_schema_mismatch")
            for wi in wire_issues:
                if wi and wi not in report["reasons"]:
                    report["reasons"].append(wi)
            lims = ["scenario_wire_reject", reason_w, *wire_issues[:5]]
            skip_wire = {
                "ok": False,
                "op_id": oid,
                "reason": reason_w,
                "limitations": lims,
                "wire_issues": wire_issues,
            }
            _write_json(op_dir / "skip.json", skip_wire)
            _write_json(op_dir / "scenario.skip.json", skip_wire)
            report["steps"].append(
                {
                    "tier": "L0",
                    "tool": "capture-browser-scenario",
                    "op_id": oid,
                    "ok": False,
                    "reason": reason_w,
                    "limitations": lims,
                }
            )
            report["active"]["per_op"][oid] = {
                "ok": False,
                "skipped": True,
                "reason": reason_w,
                "limitations": lims,
            }
            continue
        scen_path = op_dir / "scenario.json"
        _write_json(scen_path, wire)
        scenario = wire
        if not rea_bin:
            report["steps"].append(
                {"tier": "L0", "tool": "capture-browser-scenario", "op_id": oid, "ok": False, "reason": "rea_cli_absent"}
            )
            report["active"]["per_op"][oid] = {"ok": False, "reason": "rea_cli_absent"}
            continue
        # 方案 C：默认 complete（不传 --detail）；兼容 REA 6.8.0
        res = _run_capture_browser_scenario(
            rea_bin=rea_bin,
            scen_path=scen_path,
            evidence_dir=op_dir,
            timeout=120,
        )
        # connect 失败 → 一次 launch 回退（同样走兼容 argv + 再消毒）
        if (
            not res.get("ok")
            and isinstance(scenario.get("browser"), dict)
            and scenario["browser"].get("mode") == "connect"
            and not _unknown_detail_flag(res)
        ):
            launch_scen = scenario_as_launch(
                scenario,
                executable_path=str((load_rea_local() or {}).get("chromium_path") or "") or None,
            )
            launch_wire, launch_issues = sanitize_scenario_for_cli(launch_scen)
            if launch_wire is not None:
                _write_json(scen_path, launch_wire)
                res = _run_capture_browser_scenario(
                    rea_bin=rea_bin,
                    scen_path=scen_path,
                    evidence_dir=op_dir,
                    timeout=120,
                )
                report["reasons"].append("cdp_connect_scenario_failed_fallback_launch")
                scenario = launch_wire
            else:
                for li in launch_issues:
                    if li and li not in report["reasons"]:
                        report["reasons"].append(li)
        if res.get("detail_flag_stripped"):
            report["reasons"].append("capture_detail_flag_stripped_retry")
        out_path = op_dir / "result.json"
        result_doc = {k: res.get(k) for k in ("ok", "reason", "returncode", "parsed")}
        for extra in ("scenario_detail_mode", "detail_flag_stripped", "evidence_output"):
            if extra in res:
                result_doc[extra] = res.get(extra)
        _write_json(out_path, {"op_id": oid, "result": result_doc})
        evidence_ref = build_evidence_ref(
            parsed=res.get("parsed") if isinstance(res.get("parsed"), dict) else None,
            local_paths=[str(scen_path), str(out_path)],
        )
        gold_samples = extract_gold_samples_from_capture(
            har_path=None,
            scenario_result=res.get("parsed") if isinstance(res.get("parsed"), dict) else {"result": res},
            min_samples=2,
        )
        body_ok = bool(res.get("ok")) and (
            has_usable_response_body(evidence_ref, parsed=res.get("parsed") if isinstance(res.get("parsed"), dict) else None)
            or bool(gold_samples)
        )
        if res.get("ok") and not body_ok:
            if isinstance(evidence_ref, dict):
                lims = list(evidence_ref.get("limitations") or [])
                if "missing_response_body" not in lims:
                    lims.append("missing_response_body")
                evidence_ref["limitations"] = lims
            report["reasons"].append("missing_response_body")
        report["steps"].append(
            {
                "tier": "L0",
                "tool": "capture-browser-scenario",
                "op_id": oid,
                "ok": bool(res.get("ok") and body_ok),
                "reason": res.get("reason") or ("" if body_ok else "missing_response_body"),
            }
        )
        fail_reason = ""
        if not (res.get("ok") and body_ok):
            parsed_fail = res.get("parsed") if isinstance(res.get("parsed"), dict) else {}
            code = str(parsed_fail.get("code") or "").strip()
            cat = str(parsed_fail.get("category") or "").strip()
            if code or cat:
                fail_reason = code or cat
            else:
                fail_reason = str(res.get("reason") or "capture_failed")
            if not body_ok and res.get("ok"):
                fail_reason = "missing_response_body"
        per = {
            "ok": bool(res.get("ok") and body_ok),
            "scenario_path": str(scen_path),
            "result_path": str(out_path),
            "evidence_ref": evidence_ref,
            "gold": len(gold_samples),
            "bindings": 0,
            "body_limits_applied": (scenario.get("capture") or {}).get("limits"),
            "reason": fail_reason,
        }
        try:
            from app.features.resource_map.corroborate import corroborate_live_vs_prior

            corr = corroborate_live_vs_prior(
                op_id=oid,
                pack=corroboration_pack,
                evidence_ref=evidence_ref if isinstance(evidence_ref, dict) else None,
                har_path=None,
                scenario_dir=op_dir,
            )
            per["corroboration"] = {
                k: corr.get(k)
                for k in ("ok", "openapi_score", "sql_field_hit", "limitations", "next_action", "path")
            }
            if corr.get("path"):
                report.setdefault("corroboration_paths", {})[oid] = str(corr.get("path"))
        except Exception as corr_exc:  # noqa: BLE001
            per["corroboration_error"] = type(corr_exc).__name__
        if res.get("ok") and body_ok:
            scenario_used = True
            bind = _binding_from_scenario_result(oid, res.get("parsed"), out_path)
            if bind:
                if gold_samples:
                    bind["gold_samples"] = gold_samples
                    bind["gold_samples_count"] = len(gold_samples)
                bind["source"] = "web_rea.scenario"
                bind["evidence_ref"] = evidence_ref
                bindings.append(bind)
                per["bindings"] = 1
            if "capture-browser-scenario" not in report["active"]["used"]:
                report["active"]["used"].append("capture-browser-scenario")
        else:
            if rea_bin and cdp_ok and target_id:
                obs = _run_rea(
                    rea_bin,
                    ["observe-web-session", cdp_endpoint, target_id, "--format", "json"],
                    timeout=45,
                )
                _mark_tool(
                    report,
                    "observe-web-session",
                    used=bool(obs.get("ok")),
                    reason=str(obs.get("reason") or "scenario_fallback"),
                )
                report["steps"].append(
                    {"tier": "L0", "tool": "observe-web-session", "op_id": oid, "ok": obs.get("ok")}
                )
                if obs.get("ok") and "observe-web-session" not in report["passive"]["used"]:
                    report["passive"]["used"].append("observe-web-session")
        report["active"]["per_op"][oid] = per

    _mark_tool(
        report,
        "capture-browser-scenario",
        used=scenario_used,
        reason="" if scenario_used else ("no_successful_scenario" if plan_driven else "no_plan_skip_batch_active"),
    )

    # HAR 库存投影（E2）
    if str(os.environ.get("ARW_WEB_REA_HAR_INVENTORY", "1") or "1").strip().lower() not in {
        "0",
        "false",
        "off",
    }:
        inv_dir = out_root / "inventory"
        inv_dir.mkdir(parents=True, exist_ok=True)
        har_files = _iter_har_files(r1_dir)
        if har_files:
            inv = build_har_inventory(har_files, op_id=(active[0].get("op_id") if active else None))
            inv_path = inv_dir / ("session.json" if not active else f"{_safe_name(str(active[0].get('op_id')))}.json")
            _write_json(inv_path, inv)
            report["har_inventory_path"] = str(inv_path)

    # 观察候选（冷启动/被动）— 不定案
    obs_path = out_root / "observe_candidates.json"
    if not obs_path.is_file():
        _write_json(
            obs_path,
            {
                "schema": "arw.web_rea.observe_candidates.v1",
                "items": [],
                "note": "由被动观察填充；无 source_ref 的项不得回写 clickable",
            },
        )

    # evidence-export：若有 scenario 结果文件则尝试规范化
    evidence_candidates = list(scenarios_dir.glob("*.result.json"))
    if rea_bin and evidence_candidates:
        src = evidence_candidates[0]
        dest = out_root / "evidence" / "export.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        # 仅当文件像 Evidence 时；失败记 reason
        exp = _run_rea(
            rea_bin,
            ["evidence-export", str(src), str(dest), "--overwrite", "--format", "json"],
            timeout=45,
        )
        _mark_tool(report, "evidence-export", used=bool(exp.get("ok")), reason=str(exp.get("reason") or ""))
        report["steps"].append({"tier": "L0", "tool": "evidence-export", "ok": exp.get("ok")})
    else:
        _mark_tool(report, "evidence-export", used=False, reason="no_evidence_candidate")

    report["tiers_run"].append("L0")
    # 去重 bindings
    dedup: dict[str, dict[str, Any]] = {}
    for row in bindings:
        oid = str(row.get("op_id") or "").strip()
        if oid and oid not in dedup:
            dedup[oid] = row
    return list(dedup.values())


def _binding_from_scenario_result(
    op_id: str,
    parsed: Any,
    result_path: Path,
) -> dict[str, Any] | None:
    """从 scenario 解析结果抽 path；抽不到返回 None。"""
    blob = ""
    if isinstance(parsed, dict):
        blob = json.dumps(parsed, ensure_ascii=False)
    elif isinstance(parsed, str):
        blob = parsed
    if not blob:
        return None
    m = re.search(r"https?://[^\s\"']+", blob)
    if not m:
        # 相对 path
        m2 = re.search(r"\"path\"\s*:\s*\"(/[^\"]+)\"", blob)
        path = m2.group(1) if m2 else ""
    else:
        path = _url_path(m.group(0))
    if not path:
        return None
    return {
        "op_id": op_id,
        "gold_samples": 1,
        "har": str(result_path),
        "source": "web_rea.scenario",
        "api_binding": {
            "mode": "local_replay",
            "method": "POST",
            "path": path,
            "recorded_response": {
                "ok": True,
                "source": "web_rea_scenario",
                "matched": op_id,
            },
        },
    }


def _safe_name(raw: str) -> str:
    s = re.sub(r"[^\w.\-]+", "_", str(raw or "op"), flags=re.UNICODE)
    return (s[:80] or "op").strip("._") or "op"


def _tier_l1(
    *,
    rea_bin: str | None,
    out_root: Path,
    cdp_endpoint: str,
    report: dict[str, Any],
) -> None:
    """L1：拆包 / export / 静态主链（有 CDP target 与页证据才深入）。"""
    page_meta = _read_json(out_root / "page" / "inspect-web-page.json") or {}
    target_id = str(page_meta.get("target_id") or "").strip()
    cdp_ok = bool(cdp_endpoint) and cdp_reachable(cdp_endpoint)
    bundle_dir = out_root / "bundle"
    bundle_dir.mkdir(parents=True, exist_ok=True)

    if not (rea_bin and cdp_ok and target_id):
        reason = "l1_skipped_no_cdp_or_target"
        for tool in (
            "analyze-web-bundle",
            "export-web-scripts",
            "recover-javascript-sources",
            "analyze-javascript-application",
            "trace-web-module-imports",
            "trace-web-source-location",
            "discover-webmcp-tools",
            "inspect-web-event-listeners",
        ):
            _mark_tool(report, tool, used=False, reason=reason)
        report["reasons"].append(reason)
        report["tiers_run"].append("L1")
        return

    assert rea_bin is not None
    bundle_res = _run_rea(
        rea_bin,
        [
            "analyze-web-bundle",
            cdp_endpoint,
            target_id,
            "--format",
            "json",
            "--detail",
            "summary",
            "--evidence_output",
            str(bundle_dir / "bundle-evidence"),
        ],
        timeout=180,
    )
    _write_json(bundle_dir / "analyze-web-bundle.json", {"result": {k: bundle_res.get(k) for k in ("ok", "reason", "returncode")}})
    _mark_tool(report, "analyze-web-bundle", used=bool(bundle_res.get("ok")), reason=str(bundle_res.get("reason") or ""))
    report["steps"].append({"tier": "L1", "tool": "analyze-web-bundle", "ok": bundle_res.get("ok")})

    # export-web-scripts 需要 capturePath；优先用 inspect-web-page 落盘
    capture_path = out_root / "page" / "inspect-web-page.json"
    scripts_out = bundle_dir / "scripts"
    if capture_path.is_file() and not scripts_out.exists():
        exp = _run_rea(
            rea_bin,
            ["export-web-scripts", str(capture_path), str(scripts_out)],
            timeout=90,
        )
        _mark_tool(report, "export-web-scripts", used=bool(exp.get("ok")), reason=str(exp.get("reason") or ""))
        report["steps"].append({"tier": "L1", "tool": "export-web-scripts", "ok": exp.get("ok")})
    else:
        _mark_tool(report, "export-web-scripts", used=False, reason="no_capture_or_exists")

    for tool in (
        "discover-webmcp-tools",
        "inspect-web-event-listeners",
        "recover-javascript-sources",
        "analyze-javascript-application",
        "trace-web-module-imports",
        "trace-web-source-location",
    ):
        # 可选加深：有 scripts 目录才 analyze-javascript-application
        if tool == "analyze-javascript-application" and scripts_out.is_dir() and rea_bin:
            res = _run_rea(
                rea_bin,
                ["analyze-javascript-application", str(scripts_out), "--format", "json"],
                timeout=180,
            )
            _write_json(bundle_dir / "analyze-javascript-application.json", {"ok": res.get("ok"), "reason": res.get("reason")})
            _mark_tool(report, tool, used=bool(res.get("ok")), reason=str(res.get("reason") or ""))
            report["steps"].append({"tier": "L1", "tool": tool, "ok": res.get("ok")})
        elif tool == "discover-webmcp-tools" and rea_bin:
            res = _run_rea(
                rea_bin,
                [tool, cdp_endpoint, target_id, "--format", "json"],
                timeout=60,
            )
            _mark_tool(report, tool, used=bool(res.get("ok")), reason=str(res.get("reason") or ""))
            report["steps"].append({"tier": "L1", "tool": tool, "ok": res.get("ok")})
        elif tool == "inspect-web-event-listeners":
            # §13.E5 深档：默认关
            deep = str(os.environ.get("ARW_WEB_REA_DEEP", "0") or "0").strip().lower() in {
                "1",
                "true",
                "yes",
                "on",
            }
            if deep and rea_bin:
                res = _run_rea(
                    rea_bin,
                    [tool, cdp_endpoint, target_id, "--format", "json"],
                    timeout=60,
                )
                _mark_tool(report, tool, used=bool(res.get("ok")), reason=str(res.get("reason") or ""))
                report["steps"].append({"tier": "L1", "tool": tool, "ok": res.get("ok")})
            else:
                _mark_tool(report, tool, used=False, reason="deep_disabled")
        else:
            _mark_tool(report, tool, used=False, reason="deferred_optional")

    report["tiers_run"].append("L1")


def _tier_l2(
    *,
    rea_bin: str | None,
    out_root: Path,
    report: dict[str, Any],
) -> None:
    """L2：覆盖率/compare（有证据才评；失败不阻断绑定）。"""
    tools = (
        "observe-javascript-runtime",
        "reconcile-javascript-runtime",
        "list-javascript-runtime-targets",
        "compare-web-captures",
        "compare-web-screenshots",
        "compare",
        "evaluate-reconstruction-coverage",
        "build-reconstruction-obligation-ledger",
        "inspect-analysis-view",
        "trace-application-feature",
        "trace-javascript-semantics",
        "compare-application-versions",
        "compare-javascript-export-shapes",
        "compare-source-to-bundle",
        "capture-web-screenshot",
        "observe-web-execution",
    )
    deep = str(os.environ.get("ARW_WEB_REA_DEEP", "0") or "0").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    deep_tools = frozenset(
        {
            "observe-web-execution",
            "compare-web-captures",
            "compare-web-screenshots",
        }
    )
    if not rea_bin:
        for t in tools:
            _mark_tool(report, t, used=False, reason="rea_cli_absent")
        report["tiers_run"].append("L2")
        return
    if not deep:
        for t in deep_tools:
            _mark_tool(report, t, used=False, reason="deep_disabled")

    # evaluate-reconstruction-coverage 需要 workflow JSON；无则跳过
    workflow = {
        "schema": "arw.web_rea.coverage_probe.v1",
        "artifacts": [
            str(p) for p in (out_root / "network").glob("*.json")
        ][:5],
    }
    wf_path = out_root / "coverage" / "workflow.json"
    _write_json(wf_path, workflow)
    cov = _run_rea(
        rea_bin,
        ["evaluate-reconstruction-coverage", str(wf_path), "--format", "json"],
        timeout=60,
    )
    _write_json(out_root / "coverage" / "evaluate.json", {"ok": cov.get("ok"), "reason": cov.get("reason")})
    _mark_tool(
        report,
        "evaluate-reconstruction-coverage",
        used=bool(cov.get("ok")),
        reason=str(cov.get("reason") or ""),
    )
    report["steps"].append({"tier": "L2", "tool": "evaluate-reconstruction-coverage", "ok": cov.get("ok")})
    for t in tools:
        if t == "evaluate-reconstruction-coverage":
            continue
        if t in deep_tools and not deep:
            _mark_tool(report, t, used=False, reason="deep_disabled")
            continue
        _mark_tool(report, t, used=False, reason="l2_optional_not_required")
    report["tiers_run"].append("L2")


def _tier_l3_l4(report: dict[str, Any], *, enable_l3: bool, enable_l4: bool) -> None:
    """L3 Electron / L4 pcap：仅显式开；默认标记 skipped。"""
    l3 = (
        "list-electron-targets",
        "inspect-electron-page",
        "capture-electron-scenario",
        "inspect-electron-fuses",
    )
    l4 = (
        "inspect-pcap-capture",
        "inspect-pcap-client",
        "inspect-packet-capture",
        "inspect-packet-fields",
        "capture-process",
        "compare-process-captures",
    )
    for t in l3:
        _mark_tool(report, t, used=False, reason="l3_disabled" if not enable_l3 else "no_electron_target")
    for t in l4:
        _mark_tool(report, t, used=False, reason="l4_disabled" if not enable_l4 else "no_pcap")
    if enable_l3:
        report["tiers_run"].append("L3")
        report["reasons"].append("l3_enabled_but_no_target")
    if enable_l4:
        report["tiers_run"].append("L4")
        report["reasons"].append("l4_enabled_but_no_pcap")


def _tier_l5(
    *,
    rea_bin: str | None,
    r1_dir: Path,
    out_root: Path,
    report: dict[str, Any],
    capture_plan: dict[str, Any] | None = None,
) -> None:
    """
    L5 AgentEnv：优先 plan 已 captured 的 har/evidence；无 body → skipped；失败不挡绑定。
    """
    env_dir = out_root / "agentenv"
    env_dir.mkdir(parents=True, exist_ok=True)
    har_files = _iter_har_files(r1_dir)
    # plan 优先
    plan_har: Path | None = None
    if isinstance(capture_plan, dict):
        for q in capture_plan.get("queue") or []:
            if not isinstance(q, dict) or q.get("status") != "captured":
                continue
            hp = str(q.get("har_path") or "").strip()
            if hp and Path(hp).is_file():
                plan_har = Path(hp)
                break
            sp = str(q.get("scenario_path") or "").strip()
            if sp:
                result = Path(sp).parent / "result.json"
                if result.is_file():
                    plan_har = result
                    break

    capture = plan_har or (har_files[0] if har_files else None)
    # 是否有 response body：有 HAR 文件默认 True；result.json 需看 limitations
    has_body = False
    if capture is not None and capture.suffix.lower() in {".har", ".json"}:
        has_body = True
        if capture.name == "result.json":
            try:
                doc = json.loads(capture.read_text(encoding="utf-8"))
                lims = []
                if isinstance(doc, dict):
                    er = (doc.get("evidence_ref") or {}) if isinstance(doc.get("evidence_ref"), dict) else {}
                    lims = list(er.get("limitations") or [])
                if "missing_response_body" in lims or "response_body_unavailable_over_limit" in lims:
                    has_body = False
            except (OSError, json.JSONDecodeError):
                has_body = False

    if not rea_bin:
        for t in ("environment-build", "environment-export", "environment-serve", "environment-compare"):
            _mark_tool(report, t, used=False, reason="rea_cli_absent")
        report["tiers_run"].append("L5")
        return

    if capture is None:
        for t in ("environment-build", "environment-export", "environment-serve", "environment-compare"):
            _mark_tool(report, t, used=False, reason="no_capture_for_env")
        report["reasons"].append("l5_skipped_no_capture")
        report["tiers_run"].append("L5")
        return

    result = try_build_agentenv(
        rea_bin=rea_bin,
        capture_evidence_or_har=capture,
        out_dir=env_dir,
        has_response_body=has_body,
    )
    used_build = bool(result.get("ok")) and not result.get("skipped")
    _mark_tool(
        report,
        "environment-build",
        used=used_build,
        reason=str(result.get("reason") or ""),
    )
    _mark_tool(
        report,
        "environment-export",
        used=used_build and bool(result.get("bundle_path")),
        reason=str(result.get("reason") or ""),
    )
    report["steps"].append(
        {
            "tier": "L5",
            "tool": "environment-build",
            "ok": bool(result.get("ok")),
            "skipped": bool(result.get("skipped")),
            "reason": result.get("reason") or "",
            "withheld_ops": result.get("withheld_ops") or [],
        }
    )
    if result.get("skipped") and result.get("reason"):
        report["reasons"].append(str(result.get("reason")))
    if result.get("withheld_ops"):
        report["agentenv_withheld"] = result.get("withheld_ops")

    _mark_tool(report, "environment-serve", used=False, reason="not_in_job_path_use_cli")
    _mark_tool(report, "environment-compare", used=False, reason="no_probe_in_job")
    report["tiers_run"].append("L5")


def run_web_rea_orchestrate(
    *,
    r1_dir: Path,
    project_id: str,
    base_url: str = "",
    form_id: str = "",
    verb: str = "",
    op_manifest: list[dict[str, Any]] | None = None,
    cdp_endpoint: str | None = None,
    vendor_plugin: VendorPlugin | None = None,
    force_enabled: bool | None = None,
    capture_plan: dict[str, Any] | None = None,
    active_op_id: str | None = None,
    corroboration_pack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    功能：Web-REA 编排入口。关闭时立即 skipped，不写盘、不调 CLI。
    新参：capture_plan / active_op_id → L0 主动档仅跑一 op（一动作一观测）。
    新参：corroboration_pack → C4b 采前对照 + C4 采后印证（禁 path→binding）。
    返回：{ok, skipped?, report_path?, bindings_projected, reasons, tiers_run, ...}
    业务含义：增强 R1 证据面；不改变 R2–R5 相位与硬闸。
    """
    enabled = bool(force_enabled) if force_enabled is not None else is_web_rea_enabled(project_id)
    if not enabled:
        return {
            "ok": True,
            "skipped": True,
            "reason": "web_rea_disabled",
            "bindings_projected": 0,
            "tiers_run": [],
        }

    r1 = Path(r1_dir)
    tiers = resolve_web_rea_tiers(project_id)
    vendor = resolve_vendor(project_id)
    # form_id/verb 仅作报告上下文，禁止用于厂商 path 生成
    _ = (form_id, verb)

    cfg = load_rea_local() or {}
    rea_bin = resolve_rea_bin(cfg if isinstance(cfg, dict) else None)
    cdp = (cdp_endpoint or resolve_cdp_endpoint_hint(project_id) or str(cfg.get("cdp_endpoint") or "")).strip()
    if not cdp:
        cdp = "http://127.0.0.1:9222"

    out_root = _web_rea_root(r1)
    out_root.mkdir(parents=True, exist_ok=True)
    report = _init_report(tiers=tiers, project_id=project_id, vendor=vendor)
    report["base_url"] = base_url or None
    report["rea_bin"] = rea_bin
    report["cdp_endpoint"] = cdp
    report["cdp_reachable"] = cdp_reachable(cdp)

    ops = _load_op_manifest(r1, explicit=op_manifest)
    report["op_manifest_count"] = len(ops)
    bindings: list[dict[str, Any]] = []

    plan_driven = isinstance(capture_plan, dict) or bool(str(active_op_id or "").strip())
    active_ops: list[dict[str, Any]] = []
    resolved_active = str(active_op_id or "").strip()
    if not resolved_active and isinstance(capture_plan, dict):
        from app.features.resource_map.capture_plan import select_active_op

        sel = select_active_op(capture_plan)
        if sel:
            resolved_active = str(sel.get("op_id") or "").strip()
    if resolved_active:
        for op in ops:
            if str(op.get("op_id") or "").strip() == resolved_active:
                active_ops = [op]
                break
        if not active_ops:
            active_ops = [{"op_id": resolved_active, "title": resolved_active, "text": resolved_active}]
    report["capture_plan_ref"] = (
        str(capture_plan.get("path") or "") if isinstance(capture_plan, dict) else None
    )
    report["active_op_id"] = resolved_active or None
    pack_doc, pack_path = _resolve_corroboration_pack(r1, corroboration_pack)
    report["corroboration_ref"] = pack_path
    if pack_path:
        report["corroboration_pack_status"] = {
            "openapi": ((pack_doc or {}).get("openapi") or {}).get("status") if isinstance(pack_doc, dict) else None,
            "sql": ((pack_doc or {}).get("sql") or {}).get("status") if isinstance(pack_doc, dict) else None,
            "rules": (pack_doc or {}).get("rules_status") if isinstance(pack_doc, dict) else None,
        }

    try:
        if "L0" in tiers:
            bindings = _tier_l0(
                rea_bin=rea_bin,
                r1_dir=r1,
                out_root=out_root,
                base_url=base_url,
                cdp_endpoint=cdp,
                ops=ops,
                report=report,
                vendor_plugin=vendor_plugin,
                active_ops=active_ops,
                plan_driven=plan_driven,
                corroboration_pack=pack_doc,
            )
        else:
            report["reasons"].append("l0_not_in_tiers")

        if "L1" in tiers:
            _tier_l1(rea_bin=rea_bin, out_root=out_root, cdp_endpoint=cdp, report=report)
            # E4：静态 hints 不定案
            static_path = out_root / "static_hints.json"
            if not static_path.is_file():
                _write_json(
                    static_path,
                    {
                        "schema": "arw.web_rea.static_hints.v1",
                        "items": [],
                        "note": "analyze-web-bundle 成功后回写；禁止写入 api_binding.path",
                    },
                )

        if "L2" in tiers:
            _tier_l2(rea_bin=rea_bin, out_root=out_root, report=report)

        _tier_l3_l4(report, enable_l3="L3" in tiers, enable_l4="L4" in tiers)

        if "L5" in tiers:
            _tier_l5(
                rea_bin=rea_bin,
                r1_dir=r1,
                out_root=out_root,
                report=report,
                capture_plan=capture_plan if isinstance(capture_plan, dict) else None,
            )

        merge_meta = _merge_unit_bindings(r1, bindings)
        report["bindings_projected"] = int(merge_meta.get("added") or 0)
        report["bindings_merge"] = merge_meta

        # L0 全灭且无回退绑定 → 显式不可用（仍不抛；旧 HAR bind 可继续）
        l0_tools_used = [
            t
            for t in ("list-browser-targets", "inspect-web-page", "inspect-web-network-capture", "capture-browser-scenario")
            if t in (report.get("inventory") or {}).get("used", [])
        ]
        if "L0" in tiers and not l0_tools_used and not bindings:
            report["ok"] = False
            if "web_rea_unavailable" not in " ".join(report.get("reasons") or []):
                report["reasons"].append("web_rea_unavailable:l0_empty")
        else:
            # 有 HAR 回退绑定也算编排产出 ok（即使 CDP 不可用）
            report["ok"] = True

    except Exception as exc:  # noqa: BLE001 — 编排异常不得打穿 R1
        report["ok"] = False
        report["reasons"].append(f"orchestrate_exception:{type(exc).__name__}:{exc}")

    # 收尾：pending → not_invoked
    skipped = (report.get("inventory") or {}).get("skipped") or {}
    for name, reason in list(skipped.items()):
        if reason == "pending":
            skipped[name] = "not_invoked_this_run"
    report["finished_at"] = _utc_now()
    report_path = out_root / "report.json"
    _write_json(report_path, report)

    return {
        "ok": bool(report.get("ok")),
        "skipped": False,
        "report_path": str(report_path),
        "out_root": str(out_root),
        "bindings_projected": int(report.get("bindings_projected") or 0),
        "tiers_run": list(report.get("tiers_run") or []),
        "reasons": list(report.get("reasons") or []),
        "inventory_used": list((report.get("inventory") or {}).get("used") or []),
        "inventory_used_count": len((report.get("inventory") or {}).get("used") or []),
        "active_op_id": report.get("active_op_id"),
        "capture_plan_ref": report.get("capture_plan_ref"),
        "corroboration_ref": report.get("corroboration_ref"),
    }


def check_capture_infra(*, base_url: str = "", project_id: str = "") -> dict[str, Any]:
    """
    功能：全量取证前基础设施硬检查（CI-C）。
    返回：{ok, reason, rea_bin, cdp, target_id}；永不 raise。
    CDP 解析顺序：ARW_WEB_REA_CDP → 本机 rea local cdp_endpoint → 项目 web_rea 设置。
    """
    out: dict[str, Any] = {
        "ok": False,
        "reason": "",
        "rea_bin": None,
        "cdp": None,
        "target_id": "",
    }
    try:
        cfg = load_rea_local() or {}
        rea_bin = resolve_rea_bin(cfg if isinstance(cfg, dict) else None)
        out["rea_bin"] = rea_bin
        if not rea_bin:
            out["reason"] = "rea_cli_absent"
            return out
        # 禁止把 cfg dict 误传给 resolve_cdp_endpoint_hint(project_id)
        cdp = (
            str(os.environ.get("ARW_WEB_REA_CDP") or "").strip()
            or str((cfg if isinstance(cfg, dict) else {}).get("cdp_endpoint") or "").strip()
            or resolve_cdp_endpoint_hint(str(project_id or ""))
            or ""
        )
        out["cdp"] = cdp
        if not cdp or not cdp_reachable(cdp):
            out["reason"] = "web_rea_unavailable:no_cdp"
            return out
        list_res = _run_rea(
            rea_bin,
            ["list-browser-targets", cdp, "--format", "json"],
            timeout=30,
        )
        if not list_res.get("ok"):
            out["reason"] = "web_rea_unavailable:list_targets_failed"
            return out
        parsed = list_res.get("parsed")
        candidates: list[Any] = []
        if isinstance(parsed, list):
            candidates = parsed
        elif isinstance(parsed, dict):
            # REA 6.x：normalized_result.targets；兼容扁平 targets/pages
            norm = parsed.get("normalized_result")
            if isinstance(norm, dict) and isinstance(norm.get("targets"), list):
                candidates = norm["targets"]
            if not candidates:
                for key in ("targets", "pages", "items", "data"):
                    if isinstance(parsed.get(key), list):
                        candidates = parsed[key]
                        break
            if not candidates and isinstance(parsed.get("result"), dict):
                inner = parsed["result"]
                for key in ("targets", "pages", "items"):
                    if isinstance(inner.get(key), list):
                        candidates = inner[key]
                        break
        target_id = ""
        base = str(base_url or "").rstrip("/")
        page_first: list[dict[str, Any]] = []
        for item in candidates:
            if not isinstance(item, dict):
                continue
            typ = str(item.get("type") or "").strip().lower()
            if typ and typ not in {"page", "tab", ""}:
                continue
            page_first.append(item)
        scan = page_first or [c for c in candidates if isinstance(c, dict)]
        for item in scan:
            tid = str(
                item.get("id")
                or item.get("targetId")
                or item.get("target_id")
                or ""
            ).strip()
            url = str(item.get("url") or item.get("origin") or "")
            if not tid:
                continue
            if base and base not in url and urlparse(base).netloc not in url:
                continue
            target_id = tid
            break
        if not target_id and scan:
            first = scan[0]
            target_id = str(
                first.get("id") or first.get("targetId") or first.get("target_id") or ""
            ).strip()
        out["target_id"] = target_id
        if not target_id:
            out["reason"] = "web_rea_unavailable:no_target"
            return out
        out["ok"] = True
        out["reason"] = ""
        return out
    except Exception as exc:  # noqa: BLE001
        out["reason"] = f"infra_exception:{type(exc).__name__}"
        return out


def capture_one_op(
    *,
    r1_dir: Path,
    project_id: str = "",
    base_url: str = "",
    form_id: str = "",
    verb: str = "",
    op: dict[str, Any] | None = None,
    capture_plan: dict[str, Any] | None = None,
    active_op_id: str | None = None,
    corroboration_pack: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    功能：CaptureAdapter 默认实现包装（CI-D.8）；单 op 调 run_web_rea_orchestrate。
    厂商命令只经 VendorPlugin，不进本函数分支。
    """
    oid = str(active_op_id or (op or {}).get("op_id") or "").strip()
    return run_web_rea_orchestrate(
        r1_dir=r1_dir,
        project_id=project_id,
        base_url=base_url,
        form_id=form_id,
        verb=verb,
        capture_plan=capture_plan,
        active_op_id=oid or None,
        corroboration_pack=corroboration_pack,
        force_enabled=True,
    )


__all__ = [
    "LOCKED_WEB_CLI",
    "OUTPUT_SCHEMA",
    "REPORT_SCHEMA",
    "VendorPlugin",
    "capture_one_op",
    "check_capture_infra",
    "run_web_rea_orchestrate",
]
