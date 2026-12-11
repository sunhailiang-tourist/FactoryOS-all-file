"""
完整 SQL 库表结构导出（独立能力）。

作用：只读 INFORMATION_SCHEMA，落盘项目组/{项目}/完整sql库表结构/；禁止导出行数据。
业务关联：资料仓库「SQL识库 → 完整sql结构」；与 discover / L1 / prior 解耦。
上游：warehouse.controller POST sql-schema/export。
下游：adapters.db_readonly.query · workspace.sql_schema_dir。
门禁：仅 SELECT 系统视图；不改 map_nodes；不触发抓取/预核。
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from adapters import db_readonly
from app.features.projects import service as projects_service
from app.features.projects.prior_paths import resolve_system_label
from app.platform.audit_log import append_event
from app.platform.errors import ArwError
from app.platform.workspace import SQL_SCHEMA_DIRNAME, sql_schema_dir

_TABLES_SQL = """
SELECT
  TABLE_CATALOG,
  TABLE_SCHEMA,
  TABLE_NAME,
  TABLE_TYPE
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE IN (N'BASE TABLE', N'VIEW')
ORDER BY TABLE_SCHEMA, TABLE_NAME
"""

_COLUMNS_SQL = """
SELECT
  TABLE_SCHEMA,
  TABLE_NAME,
  COLUMN_NAME,
  ORDINAL_POSITION,
  COLUMN_DEFAULT,
  IS_NULLABLE,
  DATA_TYPE,
  CHARACTER_MAXIMUM_LENGTH,
  NUMERIC_PRECISION,
  NUMERIC_SCALE
FROM INFORMATION_SCHEMA.COLUMNS
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION
"""

_CONSTRAINTS_SQL = """
SELECT
  tc.TABLE_SCHEMA,
  tc.TABLE_NAME,
  tc.CONSTRAINT_NAME,
  tc.CONSTRAINT_TYPE,
  kcu.COLUMN_NAME,
  kcu.ORDINAL_POSITION
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
LEFT JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
  ON kcu.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA
 AND kcu.CONSTRAINT_NAME = tc.CONSTRAINT_NAME
 AND kcu.TABLE_SCHEMA = tc.TABLE_SCHEMA
 AND kcu.TABLE_NAME = tc.TABLE_NAME
