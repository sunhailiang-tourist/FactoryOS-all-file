"""
本地连接默认值（从资料根 .env 读取）。

作用：新建项目表单预填 Web/SQL；不明文写进前端源码。
业务关联：平台通用初始化；具体环境值只来自 .env / 项目侧。
上游：GET /api/v1/meta/connection-defaults。下游：.env 文件。
关联文档：00-开工入口/环境与软件依赖-复建手册.md。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

# .../agents-to-system-design/.env
_ENV_PATH = Path(__file__).resolve().parents[4] / ".env"


def _parse_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip("'").strip('"')
    return out


def load_connection_defaults() -> dict[str, Any]:
    """
    加载本地默认连接（供新建项目预填）。

    功能：解析资料根 .env 的 Web/SQL / 项目显示名。
    业务含义：有配置则带入，无则空字段——平台不内置任何厂商试金石。
    返回：含 web_* / sql_*；缺文件或未配置时对应字段为空。
    """
    e = _parse_env(_ENV_PATH)
    url = (e.get("SQL_SERVER_DB_URL") or "").strip()
    host, port = "", 1433
    if url and "://" not in url and ":" in url:
        h, p = url.rsplit(":", 1)
        host = h.strip()
        try:
            port = int(p.strip())
        except ValueError:
            port = 1433
    elif url and "://" in url:
        from urllib.parse import urlparse

        u = urlparse(url)
        host = u.hostname or host
        port = u.port or port

    sql_db = (
        e.get("SQL_SERVER_DB_NAME") or e.get("MYSQL_DATABASE") or ""
    ).strip()

    return {
        "source": str(_ENV_PATH) if _ENV_PATH.is_file() else None,
        "name": (
            e.get("PROJECT_NAME") or e.get("DEFAULT_PROJECT_NAME") or ""
        ).strip(),
        "system_label": (
            e.get("SYSTEM_LABEL") or e.get("DEFAULT_SYSTEM_LABEL") or ""
        ).strip(),
        "web_url": (e.get("web_url") or e.get("WEB_URL") or "").strip(),
        "web_user": (e.get("web_user") or e.get("WEB_USER") or "").strip(),
        "web_password": (e.get("web_password") or e.get("WEB_PASSWORD") or "").strip(),
        "sql_host": host,
        "sql_port": port,
        "sql_user": (e.get("SQL_SERVER_DB_USER") or "").strip(),
        "sql_password": (e.get("SQL_SERVER_DB_PWD") or "").strip(),
        "sql_database": sql_db,
    }
