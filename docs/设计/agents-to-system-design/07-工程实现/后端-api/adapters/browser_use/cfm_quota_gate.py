"""
开池额度门禁（探针 + 近期熔断）。

作用：区分 RPM 限流与周/月额度上限；防 Key 个数假绿。
业务关联：ARW_BU_CFM_GAP_POOL 硬门禁 H5b/H5c。
上游：cfm_gap_pool.evaluate_pool_gates。
下游：LLM HTTP 兼容端点（最小 chat）。
关联文档：browser-use缺口补跑三账号Worker池-平台落地方案 v1.1.1 §5.3。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from adapters.browser_use.config import (
    cfm_gap_pool_quota_fail_ratio,
    cfm_gap_pool_quota_lookback_jobs,
    cfm_gap_pool_quota_probe,
    jobs_dir,
    llm_api_key_pool,
    llm_env_config,
    load_adapter_dotenv,
)

_QUOTA_MARKERS = (
    "使用上限",
    "1310",
    "quota",
    "quota exhausted",
    "weekly",
    "monthly",
    "已达到每周",
    "已达到每月",
)


def key_fingerprint(key: str) -> str:
    """功能：Key 末 4 位指纹（日志用；非密钥本身）。"""
    k = (key or "").strip()
    if len(k) < 4:
        return "****"
    return f"...{k[-4:]}"


def is_quota_exhausted_text(text: str | None) -> bool:
    """
    功能：判断文本是否为额度已穿（非瞬时 RPM）。

    业务含义：命中则开池必须拒绝。
    """
    low = (text or "").lower()
    if not low:
        return False
    if "使用上限" in (text or ""):
        return True
    if "1310" in low:
        return True
    if "quota exhausted" in low or ("quota" in low and "exceed" in low):
        return True
    if "每周" in (text or "") and "上限" in (text or ""):
        return True
    if "每月" in (text or "") and "上限" in (text or ""):
        return True
    return False


def probe_llm_quota(*, timeout_sec: float = 12.0) -> dict[str, Any]:
    """
    功能：对 Key 池做最小 chat 探针。

    业务含义：任一把主路径 Key 返回额度上限 → ok=False。
    返回：{ok, detail, probed, exhausted_fps[]}；勿含完整 Key。
    """
    load_adapter_dotenv(force=True)
    if not cfm_gap_pool_quota_probe():
        return {"ok": True, "skipped": True, "detail": "QUOTA_PROBE=0"}
    keys = llm_api_key_pool()
    if not keys:
        return {"ok": False, "detail": "无可用 LLM Key", "probed": 0, "exhausted_fps": []}
    llm = llm_env_config()
    base = str(llm.get("base_url") or os_environ_base()).rstrip("/")
    model = str(llm.get("model") or "glm-4-flash")
    exhausted: list[str] = []
    last_err = ""
    any_ok = False
    for key in keys:
        fp = key_fingerprint(key)
        try:
            body = {
                "model": model,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 1,
            }
            req = urllib.request.Request(
                f"{base}/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:  # noqa: S310
                raw = resp.read(2048).decode("utf-8", errors="ignore")
            if is_quota_exhausted_text(raw):
                exhausted.append(fp)
            else:
                any_ok = True
        except urllib.error.HTTPError as exc:
            try:
                err_body = exc.read(2048).decode("utf-8", errors="ignore")
            except Exception:  # noqa: BLE001
                err_body = str(exc)
            last_err = err_body[:400]
            if is_quota_exhausted_text(err_body) or is_quota_exhausted_text(str(exc)):
                exhausted.append(fp)
            elif exc.code in {401, 403}:
                last_err = f"HTTP {exc.code} key={fp}"
            else:
                # 瞬时 429 且无上限文案：记 note，不直接判穿
                if exc.code == 429 and not is_quota_exhausted_text(err_body):
                    last_err = f"RPM/429 key={fp}"
                else:
                    last_err = f"HTTP {exc.code}: {err_body[:200]}"
        except Exception as exc:  # noqa: BLE001
            last_err = f"{type(exc).__name__}: {exc}"[:240]
    if exhausted and not any_ok:
        return {
            "ok": False,
            "detail": f"额度已穿（指纹 {exhausted}）",
            "probed": len(keys),
            "exhausted_fps": exhausted,
        }
    if exhausted and any_ok:
        return {
            "ok": True,
            "detail": f"部分 Key 额度穿但仍有可用；exhausted={exhausted}",
            "probed": len(keys),
            "exhausted_fps": exhausted,
            "note": last_err,
        }
    if not any_ok:
        return {
            "ok": False,
            "detail": f"探针失败且无成功响应: {last_err or 'unknown'}",
            "probed": len(keys),
            "exhausted_fps": [],
        }
    return {"ok": True, "detail": "探针通过", "probed": len(keys), "exhausted_fps": []}


def os_environ_base() -> str:
    import os

    return (
        os.environ.get("ARW_BROWSER_EXPLORE_LLM_BASE_URL")
        or os.environ.get("OPENAI_BASE_URL")
        or "https://open.bigmodel.cn/api/paas/v4"
    )


def recent_quota_circuit(*, leaf_dir: str | Path | None = None) -> dict[str, Any]:
    """
    功能：扫描近期 worker 日志，上限类命中率超阈则熔断。

    业务含义：H5c；防探针偶发通过但额度已枯。
    """
    lookback = cfm_gap_pool_quota_lookback_jobs()
    ratio_th = cfm_gap_pool_quota_fail_ratio()
    jdir = jobs_dir()
    leaf_s = str(leaf_dir or "")
    jobs: list[Path] = sorted(jdir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    picked: list[Path] = []
    for jp in jobs:
        if len(picked) >= lookback:
            break
        if leaf_s:
            try:
                doc = json.loads(jp.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if leaf_s not in str(doc.get("leaf_dir") or ""):
                continue
        picked.append(jp)
    if not picked:
        return {"ok": True, "hit": 0, "n": 0, "ratio": 0.0, "detail": "无近期 Job"}
    hit = 0
    for jp in picked:
        logp = jp.with_suffix(".worker.log")
        text = ""
        if logp.is_file():
            try:
                text = logp.read_text(encoding="utf-8", errors="ignore")[-8000:]
            except OSError:
                text = ""
        if is_quota_exhausted_text(text) or any(m in text for m in ("ModelRateLimitError", "status_code: 429")):
            # 熔断只对「上限」计硬失败；纯 RPM 也计入可选——方案要求上限类
            if is_quota_exhausted_text(text):
                hit += 1
    ratio = hit / max(1, len(picked))
    # 仅「严格超过」阈值才熔断（4/8==0.5 且 thr=0.5 不熔断；探针仍可能有可用 Key）
    ok = ratio <= ratio_th
    return {
        "ok": ok,
        "hit": hit,
        "n": len(picked),
        "ratio": ratio,
        "detail": f"上限命中 {hit}/{len(picked)} ratio={ratio:.2f} thr={ratio_th}",
    }
