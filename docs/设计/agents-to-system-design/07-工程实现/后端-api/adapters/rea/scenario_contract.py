# -*- coding: utf-8 -*-
"""
Web-REA · 强 scenario 合同（§13.E1）。

作用：构造/校验含 connect·network·response_body·limits 的 scenario JSON。
业务关联：FD-v1.2.2 §13.1；REA-场景合同闸与主动捕获可靠化-FD。
上游：web_orchestrate L0 主动档。
下游：scenario_cli_wire 消毒 → capture-browser-scenario CLI。
关联文档：REA-平台通用逆向闭环-功能开发技术文档-FD-v1.0 §13。
绝对门禁：禁止出站 kind=text；禁止把比对提示写入 scenario 本体。
"""
from __future__ import annotations

import os
from typing import Any

from adapters.rea.scenario_cli_wire import LOCATOR_KINDS_OK


def _truthy(name: str, default: str = "1") -> bool:
    raw = str(os.environ.get(name, default) or default).strip().lower()
    return raw not in {"0", "false", "no", "off"}


def body_limits() -> dict[str, int]:
    """
    功能：平台默认 capture.limits（不低于 FD 表）。
    BODY_LIMITS=legacy 时贴近官方偏小默认并仍写出字段。
    """
    mode = str(os.environ.get("ARW_WEB_REA_BODY_LIMITS", "strong") or "strong").strip().lower()
    if mode == "legacy":
        return {
            "max_network_body_bytes": 65536,
            "max_network_body_allocation_bytes": 1048576,
            "max_event_allocation_bytes": 4194304,
            "max_total_event_allocation_bytes": 16777216,
        }
    max_body = 262144
    env_body = str(os.environ.get("ARW_WEB_REA_MAX_NETWORK_BODY_BYTES", "") or "").strip()
    if env_body.isdigit():
        max_body = max(262144, int(env_body))
    return {
        "max_network_body_bytes": max_body,
        "max_network_body_allocation_bytes": 12582912,
        "max_event_allocation_bytes": 12582912,
        "max_total_event_allocation_bytes": 67108864,
    }


def _clickable_from_op(op: dict[str, Any]) -> dict[str, Any]:
    """功能：从 op / clickable 子对象提取定位字段（平台通用）。"""
    raw = op.get("clickable") if isinstance(op.get("clickable"), dict) else {}
    merged = {**raw, **{k: op.get(k) for k in ("selector", "role", "name", "text", "title", "test_id") if op.get(k)}}
    return merged if isinstance(merged, dict) else {}


def _clickable_steps(op: dict[str, Any], base_url: str) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """
    功能：由 op 生成内部 steps；无合法官方 locator 时返回 (None, reasons)。
    禁止：仅凭展示文案生成 kind=text。
    """
    reasons: list[str] = []
    steps_in = op.get("steps")
    steps: list[dict[str, Any]] = []
    if isinstance(steps_in, list) and steps_in:
        for s in steps_in:
            if isinstance(s, dict):
                steps.append(dict(s))
        return (steps or None), reasons

    c = _clickable_from_op(op)
    selector = str(c.get("selector") or "").strip()
    role = str(c.get("role") or "").strip()
    name = str(c.get("name") or c.get("text") or c.get("title") or "").strip()
    test_id = str(c.get("test_id") or c.get("value") or "").strip()
    text_only = str(c.get("text") or c.get("title") or "").strip()

    if base_url:
        steps.append({"action": "navigate", "url": base_url})
    if selector:
        steps.append({"action": "click", "selector": selector})
    elif role and name:
        steps.append({"action": "click", "role": role, "name": name})
    elif test_id:
        steps.append({"action": "click", "test_id": test_id})
    elif text_only:
        reasons.append("locator_kind_unsupported")
        return None, reasons
    else:
        reasons.append("no_selector")
        return None, reasons
    return steps, reasons


