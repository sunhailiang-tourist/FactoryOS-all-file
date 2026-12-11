# -*- coding: utf-8 -*-
"""
Locate-before-click（CI-D1 · 平台通用）。

作用：纯展示文案不得直接进 scenario；先在已连接页内发现可构造定位
      （css / role+name / test_id），失败记 locate_failed。
业务关联：清单驱动全量取证 WP-D；禁止 kind=text 出站。
上游：web_orchestrate 主动档构造 scenario 前。
下游：build_strong_web_scenario / gap_ledger clickable 升级。
关联文档：REA-清单驱动全量取证与R5诚实结案-修改策略-2026-11-11 §WP-D。
绝对门禁：零厂商 API path；永不 raise；无 CDP/target → locate_failed。
"""
from __future__ import annotations

import asyncio
import json
import urllib.request
from typing import Any
from urllib.parse import urlparse


def _http_json(url: str, timeout: float = 3.0) -> Any:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _pick_page_ws(cdp_endpoint: str, target_id: str = "") -> str | None:
    """功能：从 CDP /json/list 取 page 的 webSocketDebuggerUrl。"""
    ep = (cdp_endpoint or "").strip().rstrip("/")
    if not ep:
        return None
    try:
        pages = _http_json(f"{ep}/json/list", timeout=3.0)
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(pages, list):
        return None
    want = str(target_id or "").strip()
    for item in pages:
        if not isinstance(item, dict):
            continue
        if str(item.get("type") or "") != "page":
            continue
        tid = str(item.get("id") or "").strip()
        ws = str(item.get("webSocketDebuggerUrl") or "").strip()
        if not ws:
            continue
        if want and tid != want:
            continue
        return ws
    for item in pages:
        if isinstance(item, dict) and str(item.get("type") or "") == "page":
            ws = str(item.get("webSocketDebuggerUrl") or "").strip()
            if ws:
                return ws
    return None


_LOCATE_JS = r"""
(function(needle){
  needle = String(needle || '').trim();
  if (!needle) return {ok:false, reason:'empty_needle'};
  function visible(el){
    if (!el) return false;
    var st = window.getComputedStyle(el);
    if (!st || st.display==='none' || st.visibility==='hidden' || st.opacity==='0') return false;
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }
  function labelOf(el){
    return String(
      (el.innerText || el.textContent || el.value || el.getAttribute('title') ||
       el.getAttribute('aria-label') || el.getAttribute('data-title') || '')
    ).replace(/\s+/g,' ').trim();
  }
  function cssPath(el){
    if (el.id) return '#' + (window.CSS && CSS.escape ? CSS.escape(el.id) : el.id);
    var testId = el.getAttribute('data-testid') || el.getAttribute('data-test-id');
    if (testId) return '[data-testid="' + String(testId).replace(/"/g,'\\"') + '"]';
    var parts = [];
    var cur = el;
    for (var depth=0; cur && cur.nodeType===1 && depth<6; depth++){
      var name = cur.tagName.toLowerCase();
      if (cur.id){ parts.unshift('#' + (window.CSS && CSS.escape ? CSS.escape(cur.id) : cur.id)); break; }
      var parent = cur.parentElement;
      if (!parent){ parts.unshift(name); break; }
      var siblings = Array.prototype.filter.call(parent.children, function(n){ return n.tagName===cur.tagName; });
      if (siblings.length === 1) parts.unshift(name);
      else {
        var idx = siblings.indexOf(cur) + 1;
        parts.unshift(name + ':nth-of-type(' + idx + ')');
      }
      cur = parent;
    }
    return parts.join(' > ');
  }
  var sels = 'button,a,[role="button"],input[type="button"],input[type="submit"],[class*="btn"],[class*="toolbar"] *';
  var nodes = Array.prototype.slice.call(document.querySelectorAll(sels));
  var hits = [];
  for (var i=0;i<nodes.length;i++){
    var el = nodes[i];
    if (!visible(el)) continue;
    var lab = labelOf(el);
    if (!lab) continue;
    // 禁止 needle⊃lab 误匹配（反审核 → 审核）；仅 exact 或 lab⊃needle
    if (lab === needle) hits.push({el:el, lab:lab, exact:true, score:3});
    else if (lab.indexOf(needle) >= 0) hits.push({el:el, lab:lab, exact:false, score:2});
  }
  hits.sort(function(a,b){ return (b.score||0)-(a.score||0); });
  if (!hits.length) return {ok:false, reason:'locate_failed', needle:needle, scanned:nodes.length};
  var best = hits[0].el;
  var role = (best.getAttribute('role') || (best.tagName.toLowerCase()==='button' ? 'button' : '') || '').trim();
  var testId = best.getAttribute('data-testid') || best.getAttribute('data-test-id') || '';
  var out = {
    ok: true,
    reason: '',
    text: hits[0].lab,
    selector: cssPath(best),
    role: role || null,
    name: hits[0].lab,
    test_id: testId || null,
    tag: best.tagName.toLowerCase(),
    href: location.href
  };
  return out;
})
"""


