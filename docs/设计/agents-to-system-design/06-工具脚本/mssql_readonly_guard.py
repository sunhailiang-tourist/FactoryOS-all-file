#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
作用：SQL Server 只读铁律访问入口（可行性 A+B+C）。
业务关联：.env 实际为 host:port + sa（非 MySQL）；抽结构/样例禁止写。
上游：本目录 .env（SQL_SERVER_DB_URL / USER / PWD）。
下游：库清单、表抽样、对照样例导出。
关联文档：../REDLINE-MYSQL-READONLY.md（只读原则同左，引擎为 MSSQL）

铁律：
1. 仅允许单条读语句（SELECT / WITH）
2. 拒绝写关键字、多语句、EXEC/sp_、OPENROWSET 等
3. 连接后尝试 SET TRANSACTION ISOLATION LEVEL READ COMMITTED + 应用层禁写
4. 本模块为 MSSQL 唯一入口
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Optional

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"

_STRING_RE = re.compile(
    r"('([^'\\]|\\.)*'|\"([^\"\\]|\\.)*\"|N'([^'\\]|\\.)*')",
    re.DOTALL,
)
_LINE_COMMENT_RE = re.compile(r"--.*?$|/\*.*?\*/", re.MULTILINE | re.DOTALL)
_MULTI_STMT_RE = re.compile(r";\s*\S")
_ALLOWED_HEAD = re.compile(r"^\s*(WITH|SELECT)\b", re.IGNORECASE)

_FORBIDDEN = re.compile(
    r"\b("
    r"INSERT|UPDATE|DELETE|MERGE|UPSERT|TRUNCATE|"
    r"ALTER|DROP|CREATE|RENAME|"
    r"GRANT|REVOKE|DENY|"
    r"EXEC|EXECUTE|sp_|xp_|"
    r"OPENROWSET|OPENDATASOURCE|OPENQUERY|BULK\s+INSERT|"
    r"BACKUP|RESTORE|DBCC|"
    r"BEGIN\s+TRAN|COMMIT|ROLLBACK|SAVE\s+TRAN|"
    r"INTO\s+OUTFILE|WRITETEXT|UPDATETEXT|"
    r"WAITFOR\s+DELAY|SHUTDOWN"
    r")\b",
    re.IGNORECASE,
)
_LOCKING_READ = re.compile(
    r"\bWITH\s*\(\s*UPDLOCK|\bWITH\s*\(\s*XLOCK|\bUPDLOCK\b|\bXLOCK\b",
    re.IGNORECASE,
)
# SELECT INTO #tmp / new table
_SELECT_INTO = re.compile(r"\bINTO\s+#|\bINTO\s+\[|\bINTO\s+[A-Za-z_]", re.IGNORECASE)


class ReadOnlyViolation(RuntimeError):
    """违反只读铁律。"""


@dataclass
class MssqlConfig:
    """SQL Server 连接配置。"""

    host: str
    port: int
    user: str
    password: str
    database: str = "master"


def load_dotenv(path: Path = ENV_PATH) -> dict[str, str]:
    """读取 .env；不打印密钥。"""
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


def resolve_config(env: Optional[dict[str, str]] = None) -> MssqlConfig:
    """解析 host:port 或完整 URL。"""
    e = {**load_dotenv(), **(env or {})}
    url = (e.get("SQL_SERVER_DB_URL") or "").strip()
    user = (e.get("SQL_SERVER_DB_USER") or "").strip()
    pwd = (e.get("SQL_SERVER_DB_PWD") or "").strip()
    database = (e.get("SQL_SERVER_DB_NAME") or e.get("MYSQL_DATABASE") or "master").strip()

    if not url or not user:
        raise ReadOnlyViolation("缺少 SQL_SERVER_DB_URL / SQL_SERVER_DB_USER")

    # 形式: host:port 或 mssql://user:pass@host:port/db
    if "://" in url:
        from urllib.parse import unquote, urlparse

        u = urlparse(url)
        host = u.hostname or ""
        port = u.port or 1433
        if u.username:
            user = unquote(u.username)
        if u.password:
            pwd = unquote(u.password)
        if u.path and u.path.strip("/"):
            database = u.path.strip("/")
    else:
        # host:port
        if ":" in url:
            host, port_s = url.rsplit(":", 1)
            port = int(port_s.strip())
        else:
            host, port = url, 1433
        host = host.strip()

    return MssqlConfig(host=host, port=port, user=user, password=pwd, database=database)


def normalize_sql(sql: str) -> str:
    no_comment = _LINE_COMMENT_RE.sub(" ", sql)
    return _STRING_RE.sub("''", no_comment)