def _normalize_actions(steps: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """兼容 steps → 官方 actions+locator；非法 kind 记 reason，不产出 text locator。"""
    actions: list[dict[str, Any]] = []
    reasons: list[str] = []
    for i, s in enumerate(steps):
        if not isinstance(s, dict):
            continue
        action = str(s.get("action") or "").strip()
        step_id = str(s.get("step_id") or f"step_{i+1}")
        if action in {"navigate", "goto"}:
            url = str(s.get("url") or s.get("destination") or "")
            if isinstance(s.get("destination"), dict):
                url = str(s["destination"].get("url") or url)
            actions.append(
                {
                    "step_id": step_id,
                    "action": "goto",
                    "destination": {"url": url, "query": []},
                    "wait_until": "load",
                }
            )
            continue
        if action == "click":
            locator: dict[str, Any] | None = None
            if s.get("selector"):
                locator = {"kind": "css", "selector": str(s["selector"])}
            elif s.get("role") and (s.get("name") or s.get("text")):
                locator = {
                    "kind": "role",
                    "role": str(s.get("role")),
                    "name": str(s.get("name") or s.get("text") or ""),
                }
            elif s.get("test_id") or s.get("value"):
                locator = {"kind": "test_id", "value": str(s.get("test_id") or s.get("value") or "")}
            elif isinstance(s.get("locator"), dict):
                loc = s["locator"]
                kind = str(loc.get("kind") or "").strip()
                if kind in LOCATOR_KINDS_OK:
                    locator = dict(loc)
                    locator["kind"] = kind
                else:
                    reasons.append("locator_kind_unsupported")
                    return [], reasons
            elif s.get("text"):
                reasons.append("locator_kind_unsupported")
                return [], reasons
            if locator:
                actions.append(
                    {
                        "step_id": step_id,
                        "action": "click",
                        "locator": locator,
                        "timeout_ms": int(s.get("timeout_ms") or 10000),
                    }
                )
            else:
                reasons.append("no_selector")
                return [], reasons
            continue
        if action == "wait_for_timeout":
            actions.append(
                {
                    "step_id": step_id,
                    "action": "wait_for_timeout",
                    "duration_ms": int(s.get("duration_ms") or s.get("timeout_ms") or 0),
                }
            )
            continue
        actions.append({"step_id": step_id, **s})
    return actions, reasons


def build_strong_web_scenario(
    *,
    base_url: str,
    op: dict,
    cdp_endpoint: str,
    cdp_reachable: bool,
    target_id: str | None = None,
    executable_path: str | None = None,
    secret_user_env: str = "ARW_WEB_USER",
    secret_password_env: str = "ARW_WEB_PASSWORD",
    prefer_connect: bool | None = None,
) -> tuple[dict | None, list[str]]:
    """
    功能：无 clickable → (None, reasons)；有则返回可过校验的 scenario dict + reasons（如 fallback）。
    """
    reasons: list[str] = []
    steps, step_reasons = _clickable_steps(op if isinstance(op, dict) else {}, base_url or "")
    reasons.extend(step_reasons)
    if not steps:
        return None, reasons or ["no_selector"]
    actions, act_reasons = _normalize_actions(steps)
    reasons.extend(act_reasons)
    if not actions:
        return None, reasons or ["scenario_schema_mismatch"]

    prefer = _truthy("ARW_WEB_REA_PREFER_CDP_CONNECT", "1") if prefer_connect is None else bool(prefer_connect)
    browser: dict[str, Any]
    if prefer and cdp_reachable and (target_id or "").strip():
        browser = {
            "mode": "connect",
            "cdp_endpoint": cdp_endpoint,
            "target_id": str(target_id).strip(),
        }
    elif prefer and cdp_reachable and not (target_id or "").strip():
        reasons.append("cdp_no_target_fallback_launch")
        browser = {"mode": "launch"}
        if executable_path:
            browser["executable_path"] = executable_path
    elif not cdp_reachable:
        reasons.append("cdp_unreachable_fallback_launch")
        browser = {"mode": "launch"}
        if executable_path:
            browser["executable_path"] = executable_path
    else:
        browser = {"mode": "launch"}
        if executable_path:
            browser["executable_path"] = executable_path

    if browser.get("mode") == "launch" and not str(browser.get("executable_path") or "").strip():
        reasons.append("missing_executable_path")
        return None, reasons

    start_url = (base_url or "").strip()
    if not start_url:
        reasons.append("scenario_schema_mismatch")
        return None, reasons
    limits = body_limits()
    if str(os.environ.get("ARW_WEB_REA_BODY_LIMITS", "") or "").strip().lower() == "legacy":
        reasons.append("body_limits_legacy")

    # 仅构造 CLI 白名单内字段；比对提示禁止写入本体
    scenario: dict[str, Any] = {
        "browser": browser,
        "start_url": {"url": start_url, "query": []},
        "actions": actions,
        "capture": {
            "events": ["network"],
            "network": {
                "request_body": True,
                "response_body": True,
                "header_values": False,
            },
            "limits": limits,
        },
        "secrets": [
            {"secret_id": "web_user", "environment_variable": secret_user_env},
            {"secret_id": "web_password", "environment_variable": secret_password_env},
        ],
    }
    return scenario, reasons


def validate_strong_web_scenario(scenario: dict) -> list[str]:
    """功能：返回缺失字段 reasons；空列表=通过。"""
    if not isinstance(scenario, dict):
        return ["scenario_schema_mismatch"]
    reasons: list[str] = []
    browser = scenario.get("browser") if isinstance(scenario.get("browser"), dict) else {}
    mode = str(browser.get("mode") or "").strip()
    if mode not in {"connect", "launch"}:
        reasons.append("scenario_schema_mismatch")
    if mode == "connect" and not str(browser.get("target_id") or "").strip():
        reasons.append("cdp_no_target_fallback_launch")
    start = scenario.get("start_url")
    if isinstance(start, dict):
        url = str(start.get("url") or "").strip()
    else:
        url = str(start or "").strip()
    if not url:
        reasons.append("scenario_schema_mismatch")
    actions = scenario.get("actions") or []
    if not isinstance(actions, list) or not actions:
        reasons.append("no_selector")
    else:
        for i, act in enumerate(actions):
            if not isinstance(act, dict):
                continue
            if str(act.get("action") or "") != "click":
                continue
            loc = act.get("locator") if isinstance(act.get("locator"), dict) else {}
            kind = str(loc.get("kind") or "").strip()
            if kind not in LOCATOR_KINDS_OK:
                reasons.append("locator_kind_unsupported")
                break
    capture = scenario.get("capture") if isinstance(scenario.get("capture"), dict) else {}
    events = capture.get("events") or []
    if "network" not in (events if isinstance(events, list) else []):
        # 允许仅声明 network 子树
        net = capture.get("network")
        if not isinstance(net, dict):
            reasons.append("missing_response_body")
    net = capture.get("network") if isinstance(capture.get("network"), dict) else {}
    if not bool(net.get("response_body")) and _truthy("ARW_WEB_REA_REQUIRE_RESPONSE_BODY", "1"):
        reasons.append("missing_response_body")
    limits = capture.get("limits") if isinstance(capture.get("limits"), dict) else {}
    if not limits:
        reasons.append("scenario_schema_mismatch")
    else:
        try:
            mb = int(limits.get("max_network_body_bytes") or 0)
        except (TypeError, ValueError):
            mb = 0
        legacy = str(os.environ.get("ARW_WEB_REA_BODY_LIMITS", "") or "").strip().lower() == "legacy"
        if not legacy and mb < 262144:
            reasons.append("body_over_limit")
    return reasons


def scenario_as_launch(scenario: dict, *, executable_path: str | None = None) -> dict:
    """功能：connect 失败后一次 launch 回退副本。"""
    out = dict(scenario)
    browser = {"mode": "launch"}
    if executable_path:
        browser["executable_path"] = executable_path
    out["browser"] = browser
    return out


__all__ = [
    "body_limits",
    "build_strong_web_scenario",
    "scenario_as_launch",
    "validate_strong_web_scenario",
]
