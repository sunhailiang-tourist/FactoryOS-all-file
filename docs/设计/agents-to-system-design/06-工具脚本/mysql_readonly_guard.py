#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
作用：MySQL 只读铁律访问入口（可行性 A+B+C）。
业务关联：agents-to-system-design 连库抽结构/样例；禁止任何写操作。
上游：本目录 .env（或环境变量）中的连接信息。
下游：Schema 抽取、对照样例 SELECT、人工只读探查。
关联文档：../FEASIBILITY-ABC-PLAN.md · ../REDLINE-MYSQL-READONLY.md

铁律：
1. 连接后立刻 SET SESSION TRANSACTION READ ONLY
2. 仅允许单条「读」语句（SELECT/WITH/SHOW/DESCRIBE/DESC/EXPLAIN/HELP）
3. 拒绝多语句、写关键字、存储过程调用、LOAD、锁表等
4. 本模块是唯一允许的连库入口；禁止绕过使用裸 mysql CLI 写库
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"

# 去掉注释与字符串字面量后再做关键字检测，降低绕过面
_STRING_RE = re.compile(
    r"('([^'\\]|\\.)*'|\"([^\"\\]|\\.)*\"|`([^`\\]|\\.)*`)",
    re.DOTALL,
)
_LINE_COMMENT_RE = re.compile(r"--.*?$|/\*.*?\*/|#.*?$", re.MULTILINE | re.DOTALL)
_MULTI_STMT_RE = re.compile(r";\s*\S")

_ALLOWED_HEAD = re.compile(
    r"^\s*(WITH|SELECT|SHOW|DESCRIBE|DESC|EXPLAIN|HELP)\b",
    re.IGNORECASE,
)

# 读语句中也不应出现的写/危险片段（规范化文本上匹配）
_FORBIDDEN = re.compile(
    r"\b("
    r"INSERT|UPDATE|DELETE|REPLACE|UPSERT|"
    r"ALTER|DROP|CREATE|TRUNCATE|RENAME|"
    r"GRANT|REVOKE|FLUSH|KILL|"
    r"LOAD\s+DATA|LOAD\s+XML|INTO\s+OUTFILE|INTO\s+DUMPFILE|"
    r"CALL|EXECUTE|PREPARE|DEALLOCATE|"
    r"LOCK\s+TABLES|UNLOCK\s+TABLES|"
    r"START\s+TRANSACTION|BEGIN|COMMIT|ROLLBACK|"
    r"SET\s+GLOBAL|SET\s+PERSIST|SET\s+@@GLOBAL|"
    r"HANDLER|DO\b|BINLOG|CHANGE\s+MASTER|CHANGE\s+REPLICATION|"
    r"INSTALL\s+PLUGIN|UNINSTALL\s+PLUGIN|"
    r"SHUTDOWN|RESET\s+MASTER|RESET\s+SLAVE"
    r")\b",
    re.IGNORECASE,
)

# SELECT ... FOR UPDATE / LOCK IN SHARE MODE 会加锁，可行性阶段一律禁止
_LOCKING_READ = re.compile(
    r"\bFOR\s+UPDATE\b|\bLOCK\s+IN\s+SHARE\s+MODE\b|\bFOR\s+SHARE\b",
    re.IGNORECASE,
)


class ReadOnlyViolation(RuntimeError):
    """违反只读铁律时抛出。"""


@dataclass
class MysqlConfig:
    """MySQL 连接配置（业务含义：目标业务库只读探查）。"""

    host: str
    port: int
    database: str
    user: str
    password: str


def load_dotenv(path: Path = ENV_PATH) -> dict[str, str]:
    """功能：读取 .env 键值；不打印密钥。上游：本地文件。下游：resolve_config。"""
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip("'").strip('"')
    return out


