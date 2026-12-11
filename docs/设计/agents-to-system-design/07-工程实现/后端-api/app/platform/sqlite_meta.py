"""
Meta SQLite 底座。

作用：编排元数据表（对齐架构 §11 数据模型）；永不复制 ERP 全表。
上游：lifespan。下游：各 feature。
关联：架构说明书 v1.1 §11 · ADR-ARW-003。
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

_DEFAULT_WS = Path(__file__).resolve().parents[3] / "工作区-workspace" / "meta"

_DDL = """
CREATE TABLE IF NOT EXISTS actors (
  actor_id TEXT PRIMARY KEY,
  display_name TEXT NOT NULL,
  roles TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS authorizations (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  evidence_url TEXT NOT NULL,
  valid_until TEXT NOT NULL,
  created_by TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS targets (
  id TEXT PRIMARY KEY,
  env TEXT NOT NULL,
  secret_ref TEXT NOT NULL,
  authorization_id TEXT NOT NULL,
  label TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (authorization_id) REFERENCES authorizations(id)
);
CREATE TABLE IF NOT EXISTS pipeline_work_items (
  id TEXT PRIMARY KEY,
  target_id TEXT NOT NULL,
  capability_id TEXT,
  pipeline_stage INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'open',
  blockers TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS evidence_artifacts (
  evidence_id TEXT PRIMARY KEY,
  work_item_id TEXT NOT NULL,
  adapter TEXT NOT NULL,
  path TEXT NOT NULL,
  sha256 TEXT,
  summary_json TEXT,
  job_id TEXT,
  status TEXT NOT NULL DEFAULT 'succeeded',
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS capabilities (
  id TEXT PRIMARY KEY,
  json_doc TEXT NOT NULL,
  status TEXT NOT NULL,
  fidelity TEXT NOT NULL,
  version TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS capability_versions (
  capability_id TEXT NOT NULL,
  version TEXT NOT NULL,
  immutable_json TEXT NOT NULL,
  published_at TEXT NOT NULL,
  PRIMARY KEY (capability_id, version)
);
CREATE TABLE IF NOT EXISTS gate_decisions (
  id TEXT PRIMARY KEY,
  work_item_id TEXT NOT NULL,
  gate_type TEXT NOT NULL,
  actor_id TEXT NOT NULL,
  decision TEXT NOT NULL,
  comment TEXT,
  snapshot_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,
  work_item_id TEXT,
  status TEXT NOT NULL,
  idempotency_key TEXT UNIQUE,
  payload TEXT,
  result_ref TEXT,
  error_code TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS idempotency_keys (
  client_key TEXT PRIMARY KEY,
  job_id TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS tool_registry (
  capability_id TEXT NOT NULL,
  version TEXT NOT NULL,
  row_json TEXT NOT NULL,
  mcp_path TEXT NOT NULL,
  published_at TEXT NOT NULL,
  PRIMARY KEY (capability_id, version)
);
CREATE TABLE IF NOT EXISTS agent_registry (
  agent_id TEXT PRIMARY KEY,
  kind TEXT NOT NULL,
  status TEXT NOT NULL,
  allowlist_json TEXT,
  meta_json TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS audit_events (
  id TEXT PRIMARY KEY,
  at TEXT NOT NULL DEFAULT (datetime('now')),
  actor_id TEXT,
  event_type TEXT NOT NULL,
  payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sod_config (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  enabled INTEGER NOT NULL DEFAULT 0,
  rules_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS verify_runs (
  id TEXT PRIMARY KEY,
  work_item_id TEXT NOT NULL,
  suite_id TEXT NOT NULL,
  status TEXT NOT NULL,
  report_json TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  system_label TEXT NOT NULL,
  map_status TEXT NOT NULL DEFAULT 'empty',
  web_probe_json TEXT,
  sql_probe_json TEXT,
  web_secret_ref TEXT,
  sql_secret_ref TEXT,
  probe_ok INTEGER NOT NULL DEFAULT 0,
  confirmed_at TEXT,
  confirmed_by TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS map_nodes (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  parent_id TEXT,
  kind TEXT NOT NULL,
  name TEXT NOT NULL,
  path TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft',
  lifecycle TEXT NOT NULL DEFAULT 'draft',
  closed_loop INTEGER NOT NULL DEFAULT 0,
  candidate_closed_loop INTEGER NOT NULL DEFAULT 0,
  verb TEXT,
  inputs_json TEXT,
  outputs_json TEXT,
  confuse_with TEXT,
  gold_samples_json TEXT,
  source_hint TEXT,
  provenance_json TEXT,
  probe_json TEXT,
  reconcile_json TEXT,
  sop_grade TEXT NOT NULL DEFAULT 'catalog_only',
  structure_json TEXT,
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (project_id) REFERENCES projects(id)
);
"""

# 旧库增量列（CREATE IF NOT EXISTS 不会改已有表）
_MAP_NODE_ALTERS = (
    ("lifecycle", "TEXT NOT NULL DEFAULT 'draft'"),
    ("candidate_closed_loop", "INTEGER NOT NULL DEFAULT 0"),
    ("provenance_json", "TEXT"),
    ("probe_json", "TEXT"),
    ("reconcile_json", "TEXT"),
    ("sop_grade", "TEXT NOT NULL DEFAULT 'catalog_only'"),
    ("structure_json", "TEXT"),
)


def workspace_meta_dir() -> Path:
    root = os.environ.get("ARW_WORKSPACE_ROOT")
    if root:
        return Path(root) / "meta"
    return _DEFAULT_WS


def db_path() -> Path:
    d = workspace_meta_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d / "arw_meta.sqlite3"


def connect() -> sqlite3.Connection:
    """
    Meta SQLite 连接。

    绝对门禁：L1 等长任务不得长时间独占写锁拖垮并发读。
    - timeout：等锁最多 60s，避免立刻 database is locked
    - WAL：读写可并行，抓取/预核期间地图仍可读
    """
    conn = sqlite3.connect(db_path(), timeout=60.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=60000")
        conn.execute("PRAGMA synchronous=NORMAL")
    except sqlite3.Error:
        pass
    return conn


def init_schema(conn: sqlite3.Connection | None = None) -> None:
    """幂等建全量 Meta 表（S0+ 演进一次到位，避免半套）。"""
    own = conn is None
    c = connect() if own else conn
    assert c is not None
    try:
        c.executescript(_DDL)
        for col, decl in _MAP_NODE_ALTERS:
            try:
                c.execute(f"ALTER TABLE map_nodes ADD COLUMN {col} {decl}")
            except sqlite3.OperationalError:
                pass
        # SoD 默认关闭（产品：SoD 可关）
        c.execute(
            "INSERT OR IGNORE INTO sod_config(id, enabled, rules_json) VALUES (1, 0, ?)",
            ('{"gate_encode_separate": true, "verify_publish_separate": true}',),
        )
        c.commit()
    finally:
        if own:
            c.close()