def assert_readonly_sql(sql: str) -> str:
    """铁律校验；仅 SELECT/WITH。"""
    if not sql or not str(sql).strip():
        raise ReadOnlyViolation("空 SQL")
    text = str(sql).strip()
    if text.endswith(";"):
        text = text[:-1].rstrip()
    norm = normalize_sql(text)
    if _MULTI_STMT_RE.search(norm):
        raise ReadOnlyViolation("禁止多语句")
    if not _ALLOWED_HEAD.match(norm):
        raise ReadOnlyViolation("仅允许 WITH/SELECT 开头（元数据也用 SELECT INFORMATION_SCHEMA）")
    if _FORBIDDEN.search(norm):
        raise ReadOnlyViolation(f"命中禁止关键字: {_FORBIDDEN.search(norm).group(0)}")
    if _LOCKING_READ.search(norm):
        raise ReadOnlyViolation("禁止加锁提示 UPDLOCK/XLOCK")
    # 允许 SELECT ... INTO 以外的 INTO？一律禁 SELECT INTO 写新表
    if re.search(r"\bINTO\b", norm, re.IGNORECASE) and not re.search(
        r"\bINSERT\b", norm, re.IGNORECASE
    ):
        # DISTINCT 无 INTO；真正的 SELECT INTO
        if re.search(r"\)\s*INTO\b|\bSELECT\b.+\bINTO\b", norm, re.IGNORECASE | re.DOTALL):
            raise ReadOnlyViolation("禁止 SELECT INTO")
    return text


def _jsonable(v: Any) -> Any:
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if isinstance(v, bytes):
        return v.hex()
    return v


def connect_readonly(cfg: Optional[MssqlConfig] = None):
    """建立连接；autocommit + 只读纪律。"""
    try:
        import pymssql
    except ImportError as exc:
        raise ReadOnlyViolation("缺少 pymssql，请 pip install pymssql") from exc

    cfg = cfg or resolve_config()
    conn = pymssql.connect(
        server=cfg.host,
        port=cfg.port,
        user=cfg.user,
        password=cfg.password,
        database=cfg.database,
        login_timeout=15,
        timeout=60,
        charset="utf8",
        as_dict=True,
        autocommit=True,
    )
    # 尽力只读会话属性（非所有版本支持 READ ONLY）
    cur = conn.cursor()
    try:
        cur.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
    except Exception:
        pass
    cur.close()
    return conn


def readonly_query(
    sql: str,
    params: Optional[Iterable[Any]] = None,
    *,
    cfg: Optional[MssqlConfig] = None,
    database: Optional[str] = None,
    limit_preview: int = 200,
) -> list[dict[str, Any]]:
    """唯一查询入口。"""
    safe = assert_readonly_sql(sql)
    base = cfg or resolve_config()
    if database:
        base = MssqlConfig(
            host=base.host,
            port=base.port,
            user=base.user,
            password=base.password,
            database=database,
        )
    conn = connect_readonly(base)
    try:
        cur = conn.cursor()
        if params:
            cur.execute(safe, tuple(params))
        else:
            cur.execute(safe)
        rows = cur.fetchall() or []
        out = []
        for r in rows:
            if isinstance(r, dict):
                out.append({k: _jsonable(v) for k, v in r.items()})
            else:
                out.append(r)
        if limit_preview and len(out) > limit_preview:
            return out[:limit_preview]
        return out
    finally:
        conn.close()


def selftest() -> None:
    ok = ["SELECT 1", "WITH x AS (SELECT 1 AS a) SELECT * FROM x"]
    bad = [
        "INSERT INTO t VALUES (1)",
        "UPDATE t SET a=1",
        "DELETE FROM t",
        "EXEC sp_who",
        "SELECT * FROM t; DELETE FROM t",
        "DROP TABLE t",
    ]
    for s in ok:
        assert_readonly_sql(s)
    for s in bad:
        try:
            assert_readonly_sql(s)
        except ReadOnlyViolation:
            continue
        raise AssertionError(f"应拒绝: {s}")
    print("SELFTEST_OK: mssql readonly iron rules passed (offline)")


def main(argv: Optional[list[str]] = None) -> int:
    p = argparse.ArgumentParser(description="SQL Server 只读铁律入口")
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--ping", action="store_true")
    p.add_argument("--sql", type=str)
    p.add_argument("--database", type=str, default=None)
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--json-out", type=str, default=None)
    args = p.parse_args(argv)

    if args.selftest:
        selftest()
        return 0
    if args.ping:
        rows = readonly_query(
            "SELECT @@VERSION AS ver, DB_NAME() AS db, SYSTEM_USER AS sys_user",
            database=args.database,
            limit_preview=1,
        )
        # 脱敏：不打印连接串
        print("PING_OK", json.dumps(rows, ensure_ascii=False)[:500])
        return 0
    if args.sql:
        rows = readonly_query(args.sql, database=args.database, limit_preview=args.limit)
        if args.json_out:
            Path(args.json_out).write_text(
                json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"WROTE {args.json_out} ROWS={len(rows)}")
        else:
            print(f"ROWS={len(rows)}")
            for r in rows[: args.limit]:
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
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        raise SystemExit(1)
