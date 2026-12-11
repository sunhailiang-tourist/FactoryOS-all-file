"""
池槽 Chrome 自动拉起。

作用：开池前若槽 CDP 不可达，按 user_data_dir + remote-debugging-port 拉起本机 Chrome。
业务关联：三账号 Worker 池；免运维手工预启。
上游：cfm_gap_pool.evaluate_pool_gates。
下游：本机 Google Chrome / Chromium 进程 · CDP /json/version。
关联文档：browser-use缺口补跑三账号Worker池方案（产品覆盖原「仅预启动」）。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from adapters.browser_use.config import _env_int, _env_truthy
from adapters.browser_use.infra_gate import check_cdp

# cdp_url → Popen（本进程内防重复拉起）
_LAUNCHED: dict[str, subprocess.Popen[Any]] = {}


def cfm_gap_pool_auto_chrome() -> bool:
    """功能：开池时是否自动拉 Chrome。默认开。"""
    return _env_truthy("ARW_BU_CFM_GAP_POOL_AUTO_CHROME", default=True)


def _chrome_bin() -> str | None:
    """功能：解析本机 Chrome/Chromium 可执行路径。"""
    env = (os.environ.get("ARW_BU_CHROME_BIN") or "").strip()
    if env and Path(env).is_file():
        return env
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    if mac.is_file():
        return str(mac)
    mac_c = Path("/Applications/Chromium.app/Contents/MacOS/Chromium")
    if mac_c.is_file():
        return str(mac_c)
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        hit = shutil.which(name)
        if hit:
            return hit
    return None


def port_from_cdp_url(cdp_url: str) -> int | None:
    """
    功能：从 cdp_url 解析调试端口。

    业务含义：须与 Chrome --remote-debugging-port 一致。
    """
    ep = (cdp_url or "").strip()
    if not ep:
        return None
    try:
        u = urlparse(ep if "://" in ep else f"http://{ep}")
    except Exception:  # noqa: BLE001
        return None
    if u.port:
        return int(u.port)
    if (u.scheme or "http").lower() == "https":
        return 443
    return 80 if u.hostname else None


def _cdp_ok(cdp_url: str) -> bool:
    try:
        check_cdp(cdp_url)
        return True
    except Exception:  # noqa: BLE001
        return False


def _wait_cdp(cdp_url: str, *, timeout_sec: float) -> bool:
    deadline = time.time() + max(0.5, timeout_sec)
    while time.time() < deadline:
        if _cdp_ok(cdp_url):
            return True
        time.sleep(0.35)
    return _cdp_ok(cdp_url)


def launch_chrome_for_slot(slot: dict[str, Any]) -> dict[str, Any]:
    """
    功能：为单槽拉起（或复用）调试 Chrome。

    参数：slot 含 cdp_url / user_data_dir。
    返回：{ok, cdp_url, launched, detail}；勿含 password。
    """
    cdp = str(slot.get("cdp_url") or "").strip().rstrip("/")
    udir = str(slot.get("user_data_dir") or "").strip()
    if not cdp or not udir:
        return {"ok": False, "cdp_url": cdp, "launched": False, "detail": "缺 cdp_url/user_data_dir"}
    if _cdp_ok(cdp):
        return {"ok": True, "cdp_url": cdp, "launched": False, "detail": "already_up"}
    proc = _LAUNCHED.get(cdp)
    if proc is not None and proc.poll() is None:
        wait_s = float(_env_int("ARW_BU_CHROME_READY_SEC", 25))
        if _wait_cdp(cdp, timeout_sec=wait_s):
            return {"ok": True, "cdp_url": cdp, "launched": False, "detail": "waited_existing"}
        return {"ok": False, "cdp_url": cdp, "launched": False, "detail": "existing_proc_cdp_timeout"}

    port = port_from_cdp_url(cdp)
    if not port or port < 1:
        return {"ok": False, "cdp_url": cdp, "launched": False, "detail": f"无法解析端口: {cdp}"}
    binary = _chrome_bin()
    if not binary:
        return {"ok": False, "cdp_url": cdp, "launched": False, "detail": "未找到 Chrome 可执行文件"}

    Path(udir).mkdir(parents=True, exist_ok=True)
    cmd = [
        binary,
        f"--remote-debugging-port={port}",
        f"--user-data-dir={udir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-sync",
        "--disable-background-networking",
        "about:blank",
    ]
    try:
        # 独立进程组，API 退出不连带杀浏览器（会话可复用）
        popen_kw: dict[str, Any] = {
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "stdin": subprocess.DEVNULL,
            "start_new_session": True,
        }
        proc = subprocess.Popen(cmd, **popen_kw)  # noqa: S603
    except OSError as exc:
        return {"ok": False, "cdp_url": cdp, "launched": False, "detail": f"Popen失败: {exc}"}
    _LAUNCHED[cdp] = proc
    wait_s = float(_env_int("ARW_BU_CHROME_READY_SEC", 25))
    if _wait_cdp(cdp, timeout_sec=wait_s):
        return {
            "ok": True,
            "cdp_url": cdp,
            "launched": True,
            "detail": f"pid={proc.pid} port={port}",
        }
    return {
        "ok": False,
        "cdp_url": cdp,
        "launched": True,
        "detail": f"已拉起 pid={proc.pid} 但 CDP 超时 {wait_s}s",
    }


def ensure_pool_chromes(slots: list[dict[str, Any]]) -> list[str]:
    """
    功能：按槽确保 CDP 可用；不可达则自动拉起。

    返回：notes 文案列表（供门禁 notes）；失败亦写入 notes，由门禁 H3 汇总。
    """
    if not cfm_gap_pool_auto_chrome():
        return ["AUTO_CHROME=0，跳过自动拉起"]
    notes: list[str] = []
    for s in slots:
        r = launch_chrome_for_slot(s)
        tag = "ok" if r.get("ok") else "fail"
        notes.append(
            f"chrome[{tag}] {r.get('cdp_url')} launched={r.get('launched')} {r.get('detail')}"
        )
    return notes