async def _locate_async(
    *,
    cdp_endpoint: str,
    needle: str,
    target_id: str = "",
) -> dict[str, Any]:
    import websockets

    ws_url = _pick_page_ws(cdp_endpoint, target_id)
    if not ws_url:
        return {"ok": False, "reason": "locate_failed", "detail": "no_page_ws"}
    # file:// 与部分环境 websockets 需直连
    async with websockets.connect(ws_url, open_timeout=8, close_timeout=3, max_size=8_000_000) as ws:
        expr = f"({_LOCATE_JS})({json.dumps(needle)})"
        payload = {
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {"expression": expr, "returnByValue": True, "awaitPromise": True},
        }
        await ws.send(json.dumps(payload))
        while True:
            raw = await ws.recv()
            data = json.loads(raw)
            if data.get("id") != 1:
                continue
            if "error" in data:
                return {"ok": False, "reason": "locate_failed", "detail": str(data["error"])[:200]}
            val = ((data.get("result") or {}).get("result") or {}).get("value")
            if isinstance(val, dict):
                return val
            return {"ok": False, "reason": "locate_failed", "detail": "empty_eval"}


def locate_text_on_page(
    *,
    text: str,
    cdp_endpoint: str,
    target_id: str = "",
) -> dict[str, Any]:
    """
    功能：在 CDP page 上按可见文案定位，升级为可构造 locator。
    返回：{ok, reason, selector?, role?, name?, test_id?, text?}；永不 raise。
    """
    needle = str(text or "").strip()
    if not needle:
        return {"ok": False, "reason": "locate_failed", "detail": "empty_text"}
    ep = str(cdp_endpoint or "").strip()
    if not ep:
        return {"ok": False, "reason": "locate_failed", "detail": "no_cdp"}
    try:
        return asyncio.run(
            _locate_async(cdp_endpoint=ep, needle=needle, target_id=str(target_id or ""))
        )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": "locate_failed", "detail": f"{type(exc).__name__}:{exc}"}


def enrich_op_clickable_via_locate(
    op: dict[str, Any],
    *,
    cdp_endpoint: str,
    target_id: str = "",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """
    功能：若 op 仅有 text/title 无可构造 locator，则页内 locate 升级 clickable。
    返回：(新 op, locate 报告)。
    """
    out = dict(op or {})
    clickable = out.get("clickable") if isinstance(out.get("clickable"), dict) else {}
    clickable = dict(clickable)
    if (
        str(clickable.get("selector") or "").strip()
        or (str(clickable.get("role") or "").strip() and str(clickable.get("name") or clickable.get("text") or "").strip())
        or str(clickable.get("test_id") or "").strip()
    ):
        return out, {"ok": True, "reason": "already_constructible", "skipped": True}

    needle = (
        str(clickable.get("text") or clickable.get("title") or out.get("title") or out.get("op_id") or "")
        .strip()
    )
    loc = locate_text_on_page(text=needle, cdp_endpoint=cdp_endpoint, target_id=target_id)
    report = {"needle": needle, **(loc if isinstance(loc, dict) else {"ok": False, "reason": "locate_failed"})}
    if not loc.get("ok"):
        report["reason"] = str(loc.get("reason") or "locate_failed")
        return out, report

    if loc.get("selector"):
        clickable["selector"] = str(loc["selector"])
    if loc.get("role") and loc.get("name"):
        clickable["role"] = str(loc["role"])
        clickable["name"] = str(loc["name"])
    if loc.get("test_id"):
        clickable["test_id"] = str(loc["test_id"])
    if loc.get("text"):
        clickable["text"] = str(loc["text"])
    out["clickable"] = clickable
    if clickable.get("selector"):
        out["selector"] = clickable["selector"]
    report["upgraded"] = {
        k: clickable.get(k) for k in ("selector", "role", "name", "test_id", "text") if clickable.get(k)
    }
    return out, report


__all__ = ["enrich_op_clickable_via_locate", "locate_text_on_page"]
