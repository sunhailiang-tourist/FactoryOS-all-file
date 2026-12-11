# -*- coding: utf-8 -*-
"""
GitHub Token 工作区配置。

作用：读写 meta/github_local.json；供查找/爬取打通 rate limit。
业务关联：侧栏「GitHub 配置」；项目 connect.env 可覆盖。
上游：settings API · prior_github_adapter · prior_agent_search。
下游：GitHub REST。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.platform.sqlite_meta import workspace_meta_dir


def github_local_path() -> Path:
    """配置文件：工作区 meta/github_local.json。"""
    d = workspace_meta_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d / "github_local.json"


def default_github_local() -> dict[str, Any]:
    return {
        "token": "",
        "note": "",
        "updated_at": "",
    }


def load_github_local() -> dict[str, Any]:
    """功能：读完整配置（含明文 token，仅服务端内用）。"""
    base = default_github_local()
    path = github_local_path()
    if not path.is_file():
        return base
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return base
    if not isinstance(raw, dict):
        return base
    out = dict(base)
    out["token"] = str(raw.get("token") or "").strip()
    out["note"] = str(raw.get("note") or "").strip()
    out["updated_at"] = str(raw.get("updated_at") or "").strip()
    return out


def _mask_token(token: str) -> str:
    t = (token or "").strip()
    if not t:
        return ""
    if len(t) <= 8:
        return "*" * len(t)
    return f"{t[:4]}…{t[-4:]}"


def load_github_public() -> dict[str, Any]:
    """功能：给前端的脱敏视图（不回传完整 token）。"""
    cfg = load_github_local()
    token = str(cfg.get("token") or "")
    return {
        "configured": bool(token),
        "token_masked": _mask_token(token),
        "note": str(cfg.get("note") or ""),
        "updated_at": str(cfg.get("updated_at") or ""),
        "guide": {
            "steps": [
                "打开 https://github.com/settings/tokens",
                "生成 Personal access token（classic 勾选 public_repo；或 fine-grained 只读公开仓）",
                "将 token 粘贴到本页并保存",
                "回到先验资料台重新「查找资料 / 爬取数据」",
            ],
            "why": "未配置时 GitHub 匿名额度约 60 次/小时，易出现 403 rate limit exceeded。",
            "override": "项目连接配置 connect.env 中的 GITHUB_TOKEN / GH_TOKEN 优先于本页全局配置。",
        },
    }


def save_github_local(payload: dict[str, Any]) -> dict[str, Any]:
    """
    功能：保存 token；空字符串表示「不改动已有 token」。
    传 clear_token=true 才清空。
    """
    from datetime import datetime, timezone

    cur = load_github_local()
    if bool(payload.get("clear_token")):
        cur["token"] = ""
    else:
        incoming = payload.get("token")
        if incoming is not None:
            t = str(incoming).strip()
            # 空 = 保留原值（避免前端脱敏回写把 token 清空）
            if t:
                cur["token"] = t
    if "note" in payload:
        cur["note"] = str(payload.get("note") or "").strip()
    cur["updated_at"] = (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    )
    path = github_local_path()
    path.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return load_github_public()


def clear_github_token() -> dict[str, Any]:
    return save_github_local({"clear_token": True})


def resolve_github_token(*, project_id: str | None = None) -> str | None:
    """
    功能：解析可用 GitHub Token。
    优先级：项目 connect.env → 工作区 github_local → 环境变量 GITHUB_TOKEN/GH_TOKEN。
    """
    if project_id:
        try:
            from app.features.projects import prior_connect

            env = prior_connect.load_connect_env(project_id) or {}
            t = str(env.get("GITHUB_TOKEN") or env.get("GH_TOKEN") or "").strip()
            if t:
                return t
        except Exception:  # noqa: BLE001
            pass
    cfg = load_github_local()
    t = str(cfg.get("token") or "").strip()
    if t:
        return t
    env_t = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    return env_t or None


def probe_github_token(*, project_id: str | None = None) -> dict[str, Any]:
    """功能：探测 token / 匿名额度（GET /rate_limit）。"""
    token = resolve_github_token(project_id=project_id)
    headers = {
        "User-Agent": "FactoryOS-ARW-GitHubConfig/1.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        req = Request("https://api.github.com/rate_limit", headers=headers, method="GET")
        with urlopen(req, timeout=15) as resp:  # noqa: S310
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")[:300]
        except Exception:  # noqa: BLE001
            pass
        return {
            "ok": False,
            "configured": bool(token),
            "error": f"HTTP {exc.code}",
            "detail": body or str(exc),
        }
    except URLError as exc:
        return {
            "ok": False,
            "configured": bool(token),
            "error": "network_error",
            "detail": str(exc.reason if hasattr(exc, "reason") else exc)[:300],
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "configured": bool(token),
            "error": type(exc).__name__,
            "detail": str(exc)[:300],
        }

    core = ((data.get("resources") or {}).get("core") or {}) if isinstance(data, dict) else {}
    remaining = core.get("remaining")
    limit = core.get("limit")
    reset = core.get("reset")
    return {
        "ok": True,
        "configured": bool(token),
        "token_masked": _mask_token(token or ""),
        "core_remaining": remaining,
        "core_limit": limit,
        "core_reset": reset,
        "detail": (
            f"核心 API 剩余 {remaining}/{limit}"
            + ("（已配置 Token）" if token else "（匿名）")
        ),
    }