def _parse_mysql_url(url: str) -> Optional[MysqlConfig]:
    """功能：解析 mysql:// 或 mysql+pymysql:// URL。"""
    if not url:
        return None
    # 兼容误用的 sqlserver 风格键却填了 mysql URL
    u = urlparse(url)
    if u.scheme not in ("mysql", "mysql+pymysql", "mariadb"):
        return None
    return MysqlConfig(
        host=u.hostname or "127.0.0.1",
        port=u.port or 3306,
        database=(u.path or "/").lstrip("/") or "",
        user=unquote(u.username or ""),
        password=unquote(u.password or ""),
    )


def resolve_config(env: Optional[dict[str, str]] = None) -> MysqlConfig:
    """功能：从环境变量/.env 解析连接；优先 MYSQL_*，兼容 SQL_SERVER_DB_* 键名。"""
    e = {**load_dotenv(), **(env or {}), **{k: v for k, v in os.environ.items() if v}}

    if e.get("MYSQL_HOST") or e.get("MYSQL_USER"):
        return MysqlConfig(
            host=e.get("MYSQL_HOST", "127.0.0.1"),
            port=int(e.get("MYSQL_PORT", "3306")),
            database=e.get("MYSQL_DATABASE", e.get("MYSQL_DB", "")),
            user=e.get("MYSQL_USER", ""),
            password=e.get("MYSQL_PASSWORD", e.get("MYSQL_PWD", "")),
        )

    url = e.get("SQL_SERVER_DB_URL") or e.get("DATABASE_URL") or e.get("MYSQL_URL") or ""
    parsed = _parse_mysql_url(url)
    if parsed:
        # URL 可被离散用户覆盖
        if e.get("SQL_SERVER_DB_USER"):
            parsed.user = e["SQL_SERVER_DB_USER"]
        if e.get("SQL_SERVER_DB_PWD"):
            parsed.password = e["SQL_SERVER_DB_PWD"]
        return parsed

    raise ReadOnlyViolation(
        "未找到 MySQL 配置。请在 .env 填写 MYSQL_HOST/PORT/DATABASE/USER/PASSWORD，"
        "或 mysql:// URL（可用 SQL_SERVER_DB_URL 键名兼容）。"
    )


def normalize_sql(sql: str) -> str:
    """功能：去掉注释与字面量，便于关键字扫描。"""
    no_comment = _LINE_COMMENT_RE.sub(" ", sql)
    return _STRING_RE.sub("''", no_comment)


def assert_readonly_sql(sql: str) -> str:
    """
    功能：铁律校验单条 SQL；通过则返回 strip 后原文，否则抛 ReadOnlyViolation。
    业务含义：任何写/锁/DDL/多语句一律拒绝。
    """
    if not sql or not str(sql).strip():
        raise ReadOnlyViolation("空 SQL")

    text = str(sql).strip()
    if text.endswith(";"):
        text = text[:-1].rstrip()

    norm = normalize_sql(text)
    if _MULTI_STMT_RE.search(norm):
        raise ReadOnlyViolation("禁止多语句（检测到额外 ';')")

    if not _ALLOWED_HEAD.match(norm):
        raise ReadOnlyViolation(
            "仅允许 WITH/SELECT/SHOW/DESCRIBE/DESC/EXPLAIN/HELP 开头的读语句"
        )

    if _FORBIDDEN.search(norm):
        raise ReadOnlyViolation(f"命中禁止关键字/写操作: {_FORBIDDEN.search(norm).group(0)}")

    if _LOCKING_READ.search(norm):
        raise ReadOnlyViolation("禁止加锁读（FOR UPDATE / FOR SHARE / LOCK IN SHARE MODE）")

    # SELECT INTO 变体
    if re.search(r"\bINTO\s+(OUTFILE|DUMPFILE|@|\w+)", norm, re.IGNORECASE):
        # 允许 SELECT expr INTO @var 也禁，避免会话副作用；可行性不需要
        if re.search(r"\bINTO\b", norm, re.IGNORECASE):
            raise ReadOnlyViolation("禁止 SELECT INTO / INTO OUTFILE")

    return text


