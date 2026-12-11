"""
DbReadonlyPort 适配器。

作用：封装既有 mssql_readonly_guard（不重写铁律）。
关联：架构 P2 · SMART M3 · API-MUST probe。
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Iterable

# 资料根 → 06-工具脚本
_SCRIPTS = Path(__file__).resolve().parents[4] / "06-工具脚本"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from mssql_readonly_guard import (  # noqa: E402
    MssqlConfig,
    ReadOnlyViolation,
    assert_readonly_sql,
    readonly_query,
    resolve_config,
)


def load_config_from_env() -> MssqlConfig:
    """从资料根 .env 解析连接（与手工脚本同源）。"""
    return resolve_config()


def config_from_fields(
    *,
    host: str,
    port: int = 1433,
    user: str,
    password: str,
    database: str = "master",
) -> MssqlConfig:
    """
    由界面字段构造只读配置。

    功能：项目初始化 SQL 通道不依赖本机 .env。
    业务含义：锁定被逆向库连接引用。
    上游：projects.probe。下游：probe_readonly。
    """
    return MssqlConfig(
        host=(host or "").strip(),
        port=int(port or 1433),
        user=(user or "").strip(),
        password=password or "",
        database=(database or "master").strip() or "master",
    )


def probe_readonly(cfg: MssqlConfig | None = None) -> dict[str, Any]:
    """
    只读探测：SELECT 1 测可达；并对 UPDATE/DELETE 做铁律拦截自检。

    返回：{ reachable, latency_ms }；写语句必触发 ReadOnlyViolation（由上层映射码）。
    """
    cfg = cfg or load_config_from_env()
    # 写禁自检（不得真发到库）
    for bad in ("UPDATE t SET x=1", "DELETE FROM t"):
        try:
            assert_readonly_sql(bad)
            raise ReadOnlyViolation("写禁自检未拦截")
        except ReadOnlyViolation:
            pass

    t0 = time.perf_counter()
    rows = readonly_query("SELECT 1 AS ok", cfg=cfg, limit_preview=1)
    latency_ms = int((time.perf_counter() - t0) * 1000)
    if not rows:
        raise ConnectionError("SELECT 1 无结果")
    return {"reachable": True, "latency_ms": latency_ms}


def query(
    sql: str,
    params: Iterable[Any] | None = None,
    *,
    cfg: MssqlConfig | None = None,
    database: str | None = None,
    limit_preview: int = 200,
) -> list[dict[str, Any]]:
    """只读查询入口。"""
    return readonly_query(
        sql,
        params=params,
        cfg=cfg,
        database=database,
        limit_preview=limit_preview,
    )


def assert_write_forbidden(sql: str) -> None:
    """显式写禁校验；命中则抛 ReadOnlyViolation。"""
    assert_readonly_sql(sql)


__all__ = [
    "ReadOnlyViolation",
    "MssqlConfig",
    "load_config_from_env",
    "config_from_fields",
    "probe_readonly",
    "query",
    "assert_write_forbidden",
    "assert_readonly_sql",
]
