"""
本地 REA 配置。

作用：读写工作区 meta/rea_local.json；自动发现本机 rea/Chrome/CDP 并回填。
业务关联：设置页「本地 REA」· 逆向无录包时受控取证。
上游：settings API · capture_form_scenario。下游：subprocess / doctor。
关联文档：架构落地-优化步骤-本地REA受控取证接入逆向.md。
"""

from __future__ import annotations

import json
import os
import signal
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any

from app.platform.sqlite_meta import workspace_meta_dir

# 金蝶登录默认选择器（可在配置页覆写）
_DEFAULT_SELECTORS = {
    # 金蝶云星空登录页：#user / #password / #btnLogin；勿把 input[type=text] 放第一（会命中数据中心）
    "user_selector": "#user, #loginUser, input[placeholder*='用户'], input[name='user'], input[type='text']",
    "password_selector": "#password, #loginPwd, input[placeholder*='密码'], input[type='password']",
    "login_button_selector": "#btnLogin, button.btnlogin, button[type='submit'], .login-btn, input[type='submit']",
}

_CHROME_CANDIDATES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
)

_INSTALL_HINT = (
    "本机未找到 rea。请安装后重试：npm install -g rea-agents"
    "（或保证 npx 可用，平台会自动用 npx -y rea-agents 拉起）。"
)


def rea_local_path() -> Path:
    """配置文件路径：工作区 meta/rea_local.json。"""
    d = workspace_meta_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d / "rea_local.json"


def default_rea_local() -> dict[str, Any]:
    """默认配置（空路径 = 自动发现）。"""
    return {
        "rea_bin": "",
        "chrome_executable": "",
        "cdp_endpoint": "",
        "scenario_enabled": True,
        "prefer_connect": True,
        "user_selector": _DEFAULT_SELECTORS["user_selector"],
        "password_selector": _DEFAULT_SELECTORS["password_selector"],
        "login_button_selector": _DEFAULT_SELECTORS["login_button_selector"],
    }


def load_rea_local() -> dict[str, Any]:
    """
    读本地 REA 配置。

    功能：合并文件与默认值。
    业务含义：界面与取证共用同一份配置。
    """
    base = default_rea_local()
    path = rea_local_path()
    if not path.is_file():
        return base
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return base
    if not isinstance(raw, dict):
        return base
    out = dict(base)
    for key in base:
        if key in raw:
            out[key] = raw[key]
    out["scenario_enabled"] = bool(out.get("scenario_enabled", True))
    out["prefer_connect"] = bool(out.get("prefer_connect", True))
    for key in (
        "rea_bin",
        "chrome_executable",
        "cdp_endpoint",
        "user_selector",
        "password_selector",
        "login_button_selector",
    ):
        out[key] = str(out.get(key) or "").strip()
    return out


def save_rea_local(payload: dict[str, Any]) -> dict[str, Any]:
    """
    写本地 REA 配置。

    功能：校验字段后落盘。
    业务含义：配置优先；空字段下次仍会自动发现。
    """
    cur = load_rea_local()
    for key in cur:
        if key in payload:
            cur[key] = payload[key]
    cur["scenario_enabled"] = bool(cur.get("scenario_enabled", True))
    cur["prefer_connect"] = bool(cur.get("prefer_connect", True))
    for key in (
        "rea_bin",
        "chrome_executable",
        "cdp_endpoint",
        "user_selector",
        "password_selector",
        "login_button_selector",
    ):
        cur[key] = str(cur.get(key) or "").strip()
    path = rea_local_path()
    path.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return cur


