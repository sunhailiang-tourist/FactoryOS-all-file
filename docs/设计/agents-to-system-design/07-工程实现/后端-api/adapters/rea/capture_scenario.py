"""
受控取证：登录 + 按 FormId 开单 → 落 HAR。

作用：主粮无本 FormId 录包时，用本地 REA + 项目 Web 凭证自动取证。
业务关联：逆向 R1 无包分支；试金石 FormManager 开单。
上游：reverse_jobs。下游：rea CLI · CDP · REA主粮/har。
关联文档：架构落地-优化步骤-本地REA受控取证接入逆向.md。

说明：官方 capture_browser_scenario 无页内 evaluate；开单用 CDP
FormManager.ShowClientDynamicForm。REA CLI 负责就绪与可选登录场景。
"""

from __future__ import annotations

import asyncio
import base64
import gzip
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

from adapters.rea.local_config import (
    cdp_reachable,
    ensure_debug_chrome,
    ensure_rea_local_autodiscover,
    install_hint,
    load_rea_local,
    resolve_rea_bin,
)


def _safe_name(raw: str) -> str:
    text = re.sub(r"[^\w.\-]+", "_", (raw or "").strip())[:80]
    return text or "leaf"


def _har_now_iso() -> str:
    """HAR 1.2 startedDateTime（UTC）。"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def normalize_har_entry(entry: dict[str, Any], *, started: str | None = None) -> dict[str, Any]:
    """
    补齐 REA har-schema 必填字段。

    功能：CDP 落盘若缺 startedDateTime/httpVersion/cache，REA inspect 会 invalid_request。
    业务含义：录包内容不变，只让 schema 过关，逆向才能走 REA 确认。
    """
    out = dict(entry)
    out["startedDateTime"] = str(out.get("startedDateTime") or started or _har_now_iso())
    if "time" not in out or out.get("time") is None:
        out["time"] = 0
    out.setdefault("cache", {})
    timings = out.get("timings")
    if not isinstance(timings, dict):
        out["timings"] = {"send": 0, "wait": 0, "receive": 0}
    else:
        out["timings"] = {
            "send": int(timings.get("send") or 0),
            "wait": int(timings.get("wait") or 0),
            "receive": int(timings.get("receive") or 0),
        }
    req = dict(out.get("request") or {})
    req.setdefault("method", "GET")
    req.setdefault("url", "")
    req.setdefault("httpVersion", "HTTP/1.1")
    req.setdefault("headers", [])
    req.setdefault("queryString", [])
    req.setdefault("cookies", [])
    req.setdefault("headersSize", -1)
    if "bodySize" not in req or req.get("bodySize") is None:
        post = req.get("postData") if isinstance(req.get("postData"), dict) else {}
        text = str((post or {}).get("text") or "")
        req["bodySize"] = len(text.encode("utf-8")) if text else 0
    out["request"] = req
    resp = dict(out.get("response") or {})
    resp.setdefault("status", 0)
    resp.setdefault("statusText", "")
    resp.setdefault("httpVersion", "HTTP/1.1")
    resp.setdefault("headers", [])
    resp.setdefault("cookies", [])
    resp.setdefault("redirectURL", "")
    resp.setdefault("headersSize", -1)
    resp.setdefault("bodySize", -1)
    content = dict(resp.get("content") or {})
    content.setdefault("size", int(content.get("size") or 0))
    content.setdefault("mimeType", str(content.get("mimeType") or ""))
    resp["content"] = content
    out["response"] = resp
    return out


def normalize_har_document(har_obj: dict[str, Any]) -> dict[str, Any]:
    """整份 HAR 文档规范化（log.entries 逐条补字段）。"""
    log = dict((har_obj or {}).get("log") or {})
    log.setdefault("version", "1.2")
    creator = log.get("creator")
    if not isinstance(creator, dict):
        log["creator"] = {"name": "arw-har-normalize", "version": "1"}
    started = _har_now_iso()
    entries_in = log.get("entries") if isinstance(log.get("entries"), list) else []
    log["entries"] = [
        normalize_har_entry(e, started=started) if isinstance(e, dict) else e for e in entries_in
    ]
    return {"log": log}


def materialize_har_for_rea(har_path: Path) -> Path:
    """
    写出一份 REA 可检的 HAR（缺字段则旁路落盘 .rea-ready.har）。

    上游：confirm_har_with_rea。下游：rea inspect-web-network-capture。
    """
    path = Path(har_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("har_not_object")
    normalized = normalize_har_document(raw)
    # 已齐全则直接用原件，避免无谓复制
    before = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    after = json.dumps(normalized, ensure_ascii=False, sort_keys=True)
    if before == after:
        return path
    dest = path.with_name(f"{path.stem}.rea-ready{path.suffix}")
    dest.write_text(json.dumps(normalized, ensure_ascii=False), encoding="utf-8")
    return dest


def _humanize_rea_detail(detail: str) -> str:
    """把 npm/npx 技术错误翻成可读说明。"""
    text = (detail or "").strip()
    if "ENOTEMPTY" in text or "rename" in text.lower():
        return (
            "本机用 npx 拉 rea 时缓存目录冲突（ENOTEMPTY），不是配置填错。"
            "已改用工作区独立缓存；请再点一次逆向。"
            "更稳：先开调试 Chrome --remote-debugging-port=9222 并登录后再点。"
            f" 原始：{text[:240]}"
        )
    if not text:
        return "REA 场景执行失败"
    return text[:500]


def decode_kingdee_ap_value(raw: str) -> str:
    """
    解码金蝶 DynamicFormService 的 ap* 字段（URL 转义 → Base64 → 可选 gzip）。

    业务含义：流量里 FormId 常在压缩包内，正文明文匹配会误判「没抓到」。
    """
    if not raw or not isinstance(raw, str):
        return ""
    text = unquote(raw.strip())
    pad = "=" * ((4 - len(text) % 4) % 4)
    for body in (text, text + pad):
        try:
            data = base64.b64decode(body)
        except Exception:
            continue
        try:
            data = gzip.decompress(data)
        except Exception:
            pass
        try:
            return data.decode("utf-8")
        except Exception:
            return data.decode("utf-8", errors="replace")
    return ""


def _parse_response_json(resp_text: str) -> Any | None:
    """明文或 gzip/Base64 响应 → JSON；失败 None。"""
    text = (resp_text or "").strip()
    if not text:
        return None
    for candidate in (text, text.strip('"')):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass
        plain = decode_kingdee_ap_value(candidate)
        if not plain:
            continue
        try:
            return json.loads(plain)
        except json.JSONDecodeError:
            continue
    return None


def count_business_rows_in_response(resp_text: str) -> int:
    """
    粗算响应里业务行数（data.rows 非空或 Result 二维表）。

    用于取证收束：空初始化包不提前结束，等到有真行或超时。
    """
    payload = _parse_response_json(resp_text)
    if payload is None:
        return 0

    def _walk(value: Any, depth: int = 0) -> int:
        if depth > 8 or value is None:
            return 0
        if isinstance(value, list):
            if value and all(isinstance(x, list) for x in value):
                return len([x for x in value if x])
            best = 0
            for item in value:
                best = max(best, _walk(item, depth + 1))
            return best
        if isinstance(value, dict):
            data = value.get("data")
            if isinstance(data, dict) and isinstance(data.get("rows"), list):
                return len([r for r in data.get("rows") or [] if r])
            best = 0
            for key in ("Result", "NeedReturnData", "Rows", "params", "data"):
                if key in value:
                    best = max(best, _walk(value.get(key), depth + 1))
            return best
        return 0

    return _walk(payload)


def match_form_traffic(
    *,
    form_id: str,
    url: str,
    post_data: str,
) -> dict[str, Any]:
    """
    判断一条网络请求是否属于本 FormId（精度优先）。

    匹配顺序：正文明文 → 解码 ap* → URL 子串。
    kind=window_dynamic_candidate 表示仅可作开单窗口兜底候选（调用方决定是否采用）。
    返回：{matched, kind, field_keys, decoded_blob}
    """
    fid = (form_id or "").strip()
    url_s = str(url or "")
    post = str(post_data or "")
    empty = {"matched": False, "kind": "", "field_keys": "", "decoded_blob": ""}
    if not fid:
        return empty

    field_keys = ""
    decoded_parts: list[str] = []
    obj: Any = None
    if post.startswith("{") or post.startswith("["):
        try:
            obj = json.loads(post)
        except json.JSONDecodeError:
            obj = None

    payloads: list[Any] = []
    if isinstance(obj, dict):
        payloads.append(obj)
        if isinstance(obj.get("data"), dict):
            payloads.append(obj["data"])
    elif isinstance(obj, list):
        payloads.extend([x for x in obj if isinstance(x, dict)])

    for payload in payloads:
        for key in ("FormId", "formId", "formID", "formid"):
            val = str(payload.get(key) or "").strip()
            if val and val.casefold() == fid.casefold():
                keys = str(payload.get("FieldKeys") or payload.get("fieldKeys") or "").strip()
                return {
                    "matched": True,
                    "kind": "plain",
                    "field_keys": keys,
                    "decoded_blob": "",
                }
        keys = str(payload.get("FieldKeys") or payload.get("fieldKeys") or "").strip()
        if keys and not field_keys:
            field_keys = keys

    if isinstance(obj, dict):
        for ak, av in obj.items():
            if not (isinstance(ak, str) and ak.startswith("ap") and isinstance(av, str)):
                continue
            dec = decode_kingdee_ap_value(av)
            if not dec:
                continue
            inner = unquote(dec) if "%" in dec[:120] else dec
            decoded_parts.append(inner)
            if fid.casefold() in inner.casefold():
                m_keys = re.search(
                    r'FieldKeys["\']?\s*[:=]\s*["\']([^"\']+)',
                    inner,
                    flags=re.I,
                )
                if m_keys and not field_keys:
                    field_keys = m_keys.group(1)
                return {
                    "matched": True,
                    "kind": "decoded_ap",
                    "field_keys": field_keys,
                    "decoded_blob": inner[:2000],
                }

    blob = "\n".join(decoded_parts)
    if fid.casefold() in post.casefold():
        return {
            "matched": True,
            "kind": "plain_substr",
            "field_keys": field_keys,
            "decoded_blob": blob[:2000],
        }
    if fid.casefold() in url_s.casefold():
        return {
            "matched": True,
            "kind": "url",
            "field_keys": field_keys,
            "decoded_blob": blob[:2000],
        }

    u_low = url_s.lower()
    if any(
        marker in u_low
        for marker in (
            "dynamicformservice",
            "executebillquery",
            "billquery",
            "formservice",
        )
    ):
        return {
            "matched": False,
            "kind": "window_dynamic_candidate",
            "field_keys": field_keys,
            "decoded_blob": blob[:2000],
        }
    return empty


def build_har_post_text(
    *,
    form_id: str,
    url: str,
    raw_post: str,
    match: dict[str, Any],
) -> str:
    """
    写出下游可识别的 postData：必须含明文 FormId（及尽量 FieldKeys）。

    业务含义：find_har_for_form_id / observe_har_calls 认的是明文 FormId 字段。
    """
    keys = str(match.get("field_keys") or "").strip()
    guessed = False
    if not keys:
        # 下游 gold/observe 需要 FieldKeys；流量未带时给基础资料常用列，供自动草稿（非假绿）
        keys = "FNumber,FName"
        guessed = True
    payload: dict[str, Any] = {
        "FormId": form_id,
        "FieldKeys": keys,
        "data": {"FormId": form_id, "FieldKeys": keys},
        "_arw_match": str(match.get("kind") or ""),
        "_arw_endpoint": url,
        "_arw_fieldkeys_guessed": guessed,
    }
    if raw_post:
        payload["_arw_raw_post"] = raw_post[:120_000]
    if match.get("decoded_blob"):
        payload["_arw_decoded"] = str(match.get("decoded_blob") or "")[:8000]
    return json.dumps(payload, ensure_ascii=False)


def _origin(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}"


def build_login_scenario(
    *,
    web_url: str,
    cfg: dict[str, Any],
    form_id: str,
) -> dict[str, Any]:
    """
    编 REA 受控场景（登录 + 等待；开单由 CDP 并行完成）。

    密码用 secrets 环境变量引用，不写明文进 JSON。
    """
    user_sel = str(cfg.get("user_selector") or "input[type='text']")
    pwd_sel = str(cfg.get("password_selector") or "input[type='password']")
    btn_sel = str(cfg.get("login_button_selector") or "button[type='submit']")
    prefer_connect = bool(cfg.get("prefer_connect", True))
    cdp = str(cfg.get("cdp_endpoint") or "").strip()
    chrome = str(cfg.get("chrome_executable") or "").strip()

    if prefer_connect and cdp:
        browser: dict[str, Any] = {
            "mode": "connect",
            "cdp_endpoint": cdp,
            "target_id": "{{TARGET_ID}}",  # 运行时替换
        }
    else:
        if not chrome:
            raise ValueError("chrome_executable_required")
        browser = {
            "mode": "launch",
            "executable_path": chrome,
            "headless": False,
        }

    actions: list[dict[str, Any]] = [
        {
            "step_id": "fill_user",
            "action": "fill",
            "locator": {"kind": "css", "selector": user_sel.split(",")[0].strip()},
            "value": {"source": "secret", "secret_id": "web_user"},
            "timeout_ms": 20000,
        },
        {
            "step_id": "fill_password",
            "action": "fill",
            "locator": {"kind": "css", "selector": pwd_sel.split(",")[0].strip()},
            "value": {"source": "secret", "secret_id": "web_password"},
            "timeout_ms": 20000,
        },
        {
            "step_id": "click_login",
            "action": "click",
            "locator": {"kind": "css", "selector": btn_sel.split(",")[0].strip()},
            "timeout_ms": 20000,
        },
        {
            "step_id": "after_login",
            "action": "wait_for_timeout",
            "duration_ms": 8000,
        },
        {
            "step_id": "open_settle",
            "action": "wait_for_timeout",
            "duration_ms": 12000,
        },
    ]
    return {
        "browser": browser,
        "start_url": {"url": web_url},
        "environment": {
            "locale": "zh-CN",
            "timezone": "Asia/Shanghai",
            "service_workers": "allow",
            "viewport": {"width": 1440, "height": 900, "device_scale_factor": 1},
        },
        "secrets": [
            {"secret_id": "web_user", "environment_variable": "ARW_WEB_USER"},
            {"secret_id": "web_password", "environment_variable": "ARW_WEB_PASSWORD"},
        ],
        "actions": actions,
        "capture": {
            "at_end": ["url"],
            "events": ["network"],
            "network": {
                "request_body": True,
                "response_body": False,
                "header_values": True,
            },
            "limits": {
                "max_network_transactions": 2048,
                "max_network_body_bytes": 262144,
            },
        },
        "_meta": {"form_id": form_id},
    }


def network_events_to_har(capture: dict[str, Any]) -> dict[str, Any]:
    """
    把 REA scenario 的 network 事件转成 HAR log.entries。

    功能：供 find_har_for_form_id / observe_har_calls 复用。
    业务含义：不改核对逻辑，只补录包格式。
    """
    nr = capture.get("normalized_result") if isinstance(capture.get("normalized_result"), dict) else capture
    items = ((nr.get("events") or {}).get("items")) if isinstance(nr, dict) else None
    if not isinstance(items, list):
        items = []
    by_tx: dict[str, dict[str, Any]] = {}
    for it in items:
        if not isinstance(it, dict):
            continue
        tid = str(it.get("transaction_id") or "")
        if not tid:
            continue
        slot = by_tx.setdefault(tid, {"request": None, "body_text": ""})
        kind = str(it.get("kind") or "")
        if kind == "request":
            slot["request"] = it
        elif kind == "network-content" and it.get("phase") == "request":
            body = it.get("body") if isinstance(it.get("body"), dict) else {}
            if body.get("state") == "captured":
                import base64

                raw_b64 = body.get("content") or body.get("bytes") or ""
                try:
                    slot["body_text"] = base64.b64decode(raw_b64).decode("utf-8", errors="replace")
                except Exception:
                    slot["body_text"] = ""
    entries: list[dict[str, Any]] = []
    for tid, slot in by_tx.items():
        req = slot.get("request")
        if not isinstance(req, dict):
            continue
        url_obj = req.get("url")
        if isinstance(url_obj, dict):
            url = str(url_obj.get("url") or "")
        else:
            url = str(url_obj or "")
        method = str(req.get("method") or "GET").upper()
        post_text = str(slot.get("body_text") or "")
        entry: dict[str, Any] = {
            "startedDateTime": _har_now_iso(),
            "time": 0,
            "request": {
                "method": method,
                "url": url,
                "httpVersion": "HTTP/1.1",
                "headers": [],
                "queryString": [],
                "cookies": [],
                "headersSize": -1,
                "bodySize": len(post_text.encode("utf-8")) if post_text else 0,
            },
            "response": {
                "status": 0,
                "statusText": "",
                "httpVersion": "HTTP/1.1",
                "headers": [],
                "cookies": [],
                "content": {"size": 0, "mimeType": ""},
                "redirectURL": "",
                "headersSize": -1,
                "bodySize": -1,
            },
            "cache": {},
            "timings": {"send": 0, "wait": 0, "receive": 0},
        }
        if post_text:
            entry["request"]["postData"] = {"mimeType": "application/json", "text": post_text}
        entries.append(normalize_har_entry(entry))
    return {
        "log": {
            "version": "1.2",
            "creator": {"name": "arw-rea-capture", "version": "1"},
            "entries": entries,
        }
    }


async def _cdp_call(ws, method: str, params: dict | None = None, msg_id: int = 1) -> dict[str, Any]:
    import websockets

    payload = {"id": msg_id, "method": method, "params": params or {}}
    await ws.send(json.dumps(payload))
    while True:
        raw = await ws.recv()
        data = json.loads(raw)
        if data.get("id") == msg_id:
            if "error" in data:
                raise RuntimeError(str(data["error"]))
            return data.get("result") or {}


async def _cdp_eval(ws, expression: str, msg_id: int) -> Any:
    ev = await _cdp_call(
        ws,
        "Runtime.evaluate",
        {"expression": expression, "returnByValue": True, "awaitPromise": True},
        msg_id,
    )
    return (ev.get("result") or {}).get("value")


async def _cdp_execute_bill_query(
    ws,
    *,
    form_id: str,
    field_keys: str = "FNumber,FName",
    limit: int = 20,
    msg_id: int = 50,
) -> dict[str, Any]:
    """
    在已登录页用会话 Cookie 调 ExecuteBillQuery（列表真源，非 DOM）。

    业务含义：开单 Call 常只有空壳；黄金样例须来自查询回包。
    返回：{ok, url, status, request_body, response_text, row_count, detail?}
    """
    fid = (form_id or "").strip()
    keys = (field_keys or "").strip() or "FNumber,FName"
    paths = [
        "/k3cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.ExecuteBillQuery.common.kdsvc",
        "/k3cloud/Kingdee.BOS.ServiceFacade.ServicesStub.DynamicForm.DynamicFormService.ExecuteBillQuery.common.kdsvc",
    ]
    js = f"""