WHERE tc.CONSTRAINT_TYPE IN (N'PRIMARY KEY', N'UNIQUE', N'FOREIGN KEY')
ORDER BY tc.TABLE_SCHEMA, tc.TABLE_NAME, tc.CONSTRAINT_NAME, kcu.ORDINAL_POSITION
"""

# 结构导出允许较大行集（仍禁止业务表 SELECT *）
_LIMIT = 200_000

_ARTIFACT_NAMES = frozenset(
    {"manifest.json", "tables.json", "columns.json", "constraints.json", "README.md"}
)


def _readme_text() -> str:
    return (
        "# 完整sql库表结构\n\n"
        "本目录由资料仓库「导出全库表结构」写入。\n\n"
        "- **仅结构**：INFORMATION_SCHEMA 表/列/约束，**不含业务行数据**。\n"
        "- **能力上限**：数据模型材料；不是菜单识别、不是独立 SOP。\n"
        "- **真源文件**：`manifest.json` · `tables.json` · `columns.json` · `constraints.json`\n"
    )


def schema_root(project_id: str) -> Path:
    """项目完整sql库表结构目录。"""
    label = resolve_system_label(project_id)
    return sql_schema_dir(project_name=label)


def list_schema_export(project_id: str) -> dict[str, Any]:
    """
    功能：列出已导出结构文件；判断是否空仓。
    """
    projects_service.get_project(project_id)
    root = schema_root(project_id)
    items: list[dict[str, Any]] = []
    for p in sorted(root.iterdir(), key=lambda x: x.name.lower()):
        if not p.is_file() or p.name.startswith("."):
            continue
        items.append(
            {
                "name": p.name,
                "bytes": p.stat().st_size,
                "previewable": p.suffix.lower() in {".json", ".md", ".txt", ".yaml", ".yml"},
            }
        )
    has_core = (root / "manifest.json").is_file() and (root / "tables.json").is_file()
    return {
        "channel": "warehouse.sql_schema",
        "mode": "read_only",
        "dir": SQL_SCHEMA_DIRNAME,
        "path": str(root),
        "empty": not has_core,
        "items": items,
        "item_count": len(items),
        "ceiling": "仅整库结构元数据 · 无业务行数据 · 与菜单抓取分槽",
    }


def get_schema_file(project_id: str, *, name: str) -> dict[str, Any]:
    """功能：读已导出结构文件文本（只读）。"""
    projects_service.get_project(project_id)
    safe = str(name or "").strip().replace("\\", "/").split("/")[-1]
    if not safe or safe in {".", ".."} or ".." in safe:
        raise ArwError("ARW_VALIDATION_ERROR", "非法文件名")
    root = schema_root(project_id)
    path = root / safe
    if not path.is_file():
        raise ArwError("ARW_NOT_FOUND", f"结构文件不存在: {safe}")
    if path.suffix.lower() not in {".json", ".md", ".txt", ".yaml", ".yml"}:
        return {
            "channel": "warehouse.sql_schema",
            "mode": "read_only",
            "name": safe,
            "previewable": False,
            "body": "",
            "detail": "不支持预览的类型",
        }
    raw = path.read_bytes()
    if len(raw) > 8 * 1024 * 1024:
        return {
            "channel": "warehouse.sql_schema",
            "mode": "read_only",
            "name": safe,
            "previewable": False,
            "body": "",
            "detail": "文件过大，请本地打开",
        }
    return {
        "channel": "warehouse.sql_schema",
        "mode": "read_only",
        "name": safe,
        "previewable": True,
        "body": raw.decode("utf-8", errors="replace"),
        "bytes": len(raw),
    }


def export_full_schema(project_id: str, *, actor_id: str) -> dict[str, Any]:
    """
    功能：完整导出目标库表结构（无行数据）到项目「完整sql库表结构/」。

    业务含义：独立能力；覆盖同名结构文件，不碰 map_nodes / prior library。
    """
    project = projects_service.get_project(project_id)
    if not project.get("probe_ok"):
        raise ArwError("ARW_GATE_BLOCKED", "双通道探测未绿，禁止导出库表结构")

    cfg = projects_service._project_sql_cfg(project_id)
    try:
        tables = db_readonly.query(_TABLES_SQL, cfg=cfg, limit_preview=_LIMIT)
        columns = db_readonly.query(_COLUMNS_SQL, cfg=cfg, limit_preview=_LIMIT)
        try:
            constraints = db_readonly.query(_CONSTRAINTS_SQL, cfg=cfg, limit_preview=_LIMIT)
        except Exception:  # noqa: BLE001
            constraints = []
    except ArwError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ArwError(
            "ARW_TARGET_UNREACHABLE",
            f"整库表结构导出失败: {exc}",
        ) from exc

    root = schema_root(project_id)
    exported_at = datetime.now(timezone.utc).isoformat()
    manifest = {
        "schema": "arw.warehouse.sql_schema_export.v1",
        "project_id": project_id,
        "system_label": project.get("system_label") or project.get("name"),
        "database": cfg.database,
        "exported_at": exported_at,
        "mode": "structure_only",
        "no_row_data": True,
        "table_count": len(tables),
        "column_count": len(columns),
        "constraint_row_count": len(constraints),
        "artifacts": sorted(_ARTIFACT_NAMES),
        "ceiling": "仅 INFORMATION_SCHEMA 结构 · 无业务行数据",
    }

    (root / "README.md").write_text(_readme_text(), encoding="utf-8")
    (root / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (root / "tables.json").write_text(
        json.dumps(tables, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (root / "columns.json").write_text(
        json.dumps(columns, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (root / "constraints.json").write_text(
        json.dumps(constraints, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    report = {
        "channel": "warehouse.sql_schema",
        "mode": "export",
        "ok": True,
        "dir": SQL_SCHEMA_DIRNAME,
        "path": str(root),
        "table_count": len(tables),
        "column_count": len(columns),
        "constraint_row_count": len(constraints),
        "exported_at": exported_at,
    }
    append_event(
        "project.warehouse.sql_schema_export",
        {**report, "project_id": project_id},
        actor_id=actor_id,
    )
    return report
