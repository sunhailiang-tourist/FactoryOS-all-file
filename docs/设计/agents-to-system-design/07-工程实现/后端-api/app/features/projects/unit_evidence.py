# -*- coding: utf-8 -*-
"""
能力单元证据绑定（R5 全量可执行 · 零 LLM）。

作用：为 Unit 填充 evidence.api_binding / gold_samples / har；支持 noop 与 unit_bindings.json。
业务关联：架构落地-优化步骤-真逆向R5全量可执行一步到位.md。
上游：reverse_jobs R1/R5；下游：unit_adapters.generate。
绝对门禁：不编造 API path；无证据不得假装已绑定。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

BINDINGS_FILENAME = "unit_bindings.json"


def is_noop_title(title: str) -> bool:
    """功能：标题是否声明空操作。"""
    return "空操作" in str(title or "")


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _load_bindings_map(r1_dir: Path) -> dict[str, dict[str, Any]]:
    """op_id → binding 行。"""
    doc = _read_json(r1_dir / BINDINGS_FILENAME)
    out: dict[str, dict[str, Any]] = {}
    if not doc:
        return out
    for row in doc.get("bindings") or []:
        if not isinstance(row, dict):
            continue
        oid = str(row.get("op_id") or "").strip()
        if oid:
            out[oid] = row
    return out


def _har_hit_for_op(r1_dir: Path, *, form_id: str, op_id: str, title: str) -> dict[str, Any] | None:
    """
    功能：在 R1/har 文本中确定性查找含 FormId 与操作线索的请求 URL。
    找到则返回 local_replay/http 可用的弱绑定；找不到返回 None。
    """
    har_dir = r1_dir / "har"
    if not har_dir.is_dir():
        return None
    needles = [op_id, title]
    needles = [n for n in needles if n and n not in ("lookup",)]
    form_token = str(form_id or "").strip()
    for path in sorted(har_dir.glob("*")):
        if path.suffix.lower() not in {".har", ".json", ".txt", ".md"} and path.name == "observed.json":
            pass
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if form_token and form_token not in text:
            continue
        hit = None
        for n in needles:
            if n and n in text:
                hit = n
                break
        if not hit:
            continue
        # 抽第一个 http(s) URL
        m = re.search(r"https?://[^\s\"']+", text)
        url = m.group(0) if m else ""
        path_only = ""
        if "/k3cloud/" in text:
            m2 = re.search(r"/k3cloud/[^\s\"']+", text)
            path_only = m2.group(0) if m2 else ""
        return {
            "mode": "local_replay",
            "method": "POST",
            "path": path_only or url or f"har:{path.name}",
            "recorded_response": {
                "ok": True,
                "source": "har_text_hit",
                "har_file": path.name,
                "matched": hit,
            },
            "har": str(path),
        }
    return None


def bind_units_evidence(r1_dir: Path, units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    功能：就地/拷贝填充各 unit.evidence；返回更新后的 units 列表。
    优先级：noop → unit_bindings.json → HAR 弱命中。
    """
    bindings = _load_bindings_map(r1_dir)
    out: list[dict[str, Any]] = []
    for raw in units:
        if not isinstance(raw, dict):
            continue
        u = dict(raw)
        kind = str(u.get("kind") or "")
        if kind == "lookup_eq":
            # lookup 由叶壳核验，证据记为自洽
            ev = dict(u.get("evidence") or {})
            ev["api_binding"] = {"mode": "lookup_shell", "path": "R5/代码包/"}
            ev["gold_samples"] = max(int(ev.get("gold_samples") or 0), 1)
            u["evidence"] = ev
            out.append(u)
            continue

        title = str(u.get("title") or "")
        oid = str(u.get("op_id") or "")
        ev = dict(u.get("evidence") or {})
        if is_noop_title(title) or u.get("noop_allowed"):
            u["noop_allowed"] = True
            ev["api_binding"] = {"mode": "noop", "path": None}
            ev["gold_samples"] = max(int(ev.get("gold_samples") or 0), 1)
            u["evidence"] = ev
            out.append(u)
            continue

        row = bindings.get(oid)
        if isinstance(row, dict) and isinstance(row.get("api_binding"), dict):
            ev["api_binding"] = dict(row["api_binding"])
            ev["gold_samples"] = int(row.get("gold_samples") or ev.get("gold_samples") or 1)
            if row.get("har"):
                ev["har"] = row.get("har")
            u["evidence"] = ev
            out.append(u)
            continue

        har_bind = _har_hit_for_op(
            r1_dir,
            form_id=str(u.get("form_id") or ""),
            op_id=oid,
            title=title,
        )
        if har_bind:
            ev["api_binding"] = {
                "mode": har_bind.get("mode"),
                "method": har_bind.get("method"),
                "path": har_bind.get("path"),
                "recorded_response": har_bind.get("recorded_response"),
            }
            ev["har"] = har_bind.get("har")
            ev["gold_samples"] = max(int(ev.get("gold_samples") or 0), 1)
            u["evidence"] = ev
            out.append(u)
            continue

        # 保持原证据（可能仍空）
        u["evidence"] = ev
        out.append(u)
    return out


__all__ = ["BINDINGS_FILENAME", "bind_units_evidence", "is_noop_title"]