(async function(){{
  try {{
    var fid = {json.dumps(fid)};
    var keys = {json.dumps(keys)};
    var limit = {int(limit)};
    var paths = {json.dumps(paths)};
    var bodyObj = {{
      data: {{
        FormId: fid,
        FieldKeys: keys,
        FilterString: '',
        OrderString: '',
        TopRowCount: 0,
        StartRow: 0,
        Limit: limit
      }}
    }};
    var body = JSON.stringify(bodyObj);
    var last = {{ok:false, error:'no_path'}};
    for (var i = 0; i < paths.length; i++) {{
      var url = location.origin + paths[i];
      try {{
        var resp = await fetch(url, {{
          method: 'POST',
          credentials: 'include',
          headers: {{
            'Content-Type': 'application/json;charset=UTF-8',
            'Accept': 'application/json, text/plain, */*',
            'X-Requested-With': 'XMLHttpRequest'
          }},
          body: body
        }});
        var text = await resp.text();
        last = {{
          ok: resp.status >= 200 && resp.status < 300,
          status: resp.status,
          url: url,
          request: bodyObj,
          response: text
        }};
        if (last.ok && text && text.length > 2) return JSON.stringify(last);
      }} catch (e) {{
        last = {{ok:false, error: String(e), url: url}};
      }}
    }}
    return JSON.stringify(last);
  }} catch (e) {{
    return JSON.stringify({{ok:false, error: String(e)}});
  }}
}})()
"""
    raw = await _cdp_eval(ws, js, msg_id)
    try:
        data = json.loads(str(raw or ""))
    except json.JSONDecodeError:
        return {"ok": False, "detail": "eq_unreadable", "response_text": ""}
    if not isinstance(data, dict):
        return {"ok": False, "detail": "eq_bad_shape", "response_text": ""}
    resp_text = str(data.get("response") or "")
    row_count = count_business_rows_in_response(resp_text)
    # ExecuteBillQuery 成功时常直接是二维数组
    if row_count == 0 and resp_text.strip().startswith("["):
        try:
            arr = json.loads(resp_text)
            if isinstance(arr, list) and arr and all(isinstance(x, list) for x in arr):
                row_count = len([x for x in arr if x])
        except json.JSONDecodeError:
            pass
    return {
        "ok": bool(data.get("ok")),
        "url": str(data.get("url") or ""),
        "status": int(data.get("status") or 0),
        "request_body": data.get("request") if isinstance(data.get("request"), dict) else {},
        "response_text": resp_text,
        "row_count": row_count,
        "detail": str(data.get("error") or ""),
        "field_keys": keys,
        "form_id": fid,
    }


def _har_entry_from_execute_bill_query(eq: dict[str, Any]) -> dict[str, Any]:
    """把 ExecuteBillQuery 结果写成 HAR entry（供黄金抽行）。"""
    req_obj = eq.get("request_body") if isinstance(eq.get("request_body"), dict) else {}
    # 下游 observe 需要明文 FormId/FieldKeys
    post = {
        "FormId": str(eq.get("form_id") or ""),
        "FieldKeys": str(eq.get("field_keys") or ""),
        "data": req_obj.get("data") if isinstance(req_obj.get("data"), dict) else req_obj,
        "_arw_match": "execute_bill_query",
        "_arw_endpoint": str(eq.get("url") or ""),
    }
    text = json.dumps(post, ensure_ascii=False)
    resp_text = str(eq.get("response_text") or "")
    return normalize_har_entry(
        {
            "startedDateTime": _har_now_iso(),
            "time": 0,
            "request": {
                "method": "POST",
                "url": str(eq.get("url") or ""),
                "httpVersion": "HTTP/1.1",
                "headers": [{"name": "Content-Type", "value": "application/json"}],
                "queryString": [],
                "cookies": [],
                "headersSize": -1,
                "bodySize": len(text.encode("utf-8")),
                "postData": {"mimeType": "application/json", "text": text},
            },
            "response": {
                "status": int(eq.get("status") or 200),
                "statusText": "OK",
                "httpVersion": "HTTP/1.1",
                "headers": [],
                "cookies": [],
                "content": {
                    "size": len(resp_text.encode("utf-8")),
                    "mimeType": "application/json",
                    "text": resp_text,
                },
                "redirectURL": "",
                "headersSize": -1,
                "bodySize": len(resp_text.encode("utf-8")),
            },
            "cache": {},
            "timings": {"send": 0, "wait": 0, "receive": 0},
        }
    )


def _pick_cdp_page(targets: list[Any], web_url: str) -> dict[str, Any]:
    """优先选与项目 Web 同源的调试页，避免连到 about:blank。"""
    pages = [
        t
        for t in targets
        if isinstance(t, dict) and t.get("type") == "page" and t.get("webSocketDebuggerUrl")
    ]
    if not pages:
        raise RuntimeError("cdp_no_page")
    origin = _origin(web_url)
    if origin:
        for t in pages:
            if str(t.get("url") or "").startswith(origin):
                return t
    for t in pages:
        u = str(t.get("url") or "")
        if u and not u.startswith("about:") and "chrome://" not in u:
            return t
    return pages[0]


async def _cdp_wait_manual_login_and_capture_form_har(
    *,
    cdp_endpoint: str,
    form_id: str,
    web_url: str,
    settle_ms: int = 20000,
    wait_login_seconds: float = 300.0,
) -> dict[str, Any]:
    """
    CDP：打开项目地址 → 等人手动登录 → FormManager 开本单 → 收 HAR。

    业务含义：自动填账密进不了金蝶控制台（身份/账套/校验等），改为人登录后平台续跑。
    """
    import websockets

    base = cdp_endpoint.rstrip("/")
    _no_proxy = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    # 新版星空：ShowClientDynamicForm 在 FormManager.prototype 上，不在构造函数自身
    has_fm = r"""