def connect_readonly(cfg: Optional[MysqlConfig] = None):
    """
    功能：建立 MySQL 连接并强制会话只读。
    下游：只允许通过 readonly_query 执行。
    """
    try:
        import pymysql
    except ImportError as exc:
        raise ReadOnlyViolation(
            "缺少 pymysql。请执行: pip install pymysql  （仅本机，不必写入业务依赖）"
        ) from exc

    cfg = cfg or resolve_config()
    if not cfg.user or not cfg.database:
        raise ReadOnlyViolation("MYSQL_USER / MYSQL_DATABASE 不能为空")

    conn = pymysql.connect(
        host=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        # 客户端侧关闭多语句
        client_flag=0,
    )
    with conn.cursor() as cur:
        # 服务端会话只读（账号若真有写权限，仍无法在本会话提交写）
        cur.execute("SET SESSION TRANSACTION READ ONLY")
        # 双保险：禁止非安全 updates 的松弛模式被滥用（防御性）
        try:
            cur.execute("SET SESSION sql_safe_updates = 1")
        except Exception:
            pass
    return conn


def readonly_query(
    sql: str,
    params: Optional[Iterable[Any]] = None,
    *,
    cfg: Optional[MysqlConfig] = None,
    limit_preview: int = 100,
) -> list[dict[str, Any]]:
    """
    功能：唯一对外查询入口；先 assert_readonly_sql，再执行。
    参数：sql 只读语句；params 参数绑定；limit_preview 仅影响打印，不影响 SQL。
    返回：dict 行列表。
    """
    safe = assert_readonly_sql(sql)
    conn = connect_readonly(cfg)
    try:
        with conn.cursor() as cur:
            cur.execute(safe, params or ())
            rows = list(cur.fetchall() or [])
            return rows[:limit_preview] if limit_preview and len(rows) > limit_preview else rows
    finally:
        conn.close()


def selftest() -> None:
    """功能：不连库的铁律自检；下游：CI/人工确认脚本有效。"""
    cases_ok = [
        "SELECT 1",
        "SHOW TABLES",
        "DESCRIBE foo",
        "EXPLAIN SELECT * FROM t",
        "WITH x AS (SELECT 1 AS a) SELECT * FROM x",
    ]
    cases_bad = [
        "INSERT INTO t VALUES (1)",
        "UPDATE t SET a=1",
        "DELETE FROM t",
        "DROP TABLE t",
        "SELECT * FROM t; DELETE FROM t",
        "SELECT * FROM t FOR UPDATE",
        "SELECT a INTO OUTFILE '/tmp/x' FROM t",
        "CALL proc()",
        "SET GLOBAL max_connections=100",
    ]
    for s in cases_ok:
        assert_readonly_sql(s)
    for s in cases_bad:
        try:
            assert_readonly_sql(s)
        except ReadOnlyViolation:
            continue
        raise AssertionError(f"应拒绝但未拒绝: {s}")
    print("SELFTEST_OK: readonly iron rules passed (offline)")


def main(argv: Optional[list[str]] = None) -> int:
    """功能：CLI 入口。用法见 --help。"""
    p = argparse.ArgumentParser(description="MySQL 只读铁律查询入口")
    p.add_argument("--selftest", action="store_true", help="离线校验铁律")
    p.add_argument("--ping", action="store_true", help="连接并 SET READ ONLY 后 SELECT 1")
    p.add_argument("--sql", type=str, help="执行一条只读 SQL")
    p.add_argument("--limit", type=int, default=20, help="预览行数上限")
    args = p.parse_args(argv)

    if args.selftest:
        selftest()
        return 0

    if args.ping:
        rows = readonly_query("SELECT 1 AS ok", limit_preview=1)
        print("PING_OK", rows)
        return 0

    if args.sql:
        rows = readonly_query(args.sql, limit_preview=args.limit)
        print(f"ROWS={len(rows)}")
        for r in rows:
            print(r)
        return 0

    p.print_help()
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ReadOnlyViolation as e:
        print(f"READONLY_BLOCKED: {e}", file=sys.stderr)
        raise SystemExit(2)
