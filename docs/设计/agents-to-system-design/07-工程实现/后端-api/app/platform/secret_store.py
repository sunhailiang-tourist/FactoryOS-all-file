"""
本地 Secret 仓（V1）。

作用：账密只落工作区 secrets/，Meta 仅存 secret_ref；API 永不回传明文。
业务关联：项目双凭证 · 产品设计-V1。
上游：projects.service。下游：probe adapters。
关联文档：产品设计-V1-项目地图HITL.md。
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from app.platform.sqlite_meta import workspace_meta_dir


def _secrets_dir() -> Path:
    d = workspace_meta_dir().parent / "secrets"
    d.mkdir(parents=True, exist_ok=True)
    return d


def put_secret(kind: str, payload: dict[str, Any]) -> str:
    """
    写入密钥并返回 ref。

    功能：持久化 Web/SQL 凭证。
    业务含义：项目初始化时锁定目标，不明文进 Meta。
    上游：create_project。下游：get_secret / probe。
    参数：kind=web|sql；payload 含连接字段。
    返回：secret_ref（如 sec_xxxx）。
    """
    ref = f"sec_{uuid.uuid4().hex[:16]}"
    path = _secrets_dir() / f"{ref}.json"
    path.write_text(
        json.dumps({"kind": kind, **payload}, ensure_ascii=False),
        encoding="utf-8",
    )
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return ref


def get_secret(ref: str) -> dict[str, Any]:
    """
    按 ref 读取密钥。

    功能：供探测/只读查询使用。
    上游：probe / reverse。下游：文件系统。
    """
    path = _secrets_dir() / f"{ref}.json"
    if not path.is_file():
        raise FileNotFoundError(f"secret 不存在: {ref}")
    return json.loads(path.read_text(encoding="utf-8"))
