# -*- coding: utf-8 -*-
"""
resource_map · 从活证抽取金样（禁止编造）。

作用：HAR / scenario result 响应正文 → gold_samples 列表。
业务关联：FD-v1.2.2 §4.5 A9；不足 min 返回已有（可空），不合成业务字段。
上游：web_orchestrate / reverse_jobs 捕获成功后。
下游：unit_bindings.gold_samples；ledger has_gold。
关联文档：REA-平台通用逆向闭环-功能开发技术文档-FD-v1.0。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _table_rows_from_json_value(payload: Any) -> list[dict[str, Any]]:
    """功能：从 JSON 值中抽出对象行（真实结构，不补字段）。"""
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if not isinstance(payload, dict):
        return []
    for key in ("Result", "result", "data", "Data", "Rows", "rows", "items", "list"):
        inner = payload.get(key)
        if isinstance(inner, list):
            return [x for x in inner if isinstance(x, dict)]
        if isinstance(inner, dict):
            for k2 in ("Result", "Rows", "rows", "data"):
                inner2 = inner.get(k2)
                if isinstance(inner2, list):
                    return [x for x in inner2 if isinstance(x, dict)]
    # 单对象也可作 1 行样例（仅当看起来像业务行）
    if any(isinstance(v, (str, int, float, bool)) for v in payload.values()):
        return [payload]
    return []


def _parse_response_text(text: str) -> Any | None:
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return None


def _rows_from_har(har_path: Path) -> list[dict[str, Any]]:
    try:
        doc = json.loads(har_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return []
    entries = []
    if isinstance(doc, dict):
        log = doc.get("log") if isinstance(doc.get("log"), dict) else {}
        entries = list(log.get("entries") or [])
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for ent in entries:
        if not isinstance(ent, dict):
            continue
        resp = ent.get("response") if isinstance(ent.get("response"), dict) else {}
        content = resp.get("content") if isinstance(resp.get("content"), dict) else {}
        text = str(content.get("text") or "")
        payload = _parse_response_text(text)
        if payload is None:
            continue
        for row in _table_rows_from_json_value(payload):
            stamp = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
            if stamp in seen:
                continue
            seen.add(stamp)
            out.append({"raw": row, "source": "har_response"})
            if len(out) >= 20:
                return out
    return out


def _rows_from_scenario_result(scenario_result: dict[str, Any]) -> list[dict[str, Any]]:
    """从 scenario CLI 解析结果尽力抽行；结构因 REA 版本而异，失败则空。"""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    def consider(payload: Any) -> None:
        nonlocal out
        for row in _table_rows_from_json_value(payload):
            stamp = json.dumps(row, ensure_ascii=False, sort_keys=True, default=str)
            if stamp in seen:
                continue
            seen.add(stamp)
            out.append({"raw": row, "source": "scenario_response"})

    # 常见嵌套：parsed / result / evidence / events
    stack: list[Any] = [scenario_result]
    while stack and len(out) < 20:
        cur = stack.pop()
        if isinstance(cur, dict):
            # 直接正文
            for key in ("text", "body", "response_body", "content"):
                val = cur.get(key)
                if isinstance(val, str):
                    parsed = _parse_response_text(val)
                    if parsed is not None:
                        consider(parsed)
                elif isinstance(val, (dict, list)):
                    consider(val)
            for v in cur.values():
                if isinstance(v, (dict, list)):
                    stack.append(v)
        elif isinstance(cur, list):
            for item in cur[:50]:
                if isinstance(item, (dict, list)):
                    stack.append(item)
    return out[:20]


def extract_gold_samples_from_capture(
    *,
    har_path: Path | None,
    scenario_result: dict | None,
    min_samples: int,
) -> list[dict]:
    """
    功能：从响应 JSON/表格行确定性抽取 samples；不足 min_samples 返回已有（可空）。
    业务含义：禁止合成假业务字段值；空体 → 空列表。
    """
    _ = min_samples  # 门槛由调用方判定 gold_ok；本函数只抽取
    samples: list[dict] = []
    if har_path is not None and Path(har_path).is_file():
        samples.extend(_rows_from_har(Path(har_path)))
    if isinstance(scenario_result, dict):
        samples.extend(_rows_from_scenario_result(scenario_result))
    # 去重
    uniq: list[dict] = []
    seen: set[str] = set()
    for s in samples:
        stamp = json.dumps(s, ensure_ascii=False, sort_keys=True, default=str)
        if stamp in seen:
            continue
        seen.add(stamp)
        uniq.append(s)
    return uniq


__all__ = ["extract_gold_samples_from_capture"]
