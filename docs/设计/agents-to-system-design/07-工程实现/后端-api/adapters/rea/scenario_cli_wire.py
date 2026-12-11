# -*- coding: utf-8 -*-
"""
Web-REA · capture-browser-scenario 出站线缆合同。

作用：把平台内部 scenario 消毒为当前 REA CLI 可接受的 JSON（白名单顶栏 + 合法 locator）。
业务关联：REA-场景合同闸与主动捕获可靠化-FD；与 Pack/印证旁路解耦。
上游：scenario_contract / web_orchestrate。
下游：rea-agents capture-browser-scenario 入参文件。
绝对门禁：禁止项目/厂商特判；禁止 kind=text 出站；禁止 prior_hints 进入线缆。
"""
from __future__ import annotations

from typing import Any

# 与本机 rea-agents 场景 zod 对齐的顶栏白名单（平台通用）
CLI_TOP_LEVEL_ALLOW: frozenset[str] = frozenset(
    {
        "browser",
        "start_url",
        "environment",
        "actions",
        "capture",
        "secrets",
    }
)

# 官方 locator.kind（rea-agents domain browserScenarioValues）
LOCATOR_KINDS_OK: frozenset[str] = frozenset({"test_id", "role", "css"})

# 捕获计划：合同类失败可重入队
CONTRACT_FAIL_REASON_MARKERS: tuple[str, ...] = (
    "invalid_request",
    "invalid_input",
    "unknown_argument",
    "missing_argument",
    "scenario_schema",
    "locator_kind_unsupported",
    "missing_executable_path",
    "scenario_schema_mismatch",
)


def is_contract_failure_reason(reason: str | None) -> bool:
    """
    功能：判断 plan/result reason 是否属场景合同/入参层失败。
    """
    blob = str(reason or "").strip().lower()
    if not blob:
        return False
    return any(m in blob for m in CONTRACT_FAIL_REASON_MARKERS)


def _validate_locator(locator: Any, *, path: str, issues: list[str]) -> dict[str, Any] | None:
    if not isinstance(locator, dict):
        issues.append(f"{path}:locator_not_object")
        return None
    kind = str(locator.get("kind") or "").strip()
    if kind not in LOCATOR_KINDS_OK:
        issues.append(f"{path}:locator_kind_unsupported:{kind or 'empty'}")
        return None
    out: dict[str, Any] = {"kind": kind}
    if kind == "css":
        sel = str(locator.get("selector") or "").strip()
        if not sel:
            issues.append(f"{path}:css_selector_empty")
            return None
        out["selector"] = sel
    elif kind == "role":
        role = str(locator.get("role") or "").strip()
        name = str(locator.get("name") or "").strip()
        if not role or not name:
            issues.append(f"{path}:role_incomplete")
            return None
        out["role"] = role
        out["name"] = name
    else:  # test_id
        value = str(locator.get("value") or locator.get("test_id") or "").strip()
        if not value:
            issues.append(f"{path}:test_id_empty")
            return None
        out["value"] = value
    return out


def _sanitize_action(action: Any, *, index: int, issues: list[str]) -> dict[str, Any] | None:
    if not isinstance(action, dict):
        issues.append(f"actions[{index}]:not_object")
        return None
    act = str(action.get("action") or "").strip()
    if not act:
        issues.append(f"actions[{index}]:missing_action")
        return None
    step_id = str(action.get("step_id") or f"step_{index + 1}")
    out: dict[str, Any] = {"step_id": step_id, "action": act}

    if act in {"goto", "navigate"}:
        dest = action.get("destination")
        url = ""
        if isinstance(dest, dict):
            url = str(dest.get("url") or "").strip()
            out["destination"] = {"url": url, "query": list(dest.get("query") or [])}
        else:
            url = str(action.get("url") or "").strip()
            out["destination"] = {"url": url, "query": []}
        if not url:
            issues.append(f"actions[{index}]:goto_url_empty")
            return None
        out["action"] = "goto"
        if action.get("wait_until"):
            out["wait_until"] = str(action.get("wait_until"))
        return out

    if act == "click":
        loc = _validate_locator(action.get("locator"), path=f"actions[{index}]", issues=issues)
        if loc is None:
            return None
        out["locator"] = loc
        try:
            out["timeout_ms"] = int(action.get("timeout_ms") or 10000)
        except (TypeError, ValueError):
            out["timeout_ms"] = 10000
        if action.get("button"):
            out["button"] = str(action.get("button"))
        if action.get("click_count") is not None:
            try:
                out["click_count"] = int(action.get("click_count"))
            except (TypeError, ValueError):
                pass
        return out

    if act in {"fill", "press", "select_option", "check", "uncheck"}:
        loc = _validate_locator(action.get("locator"), path=f"actions[{index}]", issues=issues)
        if loc is None:
            return None
        out["locator"] = loc
        for key in ("value", "key"):
            if key in action:
                out[key] = action[key]
        return out

    if act == "wait_for_timeout":
        try:
            out["duration_ms"] = int(action.get("duration_ms") or action.get("timeout_ms") or 0)
        except (TypeError, ValueError):
            out["duration_ms"] = 0
        if out["duration_ms"] <= 0:
            issues.append(f"actions[{index}]:wait_duration_invalid")
            return None
        return out

    # 其它动作：浅拷贝标量，仍禁止把 locator 以非法 kind 带出
    if "locator" in action:
        loc = _validate_locator(action.get("locator"), path=f"actions[{index}]", issues=issues)
        if loc is None:
            return None
        out["locator"] = loc
    for k, v in action.items():
        if k in {"step_id", "action", "locator"}:
            continue
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[k] = v
    return out


