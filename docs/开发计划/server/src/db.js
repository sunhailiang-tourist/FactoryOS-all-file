/**
 * SQLite 真源：账号 / 项目 / 成长树 / 周计划 / 协助 / 任务时间线
 * 业务关联：开发计划系统 M0–M5
 * 上游：Express 路由；下游：better-sqlite3 文件库
 */
import Database from "better-sqlite3";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
const DATA_DIR = path.join(ROOT, "data");
const DB_PATH = path.join(DATA_DIR, "app.sqlite");

fs.mkdirSync(DATA_DIR, { recursive: true });

const db = new Database(DB_PATH);
db.pragma("journal_mode = WAL");
db.pragma("foreign_keys = ON");
// 触发器在库里，函数必须先于任何写入注册；真正的实现由 audit.js 覆盖
db.function("audit_pack", (_action, _table, _before, _after) => 0);
db.function("audit_ctx", (_key) => null);
db.function("audit_id", () => "");
db.function("audit_now", () => new Date().toISOString());
db.function("audit_field", (_key) => null);

db.exec(`
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  username TEXT NOT NULL UNIQUE,
  display_name TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('superadmin','manager','member')),
  password_hash TEXT NOT NULL,
  password_salt TEXT NOT NULL,
  must_change_password INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS branches (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  parent_id TEXT REFERENCES branches(id) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT '',
  scenario TEXT NOT NULL DEFAULT '',
  value_score INTEGER NOT NULL DEFAULT 3,
  estimate_days REAL NOT NULL DEFAULT 0,
  estimate_cost REAL NOT NULL DEFAULT 0,
  owner_user_id TEXT REFERENCES users(id),
  quality_bar TEXT NOT NULL DEFAULT '可用',
  status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','approved','archived')),
  approved_at TEXT,
  approved_by TEXT,
  note TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS weekly_plans (
  id TEXT PRIMARY KEY,
  branch_id TEXT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  week_key TEXT NOT NULL,
  owner_user_id TEXT REFERENCES users(id),
  goals_json TEXT NOT NULL DEFAULT '[]',
  result_summary TEXT NOT NULL DEFAULT '',
  result_quality TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE(branch_id, week_key)
);

CREATE TABLE IF NOT EXISTS assists (
  id TEXT PRIMARY KEY,
  from_user_id TEXT NOT NULL REFERENCES users(id),
  to_user_id TEXT NOT NULL REFERENCES users(id),
  branch_id TEXT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  weekly_plan_id TEXT REFERENCES weekly_plans(id) ON DELETE SET NULL,
  content TEXT NOT NULL DEFAULT '',
  due_date TEXT,
  status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','done','cancelled')),
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  branch_id TEXT REFERENCES branches(id) ON DELETE SET NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  start_date TEXT NOT NULL DEFAULT '',
  end_date TEXT NOT NULL DEFAULT '',
  sealed INTEGER NOT NULL DEFAULT 0,
  sealed_at TEXT,
  nodes_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS migrate_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
`);

db.exec(`
CREATE TABLE IF NOT EXISTS suggestions (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  author_user_id TEXT NOT NULL REFERENCES users(id),
  content TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
    CHECK(status IN ('pending','reject_pending','rejected','adopted')),
  reject_reason TEXT NOT NULL DEFAULT '',
  decided_by TEXT REFERENCES users(id),
  decided_at TEXT,
  ack_at TEXT,
  score_delta REAL NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
`);

const defaults = db.prepare("SELECT value FROM settings WHERE key = ?");
const upsertSetting = db.prepare(
  "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO NOTHING"
);
if (!defaults.get("contrib_lambda")) {
  const upsert = db.prepare(
    "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value"
  );
  upsert.run("contrib_lambda", "2");
  upsert.run("contrib_mu", "0.01");
  upsert.run("contrib_assist_weight", "0.2");
}
upsertSetting.run("suggestion_adopt_points", "2");

const taskCols = new Set(db.prepare("PRAGMA table_info(tasks)").all().map((c) => c.name));
if (!taskCols.has("start_date")) db.exec("ALTER TABLE tasks ADD COLUMN start_date TEXT NOT NULL DEFAULT ''");
if (!taskCols.has("end_date")) db.exec("ALTER TABLE tasks ADD COLUMN end_date TEXT NOT NULL DEFAULT ''");

const branchCols = new Set(db.prepare("PRAGMA table_info(branches)").all().map((c) => c.name));
if (!branchCols.has("sort_order")) {
  db.exec("ALTER TABLE branches ADD COLUMN sort_order INTEGER NOT NULL DEFAULT 0");
}
if (!branchCols.has("offset_x")) {
  db.exec("ALTER TABLE branches ADD COLUMN offset_x REAL NOT NULL DEFAULT 0");
}

db.exec(`
CREATE TABLE IF NOT EXISTS branch_links (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  from_id TEXT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  to_id TEXT NOT NULL REFERENCES branches(id) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT '',
  relation TEXT NOT NULL,
  reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','removed')),
  remove_relation TEXT NOT NULL DEFAULT '',
  remove_reason TEXT NOT NULL DEFAULT '',
  created_by TEXT REFERENCES users(id),
  removed_by TEXT REFERENCES users(id),
  created_at TEXT NOT NULL,
  removed_at TEXT
);
CREATE TABLE IF NOT EXISTS scenario_interfaces (
  id TEXT PRIMARY KEY,
  link_id TEXT NOT NULL REFERENCES branch_links(id) ON DELETE CASCADE,
  api_key TEXT NOT NULL,
  note TEXT NOT NULL,
  sort_order INTEGER NOT NULL DEFAULT 0,
  created_by TEXT REFERENCES users(id),
  created_at TEXT NOT NULL
);
`);

const linkCols = new Set(db.prepare("PRAGMA table_info(branch_links)").all().map((c) => c.name));
if (!linkCols.has("title")) {
  db.exec("ALTER TABLE branch_links ADD COLUMN title TEXT NOT NULL DEFAULT ''");
}

export function nowIso() {
  return new Date().toISOString();
}

export function id(prefix = "") {
  const raw = crypto.randomUUID().replace(/-/g, "");
  return prefix ? `${prefix}_${raw.slice(0, 16)}` : raw.slice(0, 20);
}

export { db, DB_PATH, ROOT };
