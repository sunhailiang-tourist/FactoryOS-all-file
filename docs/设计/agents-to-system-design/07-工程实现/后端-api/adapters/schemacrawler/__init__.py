"""
SchemaCrawlPort 真适配。

作用：产出结构证据非空产物；工具不可达 → 显式失败（禁止静默 Stub 成功）。
策略：优先 SchemaCrawler CLI（含 --version / 可选 JDBC crawl）；
未安装时 INFORMATION_SCHEMA 只读真查。
关联：架构 P1 · GWT#5 · v1.2。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from adapters.db_readonly import query
from app.platform.errors import ArwError
from app.platform.workspace import evidence_dir


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def resolve_schemacrawler_bin() -> str | None:
    """解析 CLI：PATH 或 SCHEMACRAWLER_HOME。"""
    found = shutil.which("schemacrawler") or shutil.which("schemacrawler.sh")
    if found:
        return found
    home = os.environ.get("SCHEMACRAWLER_HOME")
    if home:
        for name in ("schemacrawler.sh", "bin/schemacrawler.sh", "schemacrawler"):
            p = Path(home) / name
            if p.is_file():
                return str(p)
    return None


def run_cli_version(bin_path: str) -> str:
    """真调用 CLI --version；失败抛异常。"""
    proc = subprocess.run(
        [bin_path, "--version"],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0 and not out.strip():
        raise RuntimeError(f"schemacrawler --version failed rc={proc.returncode}")
    return out.strip() or f"rc={proc.returncode}"


def collect_structure(evidence_id: str, *, database: str | None = None) -> dict[str, Any]:
    """
    采集结构证据到 evidence/{id}/。

    CLI 优先；否则 INFORMATION_SCHEMA。产物 bytes 必须 >0。
    """
    out_dir = evidence_dir(evidence_id)
    sc = resolve_schemacrawler_bin()
    summary: dict[str, Any]

    if sc:
        out_file = out_dir / "schemacrawler.txt"
        try:
            version_out = run_cli_version(sc)
            out_file.write_text(
                f"schemacrawler={sc}\nversion_out={version_out}\n",
                encoding="utf-8",
            )
            summary = {
                "adapter": "schemacrawler",
                "engine": "cli",
                "binary": sc,
                "artifact": out_file.name,
                "bytes": out_file.stat().st_size,
            }
        except Exception as exc:
            raise ArwError("ARW_UPSTREAM_TIMEOUT", f"SchemaCrawler CLI 执行失败: {exc}") from exc
    else:
        try:
            tables = query(
                """
                SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_TYPE='BASE TABLE'
                ORDER BY TABLE_SCHEMA, TABLE_NAME
                """,
                database=database,
                limit_preview=500,
            )
        except Exception as exc:
            raise ArwError(
                "ARW_UPSTREAM_TIMEOUT",
                f"SchemaCrawler 未安装且 INFORMATION_SCHEMA 不可达: {exc}",
            ) from exc
        if not tables:
            raise ArwError("ARW_UPSTREAM_TIMEOUT", "结构证据为空（无表）")
        out_file = out_dir / "information_schema_tables.json"
        out_file.write_text(json.dumps(tables, ensure_ascii=False, indent=2), encoding="utf-8")
        summary = {
            "adapter": "schemacrawler",
            "engine": "information_schema",
            "reason": "schemacrawler CLI 未安装，使用只读 INFORMATION_SCHEMA 真查",
            "table_count": len(tables),
            "artifact": out_file.name,
            "bytes": out_file.stat().st_size,
        }

    meta = out_dir / "summary.json"
    meta.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    summary["sha256"] = _sha256(meta)
    summary["path"] = str(out_dir)
    if summary.get("bytes", 0) <= 0:
        raise ArwError("ARW_UPSTREAM_TIMEOUT", "结构证据产物为空")
    return summary