def _npm_global_rea() -> str | None:
    """npm 全局 bin 下的 rea。"""
    for which_cmd in ("npm",):
        npm = shutil.which(which_cmd)
        if not npm:
            continue
        try:
            proc = subprocess.run(
                [npm, "bin", "-g"],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            root = (proc.stdout or "").strip().splitlines()
            if not root:
                continue
            cand = Path(root[0]) / "rea"
            if cand.is_file():
                return str(cand.resolve())
        except (OSError, subprocess.TimeoutExpired):
            continue
    return None


def _ensure_npx_rea_shim() -> str | None:
    """
    没有常驻 rea 时，写工作区 shim：npx -y rea-agents@latest。

    业务含义：本机有 npx 即可用。缓存落到工作区，避开 Cursor sandbox
    临时目录 ENOTEMPTY 导致的假失败。
    """
    npx = shutil.which("npx")
    if not npx:
        return None
    bin_dir = workspace_meta_dir() / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = workspace_meta_dir() / "npm-cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    shim = bin_dir / "rea"
    # 固定缓存 + 禁用 audit，减少 rename 冲突
    body = (
        "#!/bin/sh\n"
        f'export NPM_CONFIG_CACHE="{cache_dir}"\n'
        "export npm_config_yes=true\n"
        f'exec "{npx}" --yes --cache "{cache_dir}" rea-agents@latest "$@"\n'
    )
    try:
        if not shim.is_file() or shim.read_text(encoding="utf-8") != body:
            shim.write_text(body, encoding="utf-8")
            shim.chmod(0o755)
        return str(shim.resolve())
    except OSError:
        return None


def discover_chrome() -> str | None:
    """本机 Chrome/Chromium 绝对路径。"""
    for path in _CHROME_CANDIDATES:
        p = Path(path)
        if p.is_file():
            return str(p)
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _local_http_open(url: str, *, timeout: float):
    """
    访问本机 CDP HTTP，强制不走系统代理。

    业务含义：开发机常挂 Cursor/SOCKS 代理；本机 9222 走代理会误判不可达或秒失败。
    """
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(url, timeout=timeout)


def discover_cdp_endpoint() -> str:
    """
    默认 CDP 地址；能通则返回，不能通也返回推荐值（开单时再探）。

    业务含义：调试 Chrome 常用 9222，界面直接填上。
    """
    default = "http://127.0.0.1:9222"
    try:
        with _local_http_open(f"{default}/json/version", timeout=0.8) as resp:
            resp.read(64)
        return default
    except Exception:
        return default


def cdp_reachable(endpoint: str) -> bool:
    ep = (endpoint or "").strip().rstrip("/")
    if not ep:
        return False
    try:
        with _local_http_open(f"{ep}/json/version", timeout=1.2) as resp:
            resp.read(64)
        return True
    except Exception:
        return False


def _cdp_port(endpoint: str) -> int:
    from urllib.parse import urlparse

    parsed = urlparse((endpoint or "").strip() or "http://127.0.0.1:9222")
    if parsed.port:
        return int(parsed.port)
    return 9222


def _pgrep_pids(*patterns: str) -> list[int]:
    """按命令行片段找 PID（仅匹配调试实例相关模式）。"""
    found: list[int] = []
    for pat in patterns:
        if not (pat or "").strip():
            continue
        try:
            out = subprocess.check_output(  # noqa: S603
                ["pgrep", "-f", pat],
                text=True,
                stderr=subprocess.DEVNULL,
            )
        except (subprocess.CalledProcessError, FileNotFoundError, OSError):
            continue
        for line in out.splitlines():
            line = line.strip()
            if line.isdigit():
                found.append(int(line))
    return found


def _kill_debug_chrome(*, port: int, profile: Path) -> dict[str, Any]:
    """
    杀掉本平台拉起的调试 Chrome（按调试端口 + 独立 profile），不动日常 Chrome。

    业务含义：逆向前先清脏会话，避免已拉起的异常窗口导致取证卡住。
    """
    profile_s = str(Path(profile).expanduser().resolve())
    pids = set(
        _pgrep_pids(
            f"remote-debugging-port={port}",
            profile_s,
            "chrome-cdp-profile",
        )
    )
    if not pids:
        return {"killed": 0, "pids": []}

    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except PermissionError:
            pass
    time.sleep(0.8)
    for pid in list(pids):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            continue
        try:
            os.kill(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    time.sleep(0.4)
    return {"killed": len(pids), "pids": sorted(pids)}


def ensure_debug_chrome(
    *,
    chrome_executable: str,
    cdp_endpoint: str = "http://127.0.0.1:9222",
    start_url: str = "",
    wait_seconds: float = 25.0,
) -> dict[str, Any]:
    """
    每次先杀掉本平台调试 Chrome（若已在），再重新拉起干净会话。

    功能：--remote-debugging-port + 独立 user-data-dir + 等待 /json/version。
    业务含义：点逆向不应沿用异常旧窗口；也不把启动命令甩给用户。
    """
    endpoint = (cdp_endpoint or "http://127.0.0.1:9222").strip()
    chrome = (chrome_executable or "").strip() or (discover_chrome() or "")
    if not chrome or not Path(chrome).expanduser().is_file():
        return {
            "ok": False,
            "launched": False,
            "endpoint": endpoint,
            "reason": "chrome_missing",
            "detail": "本机未找到 Chrome，无法自动启动调试浏览器",
        }

    port = _cdp_port(endpoint)
    profile = workspace_meta_dir() / "chrome-cdp-profile"
    profile.mkdir(parents=True, exist_ok=True)

    # 已拉起则先 kill，再重新拉起，防止脏会话/异常态
    kill_meta = _kill_debug_chrome(port=port, profile=profile)
    dead_deadline = time.time() + 8.0
    while time.time() < dead_deadline and cdp_reachable(endpoint):
        time.sleep(0.3)

    args = [
        str(Path(chrome).expanduser()),
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=TranslateUI",
    ]
    if (start_url or "").strip():
        args.append(start_url.strip())
    else:
        args.append("about:blank")

    try:
        subprocess.Popen(  # noqa: S603
            args,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as exc:
        return {
            "ok": False,
            "launched": False,
            "endpoint": endpoint,
            "reason": "chrome_launch_failed",
            "detail": f"{type(exc).__name__}:{exc}",
            "killed_before": kill_meta.get("killed", 0),
        }

    deadline = time.time() + max(5.0, float(wait_seconds))
    while time.time() < deadline:
        if cdp_reachable(endpoint):
            return {
                "ok": True,
                "launched": True,
                "endpoint": endpoint,
                "reason": "",
                "killed_before": kill_meta.get("killed", 0),
            }
        time.sleep(0.4)
    return {
        "ok": False,
        "launched": True,
        "endpoint": endpoint,
        "reason": "cdp_wait_timeout",
        "detail": f"已重新启动 Chrome，但 {wait_seconds:.0f}s 内 CDP `{endpoint}` 仍不可达",
        "killed_before": kill_meta.get("killed", 0),
    }


def discover_rea_bin() -> tuple[str | None, str]:
    """
    发现 rea 可执行文件。

    返回：(路径, 来源说明)。来源：path|configured_scan|npm|npx_shim|missing
    """
    found = shutil.which("rea")
    if found:
        return found, "path"
    for cand in (
        "/opt/homebrew/bin/rea",
        "/usr/local/bin/rea",
        str(Path.home() / ".local" / "bin" / "rea"),
    ):
        p = Path(cand)
        if p.is_file():
            return str(p.resolve()), "common"
    npm_rea = _npm_global_rea()
    if npm_rea:
        return npm_rea, "npm"
    shim = _ensure_npx_rea_shim()
    if shim:
        return shim, "npx_shim"
    return None, "missing"


def _is_npx_shim_path(path: Path) -> bool:
    """工作区 meta/bin/rea 一类 npx 包装，弱于本机正式安装。"""
    text = str(path).replace("\\", "/")
    return text.endswith("/meta/bin/rea") or "/meta/bin/rea-" in text


def resolve_rea_bin(cfg: dict[str, Any] | None = None) -> str | None:
    """
    解析 rea 可执行文件。

    顺序：配置且存在（非 npx shim）→ PATH/常见路径/npm → 配置的 shim → 新建 shim → None。
    """
    data = cfg if isinstance(cfg, dict) else load_rea_local()
    configured = str(data.get("rea_bin") or "").strip()
    configured_path: Path | None = None
    if configured:
        p = Path(configured).expanduser()
        if p.is_file():
            configured_path = p.resolve()
            if not _is_npx_shim_path(configured_path):
                return str(configured_path)
    found, _src = discover_rea_bin()
    if found:
        return found
    if configured_path is not None:
        return str(configured_path)
    return None


def ensure_rea_local_autodiscover(*, persist: bool = True) -> dict[str, Any]:
    """
    空字段自动发现并回填（可落盘）。

    功能：设置页打开 / 点检测 / 点逆向前调用。
    业务含义：识别到了就填好，不用人抄路径。
    """
    cfg = load_rea_local()
    changed = False
    notes: list[str] = []

    if not str(cfg.get("rea_bin") or "").strip() or not Path(str(cfg.get("rea_bin") or "")).expanduser().is_file():
        rea, src = discover_rea_bin()
        if rea:
            cfg["rea_bin"] = rea
            changed = True
            notes.append(f"已自动填入 rea（来源 {src}）")
        else:
            notes.append(_INSTALL_HINT)

    if not str(cfg.get("chrome_executable") or "").strip() or not Path(
        str(cfg.get("chrome_executable") or "")
    ).expanduser().is_file():
        chrome = discover_chrome()
        if chrome:
            cfg["chrome_executable"] = chrome
            changed = True
            notes.append("已自动填入 Chrome")

    if not str(cfg.get("cdp_endpoint") or "").strip():
        cfg["cdp_endpoint"] = discover_cdp_endpoint()
        changed = True
        notes.append("已自动填入 CDP 默认地址 http://127.0.0.1:9222")

    # 旧默认把 input[type=text] 放首位会命中金蝶「数据中心」框 → no_user_field
    user_sel = str(cfg.get("user_selector") or "").strip()
    if user_sel.startswith("input[type='text']") or user_sel.startswith('input[type="text"]'):
        cfg["user_selector"] = _DEFAULT_SELECTORS["user_selector"]
        cfg["password_selector"] = _DEFAULT_SELECTORS["password_selector"]
        cfg["login_button_selector"] = _DEFAULT_SELECTORS["login_button_selector"]
        changed = True
        notes.append("已升级登录选择器（优先 #user/#password/#btnLogin）")

    if persist and changed:
        cfg = save_rea_local(cfg)
    cfg["_discover_notes"] = notes
    cfg["_rea_found"] = bool(resolve_rea_bin(cfg))
    cfg["_chrome_found"] = bool(str(cfg.get("chrome_executable") or "").strip() and Path(cfg["chrome_executable"]).is_file())
    cfg["_cdp_reachable"] = cdp_reachable(str(cfg.get("cdp_endpoint") or ""))
    cfg["_install_hint"] = "" if cfg["_rea_found"] else _INSTALL_HINT
    return cfg


def install_hint() -> str:
    return _INSTALL_HINT
