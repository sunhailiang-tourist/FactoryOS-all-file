# -*- coding: utf-8 -*-
"""
项目连接配置（.env）· 上传 / 状态 / 读取。

作用：WebAPI 鉴权真源；落盘「项目组/{项目}/连接配置/connect.env」。
业务关联：与系统规则文档/先验库分离；禁止进 library / inbox。
上游：controller · fetch 鉴权分支。
下游：文件系统；connect_auth_fetch。
门禁：HTTP 状态只回掩码；不回显 Secret/Password。

通用键（产品）：BASE_URL · LOGIN_URL/LOGIN_PATHS 或 API_TOKEN ·
LOGIN_BODY（可选）· USERNAME/PASSWORD/APP_ID/APP_SECRET/ACCT_ID/LCID ·
DOC_FETCH/DOC_PATHS。KINGDEE_* 仅为旧文件别名。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.features.projects.prior_paths import resolve_system_label
from app.platform.errors import ArwError
from app.platform.workspace import (
    CONNECT_CONFIG_DIRNAME,
    CONNECT_ENV_FILENAME,
    capability_project_dir,
    connect_config_dir,
)

_SECRET_KEYS = frozenset(
    {
        "KINGDEE_APP_SECRET",
        "KINGDEE_PASSWORD",
        "PASSWORD",
        "SECRET",
        "APP_SECRET",
        "TOKEN",
        "API_KEY",
    }
)
_MAX_BYTES = 64 * 1024


def _project_connect_dir(project_id: str) -> Path:
    label = resolve_system_label(project_id)
    return connect_config_dir(project_name=label)


def connect_env_path(project_id: str) -> Path:
    """功能：项目 connect.env 绝对路径。"""
    return _project_connect_dir(project_id) / CONNECT_ENV_FILENAME


def parse_env_text(text: str) -> dict[str, str]:
    """
    功能：解析 dotenv 文本 → dict（不展开变量、不执行）。
    业务含义：只认 KEY=VALUE；# 注释与空行跳过。
    """
    out: dict[str, str] = {}
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip("'").strip('"')
        if key:
            out[key] = val
    return out


def load_connect_env(project_id: str) -> dict[str, str]:
    """功能：读项目 connect.env；不存在 → {}。"""
    path = connect_env_path(project_id)
    if not path.is_file():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    return parse_env_text(text)


def connect_status(project_id: str) -> dict[str, Any]:
    """
    功能：连接配置探活（无密钥明文）。
    返回：present / base_url / keys_present / path_rel。
    """
    label = resolve_system_label(project_id)
    path = connect_env_path(project_id)
    env = load_connect_env(project_id) if path.is_file() else {}
    keys = sorted(env.keys())
    base = (
        env.get("BASE_URL")
        or env.get("KINGDEE_BASE_URL")
        or env.get("WEB_URL")
        or ""
    ).strip()
    return {
        "enabled": True,
        "present": path.is_file() and bool(env),
        "path_rel": f"项目组/{label}/{CONNECT_CONFIG_DIRNAME}/{CONNECT_ENV_FILENAME}",
        "base_url": base or None,
        "keys_present": keys,
        "has_password": any(k.upper().endswith("PASSWORD") or k in _SECRET_KEYS for k in keys),
        "has_app_secret": any("SECRET" in k.upper() for k in keys),
        "acct_id_set": bool(env.get("KINGDEE_ACCT_ID") or env.get("ACCT_ID")),
        "username_set": bool(env.get("KINGDEE_USERNAME") or env.get("USERNAME")),
        "login_paths_set": bool(
            (env.get("LOGIN_URL") or env.get("AUTH_LOGIN_URL") or "").strip()
            or (env.get("LOGIN_PATHS") or env.get("AUTH_LOGIN_PATHS") or "").strip()
            or (env.get("API_TOKEN") or env.get("BEARER_TOKEN") or env.get("TOKEN") or "").strip()
        ),
    }


def upload_connect_env(
    project_id: str,
    *,
    content: bytes,
    actor_id: str,
    filename: str | None = None,
) -> dict[str, Any]:
    """
    功能：上传/覆盖 connect.env。
    业务含义：仅允许 .env / 无扩展名文本；写入连接配置目录。
    """
    _ = actor_id
    name = (filename or CONNECT_ENV_FILENAME).strip().lower()
    if name not in {CONNECT_ENV_FILENAME, ".env", "env", "connect.env"}:
        if not (name.endswith(".env") or name == "env"):
            raise ArwError("ARW_VALIDATION_ERROR", "仅允许上传 .env / connect.env")
    if not content:
        raise ArwError("ARW_VALIDATION_ERROR", "空文件")
    if len(content) > _MAX_BYTES:
        raise ArwError("ARW_VALIDATION_ERROR", f"连接配置超过 {_MAX_BYTES} 字节")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ArwError("ARW_VALIDATION_ERROR", "须为 UTF-8 文本") from exc
    env = parse_env_text(text)
    if not env:
        raise ArwError("ARW_VALIDATION_ERROR", "未解析到任何 KEY=VALUE")
    # 通用契约：BASE_URL；厂商别名（如 KINGDEE_BASE_URL）仅兼容旧 .env
    base = env.get("BASE_URL") or env.get("KINGDEE_BASE_URL") or env.get("WEB_URL") or ""
    if not base.startswith("http"):
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "须包含 BASE_URL（http/https）",
        )

    d = _project_connect_dir(project_id)
    d.mkdir(parents=True, exist_ok=True)
    # 目录内 gitignore，降低误提交风险
    gi = d / ".gitignore"
    if not gi.is_file():
        gi.write_text(
            "*\n!.gitignore\n!README.md\n!connect.env.example\n",
            encoding="utf-8",
        )
    path = d / CONNECT_ENV_FILENAME
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    st = connect_status(project_id)
    st["ok"] = True
    st["message"] = "连接配置已保存"
    return st


def delete_connect_env(project_id: str, *, actor_id: str) -> dict[str, Any]:
    """功能：删除项目 connect.env。"""
    _ = actor_id
    path = connect_env_path(project_id)
    if path.is_file():
        path.unlink()
    return connect_status(project_id)


def needs_connect_auth(url: str, env: dict[str, str] | None = None) -> bool:
    """
    功能：判断目标 URL 是否应走连接配置鉴权。
    业务含义：命中 BASE_URL（及兼容别名）同 host，或本机/私网地址。
    """
    env = env or {}
    base = (env.get("BASE_URL") or env.get("KINGDEE_BASE_URL") or "").strip()
    try:
        u = urlparse(url)
    except Exception:  # noqa: BLE001
        return False
    host = (u.hostname or "").lower()
    if not host:
        return False
    if base:
        try:
            bh = (urlparse(base).hostname or "").lower()
        except Exception:  # noqa: BLE001
            bh = ""
        if bh and (host == bh or host.endswith("." + bh)):
            return True
    # 私网 / 本机
    if host in {"localhost", "127.0.0.1"} or host.endswith(".local"):
        return True
    if re.match(r"^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[0-1])\.)", host):
        return True
    return False


def ensure_project_has_connect_scaffold(project_id: str) -> Path:
    """确保项目根与连接配置目录存在。"""
    label = resolve_system_label(project_id)
    capability_project_dir(project_name=label)
    return connect_config_dir(project_name=label)