def sanitize_scenario_for_cli(scenario: dict[str, Any] | None) -> tuple[dict[str, Any] | None, list[str]]:
    """
    功能：生成可提交 REA CLI 的 scenario；失败返回 (None, issues)。
    业务含义：内部模型可更胖；线缆必须瘦且合法。
    """
    issues: list[str] = []
    if not isinstance(scenario, dict):
        return None, ["scenario_not_object"]

    wire: dict[str, Any] = {}
    for key in CLI_TOP_LEVEL_ALLOW:
        if key in scenario:
            wire[key] = scenario[key]

    browser = wire.get("browser")
    if not isinstance(browser, dict):
        issues.append("browser_missing")
        return None, issues
    mode = str(browser.get("mode") or "").strip()
    if mode not in {"connect", "launch"}:
        issues.append("browser_mode_invalid")
        return None, issues
    clean_browser: dict[str, Any] = {"mode": mode}
    if mode == "connect":
        ep = str(browser.get("cdp_endpoint") or "").strip()
        tid = str(browser.get("target_id") or "").strip()
        if not ep or not tid:
            issues.append("connect_incomplete")
            return None, issues
        clean_browser["cdp_endpoint"] = ep
        clean_browser["target_id"] = tid
    else:
        exe = str(browser.get("executable_path") or "").strip()
        if not exe:
            issues.append("missing_executable_path")
            return None, issues
        clean_browser["executable_path"] = exe
        if "headless" in browser:
            clean_browser["headless"] = bool(browser.get("headless"))
    wire["browser"] = clean_browser

    start = wire.get("start_url")
    if isinstance(start, dict):
        url = str(start.get("url") or "").strip()
        wire["start_url"] = {"url": url, "query": list(start.get("query") or [])}
    elif isinstance(start, str) and start.strip():
        wire["start_url"] = {"url": start.strip(), "query": []}
        url = start.strip()
    else:
        url = ""
    if not url:
        issues.append("start_url_missing")
        return None, issues

    actions_in = wire.get("actions")
    if not isinstance(actions_in, list) or not actions_in:
        issues.append("actions_empty")
        return None, issues
    actions_out: list[dict[str, Any]] = []
    for i, raw in enumerate(actions_in):
        one = _sanitize_action(raw, index=i, issues=issues)
        if one is None:
            return None, issues
        actions_out.append(one)
    wire["actions"] = actions_out

    capture = wire.get("capture")
    if not isinstance(capture, dict):
        issues.append("capture_missing")
        return None, issues
    wire["capture"] = capture

    if "secrets" in wire and not isinstance(wire.get("secrets"), list):
        wire.pop("secrets", None)
    if "environment" in wire and not isinstance(wire.get("environment"), dict):
        wire.pop("environment", None)

    return wire, issues


__all__ = [
    "CLI_TOP_LEVEL_ALLOW",
    "CONTRACT_FAIL_REASON_MARKERS",
    "LOCATOR_KINDS_OK",
    "is_contract_failure_reason",
    "sanitize_scenario_for_cli",
]