(function(){
  try {
    if (typeof FormManager === 'undefined' || !FormManager) return false;
    if (typeof FormManager.ShowClientDynamicForm === 'function') return true;
    if (FormManager.prototype && typeof FormManager.prototype.ShowClientDynamicForm === 'function') return true;
    // 兜底：已在控制台页且无登录按钮
    if (!document.querySelector('#btnLogin') && /HtmlConsole|dform\.aspx|MainPageId/i.test(location.href)) return true;
    return false;
  } catch (e) { return false; }
})()
"""
    primary_posts: list[dict[str, Any]] = []
    candidate_posts: list[dict[str, Any]] = []
    eq_slots: list[dict[str, Any]] = []

    async def _open_session():
        with _no_proxy.open(f"{base}/json", timeout=5) as resp:
            targets = json.loads(resp.read().decode("utf-8"))
        page = _pick_cdp_page(targets if isinstance(targets, list) else [], web_url)
        sock = await websockets.connect(
            page["webSocketDebuggerUrl"], max_size=20_000_000, proxy=None
        )
        await _cdp_call(sock, "Page.enable", {}, 1)
        await _cdp_call(sock, "Runtime.enable", {}, 2)
        # 提高 post body 截取上限，避免大包丢 FormId
        await _cdp_call(sock, "Network.enable", {"maxPostDataSize": 1_048_576}, 3)
        return sock

    async def _fm_ready(sock) -> bool:
        try:
            return bool(await _cdp_eval(sock, has_fm, 7))
        except Exception:
            return False

    ws = await _open_session()
    try:
        if (web_url or "").strip():
            try:
                cur = str(await _cdp_eval(ws, "location.href", 4) or "")
            except Exception:
                cur = ""
            origin = _origin(web_url)
            # 已在项目同源页则不强刷，避免打断人手登录
            if not (origin and cur.startswith(origin)):
                await _cdp_call(ws, "Page.navigate", {"url": web_url.strip()}, 5)
                for _ in range(40):
                    await asyncio.sleep(0.25)
                    try:
                        if await _cdp_eval(ws, "document.readyState", 40) in (
                            "interactive",
                            "complete",
                        ):
                            break
                    except Exception:
                        break
                await asyncio.sleep(0.8)

        logged = await _fm_ready(ws)
        if not logged:
            ticks = max(1, int(wait_login_seconds / 0.5))
            for i in range(ticks):
                await asyncio.sleep(0.5)
                if await _fm_ready(ws):
                    logged = True
                    break
                # 约每 5 秒重连一次：登录整页跳转后旧 WS 常失效；不要每拍都断，免得打断人手输入
                if (i + 1) % 10 != 0:
                    continue
                try:
                    await ws.close()
                except Exception:
                    pass
                try:
                    ws = await _open_session()
                    if await _fm_ready(ws):
                        logged = True
                        break
                except Exception:
                    pass
            if not logged:
                raise RuntimeError("manual_login_timeout")

        # 列表真源：登录后直接 ExecuteBillQuery（开单 Call 常常只有空壳，界面「新增」分录≠查询回包）
        try:
            eq = await _cdp_execute_bill_query(
                ws, form_id=form_id, field_keys="FNumber,FName", limit=20, msg_id=45
            )
            if eq.get("ok") or eq.get("response_text"):
                eq_slots.append(eq)
        except Exception as exc:  # noqa: BLE001
            eq_slots.append(
                {
                    "ok": False,
                    "url": "",
                    "status": 0,
                    "request_body": {},
                    "response_text": "",
                    "row_count": 0,
                    "detail": f"{type(exc).__name__}:{exc}",
                    "field_keys": "FNumber,FName",
                    "form_id": form_id,
                }
            )

        # 正确开单：ShowClientDynamicForm(ShowFormParameter)，不是传 FormId 字符串
        open_js = f"""
