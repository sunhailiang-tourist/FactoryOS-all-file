# -*- coding: utf-8 -*-
"""
resource_map · Gap Ledger（缺口账本）。

作用：聚合叶级 op 缺口（hint/可点/HAR/binding/金样/单元态）→ next_action。
业务关联：FD-v1.2.2 §2；计划 A1/A3/A7；资料只指引、活证定案。
上游：reverse_jobs（checked 之后）；ensure 产物 pack。
下游：capture_plan；artifacts 摘要；R5 closure_suggested（只读）。
关联文档：REA-资料切片与活证印证闭环-功能开发技术文档-FD-CORR；平台 FD-v1.0。
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.features.resource_map.pack import atomic_write_json, out_dir_for_leaf

SCHEMA = "arw.resource_map.gap_ledger.v1"
NEXT_ACTIONS = frozenset(
    {
        "none",
        "observe",
        "doc_fetch",
        "p1b_retry",
        "capture_scenario",
        "manual_har",
        "recapture",
    }
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _gold_min() -> int:
    raw = str(os.environ.get("ARW_GOLD_SAMPLES_MIN", "") or "").strip()
    if raw.isdigit():
        return max(1, int(raw))
    try:
        from app.features.projects.reverse_jobs import GOLD_SAMPLES_MIN

        return int(GOLD_SAMPLES_MIN)
    except Exception:
        return 2


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def ledger_path_for_leaf(leaf_dir: Path) -> Path:
    """功能：缺口台账.json 路径。"""
    from app.platform.workspace import LEAF_GAP_LEDGER_FILENAME

    return out_dir_for_leaf(leaf_dir) / LEAF_GAP_LEDGER_FILENAME


def _catalog_miss(coverage: dict[str, Any] | None, object_keys: dict[str, str]) -> bool:
    cov = coverage if isinstance(coverage, dict) else {}
    miss = cov.get("miss") or cov.get("misses") or cov.get("channels_miss") or []
    if isinstance(miss, str):
        miss = [miss]
    miss_l = {str(x).lower() for x in miss}
    if "openapi" in miss_l or "open_api" in miss_l or "sql_schema" in miss_l:
        return True
    state = str(cov.get("state") or "").upper()
    if state == "S0" and object_keys:
        return True
    return False


def _canonical_op_id(raw: str) -> str:
    """
    功能：队内 op 键归一（禁 u.Save / u.FORM.Save 与 Save 双 pending）。
    业务含义：优先短业务 op_id；unit_id 末段可回落为短键。
    """
    s = str(raw or "").strip()
    if not s:
        return s
    if s.startswith("u.") and "." in s[2:]:
        # u.Save → Save；u.FORM.Save → Save（末段非 UUID）
        tail = s.rsplit(".", 1)[-1].strip()
        if tail and not re.fullmatch(r"[0-9a-fA-F-]{8,}", tail):
            return tail
    elif s.startswith("u.") and s.count(".") == 1:
        # 仅一段：u.Save
        tail = s[2:].strip()
        if tail and not re.fullmatch(r"[0-9a-fA-F-]{8,}", tail):
            return tail
    return s


def _ensure_clickable_from_title(op: dict[str, Any]) -> dict[str, Any]:
    """功能：clickable 全空时用 title/name 填 text（WP-B3）。"""
    clickable = op.get("clickable") if isinstance(op.get("clickable"), dict) else {
        "text": None,
        "selector": None,
        "role": None,
    }
    if _has_clickable(clickable):
        return clickable
    title = str(op.get("title") or op.get("name") or "").strip()
    if title:
        return {"text": title, "selector": clickable.get("selector"), "role": clickable.get("role")}
    return clickable


def _merge_side_ops_from_flow(r1: Path, by_id: dict[str, dict[str, Any]]) -> None:
    """功能：并入 business_flow(_reference).side_ops（WP-B1）。"""
    for fname in ("business_flow_reference.json", "business_flow.json"):
        doc = _read_json(r1 / fname) or {}
        flow = doc.get("flow") if isinstance(doc.get("flow"), dict) else doc
        if not isinstance(flow, dict):
            continue
        for row in flow.get("side_ops") or []:
            if not isinstance(row, dict):
                continue
            raw_id = str(row.get("id") or row.get("op_id") or "").strip()
            title = str(row.get("name") or row.get("title") or raw_id).strip()
            if not raw_id and not title:
                continue
            oid = _canonical_op_id(raw_id or title)
            prev = by_id.get(oid) or {}
            aliases = list(prev.get("unit_ids") or [])
            if raw_id and raw_id not in aliases and raw_id != oid:
                aliases.append(raw_id)
            by_id[oid] = _merge_op(
                prev,
                {
                    "op_id": oid,
                    "title": title or oid,
                    "unit_ids": aliases,
                    "clickable": _clickable_from_row({**row, "text": row.get("text") or title}),
                    "has_har": False,
                    "has_binding": bool(prev.get("has_binding")),
                    "has_gold": bool(prev.get("has_gold")),
                    "unit_status": str(prev.get("unit_status") or "unknown"),
                    "block_reasons": [],
                    "reasons": [],
                },
            )


def _merge_op(dst: dict[str, Any], src: dict[str, Any]) -> dict[str, Any]:
    out = dict(dst)
    for k, v in src.items():
        if k == "clickable" and isinstance(v, dict):
            base = dict(out.get("clickable") or {})
            for ck, cv in v.items():
                if cv is not None and str(cv).strip() != "":
                    base[ck] = cv
            out["clickable"] = base
        elif k in ("block_reasons", "reasons") and isinstance(v, list):
            cur = list(out.get(k) or [])
            for item in v:
                s = str(item)
                if s and s not in cur:
                    cur.append(s)
            out[k] = cur
        elif v is not None and v != "" and v != []:
            if out.get(k) in (None, "", [], False) or k in (
                "has_op_hint",
                "has_har",
                "has_binding",
                "has_gold",
                "unit_status",
                "title",
            ):
                out[k] = v
    return out


def _clickable_from_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "text": (str(row.get("text") or "").strip() or None),
        "selector": (str(row.get("selector") or "").strip() or None),
        "role": (str(row.get("role") or "").strip() or None),
    }


def _has_text_only(clickable: dict[str, Any] | None) -> bool:
    """功能：仅有展示文案、无合格 locator。"""
    c = clickable if isinstance(clickable, dict) else {}
    has_real = bool(
        c.get("selector")
        or c.get("test_id")
        or c.get("adapter_handle")
        or (c.get("role") and (c.get("name") or c.get("text") or c.get("title")))
    )
    return bool(c.get("text") or c.get("title")) and not has_real


def _has_clickable(clickable: dict[str, Any] | None) -> bool:
    """
    功能：是否具备 scenario 可执行 locator（与 scenario_contract 对齐）。
    业务含义：纯 text 不算 constructible（CI-D.1）。
    """
    c = clickable if isinstance(clickable, dict) else {}
    if c.get("selector") or c.get("test_id") or c.get("adapter_handle"):
        return True
    if c.get("role") and (c.get("name") or c.get("text") or c.get("title")):
        return True
    return False


def _can_capture(clickable: dict[str, Any] | None) -> bool:
    """合格 locator 才可直接 capture_scenario。"""
    return _has_clickable(clickable)


def _next_action_for_op(
    *,
    catalog_miss: bool,
    clickable: dict[str, Any],
    has_har: bool,
    has_binding: bool,
    has_gold: bool,
    unit_status: str,
) -> str:
    if _has_text_only(clickable) and not _can_capture(clickable):
        return "observe"
    if not _can_capture(clickable):
        return "observe"
    if not has_har or not has_binding:
        return "capture_scenario"
    if has_binding and not has_gold:
        return "recapture"
    if unit_status == "unit_verified" and has_gold:
        return "none"
    if has_binding and has_gold:
        return "none"
    return "capture_scenario"


def _is_noop_op(op: dict[str, Any]) -> bool:
    oid = str(op.get("op_id") or "").lower()
    title = str(op.get("title") or "").lower()
    mode = ""
    binding = op.get("api_binding") if isinstance(op.get("api_binding"), dict) else {}
    mode = str(binding.get("mode") or "").lower()
    return oid == "noop" or title == "noop" or mode == "noop" or bool(op.get("noop"))


def build_gap_ledger(
    *,
    leaf_dir: Path,
    r1_dir: Path | None,
    pack: dict | None,
    object_keys: dict[str, str] | None,
    coverage: dict | None = None,
) -> dict[str, Any]:
    """
    功能：聚合 op 缺口；原子写叶 先验/资源图/v1/缺口台账.json；永不 raise。
    业务含义：下一刀取证真源；禁止为 catalog_miss 虚构 op。
    """
    try:
        leaf = Path(leaf_dir)
        keys = dict(object_keys or {})
        pack_obj = pack if isinstance(pack, dict) else {}
        cov = coverage if isinstance(coverage, dict) else (
            pack_obj.get("coverage") if isinstance(pack_obj.get("coverage"), dict) else {}
        )
        catalog_miss = _catalog_miss(cov, keys)
        gold_min = _gold_min()
        by_id: dict[str, dict[str, Any]] = {}

        # 1) pack.op_hints
        for h in pack_obj.get("op_hints") or []:
            if not isinstance(h, dict):
                continue
            oid = str(h.get("op_id") or h.get("title") or "").strip()
            title = str(h.get("title") or oid).strip()
            if not oid:
                continue
            clickable = _clickable_from_row(h)
            by_id[oid] = _merge_op(
                by_id.get(oid) or {},
                {
                    "op_id": oid,
                    "title": title,
                    "has_op_hint": True,
                    "clickable": clickable,
                    "has_har": False,
                    "has_binding": False,
                    "has_gold": False,
                    "unit_status": "unknown",
                    "block_reasons": [],
                    "reasons": [],
                    "noop": False,
                },
            )

        r1 = Path(r1_dir) if r1_dir else None

        # 2) checked_actions.parallel_actions
        if r1 is not None:
            checked = _read_json(r1 / "checked_actions.json") or {}
            for row in checked.get("parallel_actions") or []:
                if not isinstance(row, dict):
                    continue
                oid = str(row.get("id") or row.get("op_id") or "").strip()
                title = str(row.get("title") or row.get("name") or oid).strip()
                if not oid and not title:
                    continue
                oid = oid or title
                by_id[oid] = _merge_op(
                    by_id.get(oid) or {},
                    {
                        "op_id": oid,
                        "title": title or oid,
                        "has_op_hint": bool((by_id.get(oid) or {}).get("has_op_hint")),
                        "clickable": _clickable_from_row(row),
                        "has_har": False,
                        "has_binding": False,
                        "has_gold": False,
                        "unit_status": "unknown",
                        "block_reasons": [],
                        "reasons": [],
                    },
                )

        # 3) capability_units（op 键归一）
        if r1 is not None:
            units_doc = _read_json(r1 / "capability_units.json") or {}
            units = units_doc.get("units") if isinstance(units_doc.get("units"), list) else []
            if not units and isinstance(units_doc.get("items"), list):
                units = units_doc["items"]
            for u in units:
                if not isinstance(u, dict):
                    continue
                raw_oid = str(u.get("op_id") or u.get("id") or u.get("unit_id") or "").strip()
                if not raw_oid:
                    continue
                oid = _canonical_op_id(raw_oid)
                status = str(u.get("status") or u.get("unit_status") or "unknown").strip() or "unknown"
                evidence = u.get("evidence") if isinstance(u.get("evidence"), dict) else {}
                binding = evidence.get("api_binding") if isinstance(evidence.get("api_binding"), dict) else {}
                gold = evidence.get("gold_samples")
                gold_n = len(gold) if isinstance(gold, list) else int(gold or 0) if str(gold).isdigit() else 0
                prev = by_id.get(oid) or {}
                aliases = list(prev.get("unit_ids") or [])
                for a in (raw_oid, str(u.get("unit_id") or "").strip()):
                    if a and a not in aliases and a != oid:
                        aliases.append(a)
                by_id[oid] = _merge_op(
                    prev,
                    {
                        "op_id": oid,
                        "title": str(u.get("title") or oid),
                        "unit_ids": aliases,
                        "unit_status": status,
                        "has_binding": bool(binding.get("path") or binding.get("mode")),
                        "has_gold": gold_n >= gold_min,
                        "noop": str(binding.get("mode") or "").lower() == "noop" or oid.lower() == "noop",
                        "api_binding": binding,
                        "block_reasons": list(u.get("blockers") or u.get("block_reasons") or []),
                    },
                )

        # 3b) business_flow(_reference).side_ops
        if r1 is not None:
            _merge_side_ops_from_flow(r1, by_id)

        # 4) unit_bindings.json
        if r1 is not None:
            bindings_doc = _read_json(r1 / "unit_bindings.json") or {}
            for row in bindings_doc.get("bindings") or []:
                if not isinstance(row, dict):
                    continue
                raw_oid = str(row.get("op_id") or "").strip()
                if not raw_oid:
                    continue
                oid = _canonical_op_id(raw_oid)
                gold = row.get("gold_samples")
                if isinstance(gold, list):
                    gold_n = len(gold)
                else:
                    try:
                        gold_n = int(gold or 0)
                    except (TypeError, ValueError):
                        gold_n = 0
                binding = row.get("api_binding") if isinstance(row.get("api_binding"), dict) else {}
                by_id[oid] = _merge_op(
                    by_id.get(oid) or {},
                    {
                        "op_id": oid,
                        "title": str(row.get("title") or oid),
                        "has_binding": bool(binding.get("path") or binding.get("mode") or row.get("har")),
                        "has_har": bool(row.get("har")),
                        "has_gold": gold_n >= gold_min,
                        "api_binding": binding,
                        "noop": str(binding.get("mode") or "").lower() == "noop",
                    },
                )

        # 5) disk scenarios / har
        if r1 is not None:
            scen_root = r1 / "web_rea" / "v1" / "scenarios"
            if scen_root.is_dir():
                for child in scen_root.iterdir():
                    if not child.is_dir():
                        continue
                    oid = child.name
                    has_any = any(child.iterdir()) if child.is_dir() else False
                    if oid in by_id and has_any:
                        by_id[oid] = _merge_op(by_id[oid], {"has_har": True})
            har_dir = r1 / "har"
            if har_dir.is_dir() and any(har_dir.glob("*")):
                for oid, op in list(by_id.items()):
                    # 有 bindings 或场景时已标；否则仅标记「盘上有 HAR 库存」不自动绑到每个 op
                    _ = oid
                    _ = op

            # observe_candidates → 只补 clickable
            obs = _read_json(r1 / "web_rea" / "v1" / "observe_candidates.json") or {}
            for cand in obs.get("items") or obs.get("candidates") or []:
                if not isinstance(cand, dict) or not cand.get("source_ref"):
                    continue
                oid = str(cand.get("op_id") or "").strip()
                if not oid or oid not in by_id:
                    continue
                by_id[oid] = _merge_op(
                    by_id[oid],
                    {"clickable": _clickable_from_row(cand)},
                )

        ops: list[dict[str, Any]] = []
        # catalog_miss 且无任何 hint → 禁止虚构
        if catalog_miss and not by_id:
            ops = []
        else:
            from app.features.resource_map.checklist import lane_for_op, required_op_ids

            form_id_key = ""
            if isinstance(keys, dict):
                form_id_key = str(keys.get("form_id") or keys.get("FormId") or "").strip()
            required_ids = required_op_ids(r1, form_id=form_id_key) if r1 is not None else set()
            for oid, raw in sorted(by_id.items(), key=lambda x: x[0]):
                clickable = _ensure_clickable_from_title(raw)
                has_har = bool(raw.get("has_har"))
                has_binding = bool(raw.get("has_binding"))
                has_gold = bool(raw.get("has_gold"))
                unit_status = str(raw.get("unit_status") or "unknown")
                reasons = list(raw.get("reasons") or [])
                if catalog_miss and not raw.get("has_op_hint"):
                    if "catalog_miss" not in reasons:
                        reasons.append("catalog_miss")
                next_action = _next_action_for_op(
                    catalog_miss=catalog_miss,
                    clickable=clickable,
                    has_har=has_har,
                    has_binding=has_binding,
                    has_gold=has_gold,
                    unit_status=unit_status,
                )
                if next_action not in NEXT_ACTIONS:
                    next_action = "observe"
                lane = lane_for_op(oid, required_ids)
                ops.append(
                    {
                        "op_id": oid,
                        "title": str(raw.get("title") or oid),
                        "unit_ids": list(raw.get("unit_ids") or []),
                        "has_op_hint": bool(raw.get("has_op_hint")),
                        "clickable": clickable,
                        "has_har": has_har,
                        "has_binding": has_binding,
                        "has_gold": has_gold,
                        "unit_status": unit_status,
                        "block_reasons": list(raw.get("block_reasons") or []),
                        "next_action": next_action,
                        "reasons": reasons,
                        "noop": _is_noop_op(raw),
                        "lane": lane,
                        "required": lane == "required",
                        "text_only": _has_text_only(clickable),
                    }
                )

        ready = 0
        blocked = 0
        ready_non_noop = 0
        blocked_non_noop = 0
        for op in ops:
            st = str(op.get("unit_status") or "")
            is_noop = bool(op.get("noop"))
            if st == "unit_verified" and op.get("has_gold"):
                ready += 1
                if not is_noop:
                    ready_non_noop += 1
            elif st == "unit_blocked" or op.get("next_action") not in ("none",):
                if st == "unit_blocked" or (
                    op.get("next_action") in ("capture_scenario", "recapture", "observe", "manual_har")
                    and not op.get("has_binding")
                ):
                    blocked += 1
                    if not is_noop and st == "unit_blocked":
                        blocked_non_noop += 1
            if st == "unit_blocked" and not is_noop:
                blocked_non_noop += 1

        # suggested_closure：只统计非 noop 的 verified/blocked
        ready_nn = sum(
            1
            for op in ops
            if op.get("unit_status") == "unit_verified" and op.get("has_gold") and not op.get("noop")
        )
        blocked_nn = sum(
            1 for op in ops if op.get("unit_status") == "unit_blocked" and not op.get("noop")
        )
        if blocked_nn == 0 and ready_nn > 0:
            suggested = "full"
        elif ready_nn > 0:
            suggested = "slice"
        else:
            suggested = "unknown"

        leaf_hints: list[str] = []
        if catalog_miss and not ops:
            leaf_hints.extend(["observe", "doc_fetch", "p1b_retry"])

        constructible = sum(
            1
            for op in ops
            if _has_clickable(op.get("clickable") if isinstance(op.get("clickable"), dict) else {})
        )
        text_only_count = sum(1 for op in ops if op.get("text_only"))
        required_total = sum(1 for op in ops if op.get("lane") == "required")
        optional_total = sum(1 for op in ops if op.get("lane") == "optional")
        ratio = float(constructible) / float(len(ops)) if ops else 0.0

        ledger = {
            "schema": SCHEMA,
            "updated_at": _utc_now(),
            "object_keys": keys,
            "coverage_state": str(cov.get("state") or "") or None,
            "ops": ops,
            "summary": {
                "total": len(ops),
                "ready": ready_nn,
                "blocked": blocked_nn,
                "catalog_miss": bool(catalog_miss),
                "suggested_closure": suggested,
                "leaf_next_hints": leaf_hints,
                "gold_samples_min": gold_min,
                "clickable_constructible_ratio": round(ratio, 4),
                "text_only_count": text_only_count,
                "required_total": required_total,
                "optional_total": optional_total,
            },
        }
        out_path = ledger_path_for_leaf(leaf)
        atomic_write_json(out_path, ledger)
        ledger["path"] = str(out_path)
        return ledger
    except Exception as exc:  # noqa: BLE001 — 永不打穿主链
        return {
            "schema": SCHEMA,
            "updated_at": _utc_now(),
            "object_keys": dict(object_keys or {}),
            "ops": [],
            "summary": {
                "total": 0,
                "ready": 0,
                "blocked": 0,
                "catalog_miss": True,
                "suggested_closure": "unknown",
                "error": type(exc).__name__,
            },
            "ok": False,
            "reason": f"gap_ledger_error:{type(exc).__name__}",
        }


def read_gap_ledger(leaf_dir: Path) -> dict[str, Any] | None:
    """功能：读已有 gap_ledger；坏文件 → None。"""
    return _read_json(ledger_path_for_leaf(leaf_dir))


__all__ = [
    "SCHEMA",
    "build_gap_ledger",
    "ledger_path_for_leaf",
    "read_gap_ledger",
]