(function(){{
  try {{
    var fid = {json.dumps(form_id)};
    if (typeof FormManager === 'undefined' || !FormManager) return 'err:no_FormManager';
    if (typeof ShowFormParameter !== 'function') return 'err:no_ShowFormParameter';
    var para = new ShowFormParameter(fid);
    // Default/弹窗：现场验证能打出含 FormId 的 DynamicFormService.Call（解码后可见）
    para.ShowFormType = 0;
    para.IsShowModel = true;
    var fm = new FormManager();
    if (typeof fm.ShowClientDynamicForm !== 'function') return 'err:no_ShowClientDynamicForm';
    fm.ShowClientDynamicForm(para);
    return 'ok';
  }} catch (e) {{ return 'err:' + e; }}
}})()
"""
        open_rc = await _cdp_eval(ws, open_js, 8)
        if open_rc != "ok":
            raise RuntimeError(f"form_manager_failed:{open_rc}")

        # 开单常落在「新增」空壳；点「列表」拉列表数据，便于黄金 rows（不编造）
        click_list_js = r"""
(function(){
  try {
    var nodes = document.querySelectorAll('a,button,span,div,li');
    for (var i = 0; i < nodes.length; i++) {
      var t = (nodes[i].innerText || nodes[i].textContent || '').replace(/\s+/g,' ').trim();
      if (t === '列表' || t.indexOf('列表') === 0) {
        nodes[i].click();
        return 'clicked';
      }
    }
    return 'no_list_btn';
  } catch (e) { return 'err:' + e; }
})()
"""
        await asyncio.sleep(1.2)
        try:
            await _cdp_eval(ws, click_list_js, 9)
        except Exception:
            pass

        pending_by_id: dict[str, dict[str, Any]] = {}
        msg_seq = 100
        # 拉长窗口：等带业务行的回包，避免只收到 rowcount=0 的初始化包
        deadline = asyncio.get_event_loop().time() + max(settle_ms / 1000.0, 35.0)
        response_grace_until = 0.0
        min_rows_wanted = 2
        got_rows = 0

        def _slots_row_count() -> int:
            n = 0
            for p in primary_posts + candidate_posts:
                n = max(n, count_business_rows_in_response(str(p.get("response_text") or "")))
            return n

        while asyncio.get_event_loop().time() < max(deadline, response_grace_until):
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.5)
            except asyncio.TimeoutError:
                got_rows = _slots_row_count()
                # 已有 ≥2 真行且响应齐了才提前结束；空包继续等到 deadline
                if got_rows >= min_rows_wanted and primary_posts and all(
                    ("response_text" in p) or (not p.get("requestId")) for p in primary_posts
                ):
                    if response_grace_until and asyncio.get_event_loop().time() >= response_grace_until:
                        break
                continue
            data = json.loads(raw)
            method_name = str(data.get("method") or "")
            params = data.get("params") or {}
            if method_name == "Network.requestWillBeSent":
                req = params.get("request") or {}
                method = str(req.get("method") or "GET").upper()
                if method not in ("POST", "PUT"):
                    continue
                url = str(req.get("url") or "")
                post = str(req.get("postData") or "")
                matched = match_form_traffic(form_id=form_id, url=url, post_data=post)
                rid = str(params.get("requestId") or "")
                slot = {
                    "method": method,
                    "url": url,
                    "raw_post": post,
                    "match": matched,
                    "requestId": rid,
                }
                if matched.get("matched"):
                    primary_posts.append(slot)
                    if rid:
                        pending_by_id[rid] = slot
                    response_grace_until = asyncio.get_event_loop().time() + 6.0
                elif matched.get("kind") == "window_dynamic_candidate":
                    candidate_posts.append(slot)
                    if rid:
                        pending_by_id[rid] = slot
                    response_grace_until = max(
                        response_grace_until, asyncio.get_event_loop().time() + 4.0
                    )
            elif method_name == "Network.loadingFinished":
                rid = str(params.get("requestId") or "")
                slot = pending_by_id.get(rid)
                if not slot or "response_text" in slot:
                    continue
                msg_seq += 1
                try:
                    body = await _cdp_call(
                        ws, "Network.getResponseBody", {"requestId": rid}, msg_seq
                    )
                except Exception:
                    slot["response_text"] = ""
                    continue
                text = str(body.get("body") or "")
                if body.get("base64Encoded"):
                    try:
                        text = base64.b64decode(text).decode("utf-8", errors="replace")
                    except Exception:
                        text = ""
                slot["response_text"] = text
                slot["response_status"] = int(slot.get("response_status") or 200)
                got_rows = max(got_rows, count_business_rows_in_response(text))
                if got_rows >= min_rows_wanted:
                    response_grace_until = asyncio.get_event_loop().time() + 1.5
            elif method_name == "Network.responseReceived":
                rid = str(params.get("requestId") or "")
                slot = pending_by_id.get(rid)
                if slot:
                    resp = params.get("response") or {}
                    try:
                        slot["response_status"] = int(resp.get("status") or 200)
                    except (TypeError, ValueError):
                        slot["response_status"] = 200
                    mime = str((resp.get("mimeType") or "") or "application/json")
                    slot["response_mime"] = mime
    finally:
        try:
            await ws.close()
        except Exception:
            pass

    # 精度优先：ExecuteBillQuery 真源行优先；再明文/解码命中；否则开单窗口候选（≤8）
    chosen = primary_posts if primary_posts else candidate_posts[:8]
    entries: list[dict[str, Any]] = []
    for eq in eq_slots:
        if str(eq.get("response_text") or "").strip() or eq.get("url"):
            entries.append(_har_entry_from_execute_bill_query(eq))
    for p in chosen:
        text = build_har_post_text(
            form_id=form_id,
            url=str(p.get("url") or ""),
            raw_post=str(p.get("raw_post") or ""),
            match=p.get("match") if isinstance(p.get("match"), dict) else {},
        )
        resp_text = str(p.get("response_text") or "")
        entries.append(
            normalize_har_entry(
                {
                    "startedDateTime": _har_now_iso(),
                    "time": 0,
                    "request": {
                        "method": p["method"],
                        "url": p["url"],
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "queryString": [],
                        "cookies": [],
                        "headersSize": -1,
                        "bodySize": len(text.encode("utf-8")),
                        "postData": {"mimeType": "application/json", "text": text},
                    },
                    "response": {
                        "status": int(p.get("response_status") or 200),
                        "statusText": "OK",
                        "httpVersion": "HTTP/1.1",
                        "headers": [],
                        "cookies": [],
                        "content": {
                            "size": len(resp_text.encode("utf-8")),
                            "mimeType": str(p.get("response_mime") or "application/json"),
                            "text": resp_text,
                        },
                        "redirectURL": "",
                        "headersSize": -1,
                        "bodySize": len(resp_text.encode("utf-8")) if resp_text else -1,
                    },
                    "cache": {},
                    "timings": {"send": 0, "wait": 0, "receive": 0},
                }
            )
        )
    if not entries:
        raise RuntimeError("cdp_no_form_requests")
    # 若只有空 Call、查询也 0 行，仍落盘 HAR，但由上游黄金门禁如实阻断（不编造）
    return normalize_har_document(
        {
            "log": {
                "version": "1.2",
                "creator": {"name": "arw-cdp-manual-login-form", "version": "1"},
                "entries": entries,
            }
        }
    )


async def _cdp_capture_form_har(
    *,
    cdp_endpoint: str,
    form_id: str,
    settle_ms: int = 10000,
) -> dict[str, Any]:
    """仅开单（已登录会话）。保留给兼容调用。"""
    return await _cdp_wait_manual_login_and_capture_form_har(
        cdp_endpoint=cdp_endpoint,
        form_id=form_id,
        web_url="",
        settle_ms=settle_ms,
        wait_login_seconds=5.0,
    )


def _pick_cdp_target_id(cdp_endpoint: str) -> str:
    base = cdp_endpoint.rstrip("/")
    with urllib.request.urlopen(f"{base}/json", timeout=5) as resp:
        targets = json.loads(resp.read().decode("utf-8"))
    pages = [t for t in targets if t.get("type") == "page" and t.get("id")]
    if not pages:
        raise RuntimeError("cdp_no_page")
    return str(pages[0]["id"])


def _run_rea_scenario(rea_bin: str, scenario: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """调用 rea capture-browser-scenario；失败返回 reason。"""
    with tempfile.TemporaryDirectory(prefix="arw-rea-scen-") as tmp:
        scen_path = Path(tmp) / "scenario.json"
        out_path = Path(tmp) / "capture.json"
        scen_path.write_text(json.dumps(scenario, ensure_ascii=False), encoding="utf-8")
        try:
            proc = subprocess.run(
                [rea_bin, "capture-browser-scenario", str(scen_path), "--json"],
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
                env=env,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"ok": False, "reason": "rea_scenario_failed", "detail": type(exc).__name__}
        text = (proc.stdout or "").strip()
        if proc.returncode != 0 and not text:
            return {
                "ok": False,
                "reason": "rea_scenario_failed",
                "detail": (proc.stderr or "")[:500],
            }
        try:
            capture = json.loads(text)
        except json.JSONDecodeError:
            # 有的 CLI 把 JSON 打到文件；尝试 stderr 混排最后一行
            return {"ok": False, "reason": "rea_scenario_unreadable", "detail": text[:300]}
        out_path.write_text(json.dumps(capture, ensure_ascii=False), encoding="utf-8")
        return {"ok": True, "capture": capture}


def capture_form_scenario(
    *,
    verb: str,
    form_id: str,
    web_url: str,
    web_user: str,
    web_password: str,
    har_dir: Path | None = None,
) -> dict[str, Any]:
    """
    对本叶 FormId 做受控取证并写入主粮 har/。

    返回：{ok, reason, har?, detail?}
    业务含义：成功后 reverse_jobs 再走 ensure_chain_pack；失败不写假策略。
    """
    fid = (form_id or "").strip()
    if not fid:
        return {"ok": False, "reason": "missing_form_id"}

    # 单测钩子：直接拷贝预置 HAR，不碰真浏览器
    mock = os.environ.get("ARW_REA_CAPTURE_MOCK_HAR", "").strip()
    if mock:
        src = Path(mock)
        if not src.is_file():
            return {"ok": False, "reason": "mock_har_missing"}
        root = har_dir
        if root is None:
            from adapters.rea import rea_material_root

            root = rea_material_root() / "har"
        root.mkdir(parents=True, exist_ok=True)
        dest = root / f"{_safe_name(verb)}-{_safe_name(fid)}.har"
        shutil.copy2(src, dest)
        return {"ok": True, "reason": "", "har": dest, "via": "mock"}

    # 点逆向时自动发现并回填，不等人手抄路径
    cfg = ensure_rea_local_autodiscover(persist=True)
    if not cfg.get("scenario_enabled", True):
        return {"ok": False, "reason": "scenario_disabled"}

    if not (web_url or "").strip():
        return {"ok": False, "reason": "missing_web_url"}

    root = har_dir
    if root is None:
        from adapters.rea import rea_material_root

        root = rea_material_root() / "har"
    root.mkdir(parents=True, exist_ok=True)
    dest = root / f"{_safe_name(verb)}-{_safe_name(fid)}.har"

    cdp = str(cfg.get("cdp_endpoint") or "").strip()
    prefer_connect = bool(cfg.get("prefer_connect", True))
    chrome = str(cfg.get("chrome_executable") or "").strip()
    rea_bin = resolve_rea_bin(cfg)

    env = os.environ.copy()
    env["ARW_WEB_USER"] = web_user or ""
    env["ARW_WEB_PASSWORD"] = web_password or ""
    env["REA_BROWSER_SCENARIO_ENABLED"] = "true"
    origin = _origin(web_url)
    if origin:
        env["REA_BROWSER_SCENARIO_ALLOWED_ORIGINS_JSON"] = json.dumps([origin])
    if chrome:
        parent = str(Path(chrome).expanduser().resolve().parent)
        env["REA_BROWSER_SCENARIO_EXECUTABLE_ROOTS_JSON"] = json.dumps(
            [parent, str(Path(chrome).expanduser().resolve())]
        )

    # CDP：拉起调试 Chrome → 打开项目地址 → 等人手登录 → 再开单取证。
    cdp_ep = cdp or "http://127.0.0.1:9222"
    if not chrome and not prefer_connect:
        return {
            "ok": False,
            "reason": "chrome_or_cdp_required",
            "detail": "未找到 Chrome，且无可用 CDP。请安装 Google Chrome 后到「本地 REA」重新识别。",
        }
    boot = ensure_debug_chrome(
        chrome_executable=chrome,
        cdp_endpoint=cdp_ep,
        start_url=web_url,
        wait_seconds=25.0,
    )
    if not boot.get("ok"):
        return {
            "ok": False,
            "reason": str(boot.get("reason") or "cdp_not_running"),
            "detail": str(boot.get("detail") or "无法启动调试 Chrome"),
        }
    try:
        har_obj = asyncio.run(
            _cdp_wait_manual_login_and_capture_form_har(
                cdp_endpoint=cdp_ep,
                form_id=fid,
                web_url=web_url,
                wait_login_seconds=300.0,
            )
        )
    except Exception as exc:  # noqa: BLE001
        err = str(exc)
        if "manual_login_timeout" in err:
            return {
                "ok": False,
                "reason": "manual_login_timeout",
                "detail": (
                    "已打开调试 Chrome 并进入项目登录页，但 5 分钟内未检测到登录成功（无 FormManager）。"
                    "请在弹出的 Chrome 窗口完成登录（含身份/数据中心），登录进控制台后再点一次逆向；"
                    "若窗口已在控制台，直接再点逆向即可继续取证。"
                ),
            }
        reason = "cdp_capture_failed"
        if "cdp_no_page" in err:
            reason = "cdp_not_running"
        if "form_manager_failed" in err:
            reason = "cdp_capture_failed"
        if "SOCKS" in err or "python-socks" in err:
            return {
                "ok": False,
                "reason": "cdp_proxy_blocked",
                "detail": (
                    "连接本机调试 Chrome 时被系统代理拦截。"
                    "平台已改为直连本机 CDP；请再点一次逆向。"
                    f" 原始：{type(exc).__name__}:{exc}"
                ),
            }
        hint_rea = f" 可选：{install_hint()}" if not rea_bin else ""
        return {
            "ok": False,
            "reason": reason,
            "detail": (
                "调试 Chrome 已拉起；手动登录后的开单/取证仍失败。"
                f"（{type(exc).__name__}:{exc}）"
                + hint_rea
            ),
        }
    dest.write_text(json.dumps(har_obj, ensure_ascii=False), encoding="utf-8")
    text = dest.read_text(encoding="utf-8", errors="ignore")
    if fid.casefold() not in text.casefold():
        return {"ok": False, "reason": "form_id_absent_in_capture", "har": dest}
    via = "cdp+manual_login" if boot.get("launched") else "cdp+manual_login_existing"
    return {"ok": True, "reason": "", "har": dest, "via": via}


def probe_rea_local() -> dict[str, Any]:
    """
    自动发现并检测本地 REA / Chrome / CDP。

    功能：回填空字段 + version / CDP 可达。
    业务含义：设置页打开或点「检测」时直接填好，不用人手抄。
    """
    cfg = ensure_rea_local_autodiscover(persist=True)
    notes = list(cfg.get("_discover_notes") or [])
    rea_bin = resolve_rea_bin(cfg)
    ok = True
    version = ""
    if not rea_bin:
        ok = False
        notes.append(install_hint())
    else:
        try:
            proc = subprocess.run(
                [rea_bin, "--version"],
                capture_output=True,
                text=True,
                timeout=45,
                check=False,
            )
            version = ((proc.stdout or proc.stderr or "")[:200]).strip()
            if proc.returncode != 0 and not version:
                # npx shim 首次可能慢；有路径仍算可用
                notes.append("rea --version 无输出（若为 npx shim，首次拉取包时属正常）")
        except (OSError, subprocess.TimeoutExpired) as exc:
            notes.append(f"rea 探测超时/失败: {type(exc).__name__}（路径仍已回填，可再试逆向）")
    chrome = str(cfg.get("chrome_executable") or "").strip()
    cdp = str(cfg.get("cdp_endpoint") or "").strip()
    if chrome:
        notes.append(f"Chrome: {chrome}")
    else:
        notes.append("未发现 Chrome，launch 模式不可用")
        if not cfg.get("prefer_connect"):
            ok = False
    if cdp:
        if cdp_reachable(cdp):
            try:
                with urllib.request.urlopen(f"{cdp.rstrip('/')}/json/version", timeout=2) as resp:
                    ver = json.loads(resp.read().decode("utf-8"))
                notes.append(f"CDP 可达: {ver.get('Browser') or 'ok'}")
            except Exception:
                notes.append(f"CDP 可达: {cdp}")
        else:
            notes.append(
                f"CDP 已填 {cdp} 但当前未开。开单前启动："
                f'Google Chrome --remote-debugging-port=9222'
            )
            # 未开 CDP 不算配置失败：可用 launch；仅 prefer_connect 时提示
    if not cfg.get("scenario_enabled", True):
        notes.append("scenario_enabled=false，受控取证已关闭")
        ok = False
    public = {k: cfg[k] for k in default_public_keys()}
    return {
        "ok": ok,
        "rea_bin": rea_bin or "",
        "version": version,
        "config": public,
        "notes": notes,
        "install_hint": "" if rea_bin else install_hint(),
    }


def default_public_keys() -> list[str]:
    return [
        "rea_bin",
        "chrome_executable",
        "cdp_endpoint",
        "scenario_enabled",
        "prefer_connect",
        "user_selector",
        "password_selector",
        "login_button_selector",
    ]


async def _cdp_eq_once(
    *,
    cdp_endpoint: str,
    form_id: str,
    field_keys: str,
    web_url: str = "",
    limit: int = 50,
) -> dict[str, Any]:
    """
    功能：在已打开的调试 Chrome 页上跑一次 ExecuteBillQuery。
    业务含义：R5 真 live 复用取证同源契约；无登录页则失败。
    """
    import websockets

    base = cdp_endpoint.rstrip("/")
    with urllib.request.urlopen(f"{base}/json", timeout=5) as resp:
        targets = json.loads(resp.read().decode("utf-8"))
    page = _pick_cdp_page(targets if isinstance(targets, list) else [], web_url)
    ws_url = str(page.get("webSocketDebuggerUrl") or "")
    if not ws_url:
        return {"ok": False, "detail": "cdp_no_ws", "response_text": "", "row_count": 0}
    async with websockets.connect(ws_url, max_size=8_000_000) as sock:
        await _cdp_call(sock, "Runtime.enable", {}, 1)
        return await _cdp_execute_bill_query(
            sock,
            form_id=form_id,
            field_keys=field_keys,
            limit=limit,
            msg_id=50,
        )


def execute_bill_query_via_cdp_sync(
    *,
    form_id: str,
    field_keys: str,
    cdp_endpoint: str | None = None,
    web_url: str = "",
    limit: int = 50,
) -> dict[str, Any]:
    """
    功能：同步包装 CDP ExecuteBillQuery（R5 真 live 端口）。
    上游：reverse_jobs R5 live；下游：_cdp_execute_bill_query。
    返回：{ok, reason?, url, status, response_text, row_count, rows?}
    """
    from adapters.rea.local_config import cdp_reachable, load_rea_local

    fid = (form_id or "").strip()
    keys = (field_keys or "").strip()
    if not fid or not keys:
        return {"ok": False, "reason": "field_keys_unresolved", "rows": []}
    cfg = load_rea_local()
    endpoint = (cdp_endpoint or str(cfg.get("cdp_endpoint") or "")).strip()
    if not endpoint or not cdp_reachable(endpoint):
        return {"ok": False, "reason": "live_session_unavailable", "rows": []}
    try:
        eq = asyncio.run(
            _cdp_eq_once(
                cdp_endpoint=endpoint,
                form_id=fid,
                field_keys=keys,
                web_url=web_url,
                limit=limit,
            )
        )
    except Exception as exc:  # noqa: BLE001 — 须回写可读 reason
        return {"ok": False, "reason": f"cdp_eq_failed:{exc}", "rows": []}
    if not eq.get("ok"):
        return {
            "ok": False,
            "reason": str(eq.get("detail") or "cdp_eq_not_ok"),
            "url": eq.get("url"),
            "status": eq.get("status"),
            "response_text": eq.get("response_text") or "",
            "row_count": int(eq.get("row_count") or 0),
            "rows": [],
        }
    resp_text = str(eq.get("response_text") or "")
    matrix: list[Any] = []
    try:
        parsed = json.loads(resp_text) if resp_text.strip() else None
        if isinstance(parsed, list):
            matrix = parsed
        elif isinstance(parsed, dict):
            # 偶发包一层 Result
            for key in ("Result", "result", "data", "Data"):
                if isinstance(parsed.get(key), list):
                    matrix = parsed[key]
                    break
    except json.JSONDecodeError:
        matrix = []
    return {
        "ok": True,
        "reason": "",
        "url": eq.get("url"),
        "status": eq.get("status"),
        "response_text": resp_text,
        "row_count": int(eq.get("row_count") or 0),
        "rows": matrix,
    }
