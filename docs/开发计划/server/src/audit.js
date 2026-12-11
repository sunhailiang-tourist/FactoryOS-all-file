/**
 * 操作轨迹：谁、何时、哪个功能、增删改查、改了什么
 * 业务关联：所有账号（含以后新建）的个人中心；超管可看全部
 * 上游：Express /api 中间件；下游：audit_events（只追加）
 * 新表、新列在下次请求自动装上触发器，业务代码不用手写埋点
 */
import { AsyncLocalStorage } from "node:async_hooks";
import { db, id } from "./db.js";

export const auditAls = new AsyncLocalStorage();

const SKIP_PATHS = new Set([
  "/api/health",
  "/api/bootstrap",
  "/api/audit/events",
  "/api/duties",
  "/api/duties/stream",
]);
const SKIP_TABLES = new Set(["audit_events", "sessions"]);
const SECRET_COLS = new Set(["password", "password_hash", "password_salt"]);
const TIME_COLS = new Set(["updated_at", "created_at"]);
const ACTIONS = new Set(["create", "read", "update", "delete"]);

const TABLE_LABEL = {
  users: "账号",
  projects: "项目",
  branches: "分支",
  weekly_plans: "周计划",
  assists: "协助",
  tasks: "任务",
  suggestions: "建议",
  branch_links: "关系场景",
  scenario_interfaces: "场景接口",
  node_files: "方案文件",
  settings: "系统设置",
};

const COL_LABEL = {
  title: "标题",
  name: "名称",
  summary: "简介",
  scenario: "场景",
  value_score: "价值分",
  estimate_days: "工期",
  estimate_cost: "成本",
  owner_user_id: "负责人",
  quality_bar: "质量线",
  status: "状态",
  note: "说明",
  sort_order: "排序",
  offset_x: "水平位置",
  parent_id: "上级",
  approved_at: "拍板时间",
  approved_by: "拍板人",
  username: "用户名",
  display_name: "显示名",
  role: "角色",
  must_change_password: "需改密码",
  description: "说明",
  start_date: "开始日期",
  end_date: "结束日期",
  sealed: "封存",
  nodes_json: "节点内容",
  branch_id: "分支",
  content: "内容",
  reject_reason: "拒绝理由",
  score_delta: "加分",
  relation: "业务关系",
  reason: "原因",
  remove_relation: "解除关系",
  remove_reason: "解除原因",
  api_key: "接口",
  original_name: "文件名",
  size: "大小",
  goals_json: "本周目标",
  result_summary: "结果",
  result_quality: "结果质量",
  week_key: "周次",
  due_date: "截止日期",
  from_id: "来源分支",
  to_id: "目标分支",
};

let builtVersion = -1;
let insertEvent = null;

function qident(name) {
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(name)) throw new Error(`非法标识 ${name}`);
  return `"${name}"`;
}

function sqlString(value) {
  return `'${String(value).replace(/'/g, "''")}'`;
}

function asText(value, n = 160) {
  if (value == null || value === "") return null;
  const s = typeof value === "string" ? value : JSON.stringify(value);
  return s.length > n ? `${s.slice(0, n)}…` : s;
}

function tableLabel(table) {
  return TABLE_LABEL[table] || table;
}

function colLabel(col) {
  return COL_LABEL[col] || col;
}

function parseJson(text) {
  if (text == null || text === "") return {};
  try {
    const v = JSON.parse(text);
    return v && typeof v === "object" ? v : {};
  } catch {
    return {};
  }
}

function objectTitle(row) {
  if (!row) return "";
  for (const key of ["title", "name", "original_name", "display_name", "username", "content", "api_key", "relation"]) {
    const text = asText(row[key], 40);
    if (text) return text;
  }
  return "";
}

/**
 * 把一行变更收成摘要和字段差。
 * 无登录上下文、或更新只动了时间戳时返回 null，不落库。
 */
function buildChange(action, table, beforeText, afterText) {
  const ctx = auditAls.getStore();
  if (!ctx?.requestId) return null;
  const before = parseJson(beforeText);
  const after = parseJson(afterText);
  const fields = [];

  if (action === "update") {
    const keys = new Set([...Object.keys(before), ...Object.keys(after)]);
    for (const key of keys) {
      if (SECRET_COLS.has(key) || TIME_COLS.has(key)) continue;
      const from = asText(before[key]);
      const to = asText(after[key]);
      if (from === to) continue;
      fields.push({ field: key, label: colLabel(key), from, to });
    }
    if (ctx.note && table === "users") {
      fields.unshift({ field: "password", label: "密码", from: "（不记录原值）", to: "已更换" });
    }
    if (!fields.length) return null;
  } else {
    const src = action === "delete" ? before : after;
    for (const key of Object.keys(src)) {
      if (SECRET_COLS.has(key) || TIME_COLS.has(key) || key === "id") continue;
      const text = asText(src[key]);
      if (!text) continue;
      if (action === "delete") fields.push({ field: key, label: colLabel(key), from: text, to: null });
      else fields.push({ field: key, label: colLabel(key), from: null, to: text });
      if (fields.length >= 8) break;
    }
  }

  const label = tableLabel(table);
  const title = objectTitle(action === "delete" ? before : after) || objectTitle(before);
  const named = title ? `${label}「${title}」` : label;
  const verb = { create: "新增了", update: "修改了", delete: "删除了" }[action] || "操作了";
  let summary = `${verb}${named}`;
  if (ctx.note && table === "users" && action === "update") summary = ctx.note;
  else if (action === "update") {
    const brief = fields
      .slice(0, 3)
      .map((f) => `${f.label} ${f.from ?? "空"} → ${f.to ?? "空"}`)
      .join("；");
    if (brief) summary = `${summary}：${brief}`;
  }
  return {
    summary: summary.slice(0, 240),
    changed: JSON.stringify({ fields: fields.slice(0, 12) }),
  };
}

function registerFunctions() {
  db.function("audit_ctx", (key) => {
    const ctx = auditAls.getStore();
    if (!ctx) return null;
    const value = ctx[key];
    return value == null || value === "" ? null : String(value);
  });
  db.function("audit_id", () => id("aud"));
  db.function("audit_now", () => new Date().toISOString());
  db.function("audit_field", (key) => {
    const pack = auditAls.getStore()?.lastPack;
    if (!pack) return null;
    return pack[key] ?? null;
  });
  db.function("audit_pack", (action, table, beforeText, afterText) => {
    try {
      const ctx = auditAls.getStore();
      if (!ctx?.requestId) return 0;
      const pack = buildChange(action, table, beforeText, afterText);
      if (!pack) return 0;
      ctx.lastPack = pack;
      ctx.touched = (ctx.touched || 0) + 1;
      return 1;
    } catch (err) {
      console.error("[audit] pack", err);
      const ctx = auditAls.getStore();
      if (!ctx?.requestId) return 0;
      ctx.lastPack = { summary: `${tableLabel(table)}有变更`, changed: '{"fields":[]}' };
      ctx.touched = (ctx.touched || 0) + 1;
      return 1;
    }
  });
}

function listTables() {
  return db
    .prepare(
      `SELECT name FROM sqlite_master
       WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
       ORDER BY name`
    )
    .all()
    .map((row) => row.name)
    .filter((name) => !SKIP_TABLES.has(name) && /^[A-Za-z_][A-Za-z0-9_]*$/.test(name));
}

function jsonObjectExpr(cols, which) {
  const safe = cols.filter((col) => !SECRET_COLS.has(col));
  if (!safe.length) return "NULL";
  const args = safe.map((col) => `${sqlString(col)}, ${which}.${qident(col)}`).join(", ");
  return `json_object(${args})`;
}

function idExpr(cols, which) {
  const col = cols.includes("id") ? "id" : cols.includes("key") ? "key" : "";
  if (!col) return "''";
  return `${which}.${qident(col)}`;
}

function createRowTrigger(table, cols, kind) {
  const action = kind === "ins" ? "create" : kind === "del" ? "delete" : "update";
  const which = kind === "del" ? "OLD" : "NEW";
  const before = kind === "ins" ? "NULL" : jsonObjectExpr(cols, "OLD");
  const after = kind === "del" ? "NULL" : jsonObjectExpr(cols, "NEW");
  const event = kind === "ins" ? "INSERT" : kind === "del" ? "DELETE" : "UPDATE";
  db.exec(`
    CREATE TRIGGER ${qident(`audit_trg_${table}_${kind}`)}
    AFTER ${event} ON ${qident(table)}
    WHEN audit_pack(${sqlString(action)}, ${sqlString(table)}, ${before}, ${after}) = 1
    BEGIN
      INSERT INTO audit_events (
        id, request_id, at,
        actor_user_id, actor_username, actor_display_name, actor_role,
        feature, action, resource_type, resource_id, summary, changed_json,
        http_method, http_path, status, ok
      ) VALUES (
        audit_id(),
        IFNULL(audit_ctx('requestId'), ''),
        audit_now(),
        audit_ctx('userId'),
        IFNULL(audit_ctx('username'), ''),
        IFNULL(audit_ctx('displayName'), ''),
        IFNULL(audit_ctx('role'), ''),
        IFNULL(audit_ctx('feature'), ''),
        ${sqlString(action)},
        ${sqlString(table)},
        IFNULL(CAST(${idExpr(cols, which)} AS TEXT), ''),
        IFNULL(audit_field('summary'), ''),
        audit_field('changed'),
        IFNULL(audit_ctx('method'), ''),
        IFNULL(audit_ctx('path'), ''),
        0,
        1
      );
    END;
  `);
}

/** 按当前库结构安装行级触发器。schema 没变则直接返回。 */
export function installAuditTriggers() {
  registerFunctions();
  db.exec(`
    CREATE TABLE IF NOT EXISTS audit_events (
      id TEXT PRIMARY KEY,
      request_id TEXT NOT NULL DEFAULT '',
      at TEXT NOT NULL,
      actor_user_id TEXT,
      actor_username TEXT NOT NULL DEFAULT '',
      actor_display_name TEXT NOT NULL DEFAULT '',
      actor_role TEXT NOT NULL DEFAULT '',
      feature TEXT NOT NULL DEFAULT '',
      action TEXT NOT NULL,
      resource_type TEXT NOT NULL DEFAULT '',
      resource_id TEXT NOT NULL DEFAULT '',
      summary TEXT NOT NULL DEFAULT '',
      changed_json TEXT,
      http_method TEXT NOT NULL DEFAULT '',
      http_path TEXT NOT NULL DEFAULT '',
      status INTEGER NOT NULL DEFAULT 0,
      ok INTEGER NOT NULL DEFAULT 1
    );
    CREATE INDEX IF NOT EXISTS idx_audit_actor_at ON audit_events(actor_user_id, at DESC);
    CREATE INDEX IF NOT EXISTS idx_audit_at ON audit_events(at DESC);
  `);
  db.exec(`
    CREATE TRIGGER IF NOT EXISTS audit_events_no_update
    BEFORE UPDATE ON audit_events
    BEGIN
      SELECT RAISE(ABORT, 'audit immutable');
    END;
  `);
  db.exec(`
    CREATE TRIGGER IF NOT EXISTS audit_events_no_delete
    BEFORE DELETE ON audit_events
    BEGIN
      SELECT RAISE(ABORT, 'audit immutable');
    END;
  `);

  const version = Number(db.pragma("schema_version", { simple: true }));
  if (version === builtVersion) return;

  const old = db.prepare(`SELECT name FROM sqlite_master WHERE type = 'trigger' AND name GLOB 'audit_trg_*'`).all();
  const tx = db.transaction(() => {
    for (const row of old) db.exec(`DROP TRIGGER IF EXISTS ${qident(row.name)}`);
    for (const table of listTables()) {
      const cols = db.prepare(`PRAGMA table_info(${qident(table)})`).all().map((col) => col.name);
      createRowTrigger(table, cols, "ins");
      createRowTrigger(table, cols, "upd");
      createRowTrigger(table, cols, "del");
    }
  });
  tx();
  insertEvent = null;
  builtVersion = Number(db.pragma("schema_version", { simple: true }));

  const have = new Set(
    db.prepare(`SELECT name FROM sqlite_master WHERE type = 'trigger' AND name GLOB 'audit_trg_*'`).all().map((row) => row.name)
  );
  const missing = [];
  for (const table of listTables()) {
    for (const kind of ["ins", "upd", "del"]) {
      const name = `audit_trg_${table}_${kind}`;
      if (!have.has(name)) missing.push(name);
    }
  }
  if (missing.length) throw new Error(`审计触发器未装上：${missing.join(", ")}`);
  console.log(`[devplan] audit tables ${listTables().length}`);
}

registerFunctions();

export function featureOf(urlPath) {
  const path = String(urlPath || "").split("?")[0].replace(/^\/api/, "") || "/";
  if (path.includes("change-password")) return "账号";
  if (path.startsWith("/auth")) return "登录";
  if (path.startsWith("/users")) return "账号";
  if (path.includes("branch-links") || path.includes("/interfaces")) return "关系场景";
  if (path.includes("/weekly")) return "周计划";
  if (path.includes("/assists")) return "协助";
  if (path.includes("/suggestions")) return "建议池";
  if (path.includes("/tasks") || path.startsWith("/tasks")) return "任务";
  if (path.includes("/nodes") || path.includes("node-files")) return "任务节点";
  if (path.includes("/branches") || path.startsWith("/branches") || path.includes("branch-order")) return "项目结构";
  if (path.startsWith("/stats")) return "权重";
  if (path.startsWith("/projects")) return "项目";
  if (path.startsWith("/duties")) return "待办";
  if (path.startsWith("/work")) return "工作计划";
  if (path.startsWith("/audit")) return "操作记录";
  const seg = path.split("/").filter(Boolean)[0];
  return seg || "系统";
}

/** 登录成功后把本次请求的操作者补上（登录当时还没有会话）。 */
export function attachAuditActor(user) {
  const ctx = auditAls.getStore();
  if (!ctx || !user) return;
  ctx.userId = user.id || "";
  ctx.username = user.username || "";
  ctx.displayName = user.displayName || user.display_name || "";
  ctx.role = user.role || "";
}

/** 给当前这次修改一个业务说明，例如修改密码。 */
export function markAudit(summary) {
  const ctx = auditAls.getStore();
  if (ctx && summary) ctx.note = String(summary);
}

function writer() {
  if (!insertEvent) {
    insertEvent = db.prepare(
      `INSERT INTO audit_events (
        id, request_id, at,
        actor_user_id, actor_username, actor_display_name, actor_role,
        feature, action, resource_type, resource_id, summary, changed_json,
        http_method, http_path, status, ok
      ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)`
    );
  }
  return insertEvent;
}

function writeEvent(row) {
  writer().run(
    row.id || id("aud"),
    row.requestId || "",
    row.at || new Date().toISOString(),
    row.userId || null,
    row.username || "",
    row.displayName || "",
    row.role || "",
    row.feature || "",
    row.action,
    row.resourceType || "",
    row.resourceId || "",
    row.summary || "",
    row.changed || null,
    row.method || "",
    row.path || "",
    row.status || 0,
    row.ok ? 1 : 0
  );
}

function resourceIdOf(path) {
  const skip = new Set([
    "api", "projects", "branches", "tasks", "users", "weekly", "assists", "suggestions",
    "stats", "nodes", "files", "content", "interfaces", "auth", "login", "logout", "me",
    "change-password", "setup", "branch-links", "branch-order", "node-files", "contribution",
    "weight", "overdue", "mine", "approve", "remove", "adopt", "reject", "ack-reject",
    "health", "bootstrap", "audit", "events",
  ]);
  const parts = String(path || "").split("/").filter(Boolean);
  for (let i = parts.length - 1; i >= 0; i -= 1) {
    if (!skip.has(parts[i])) return parts[i];
  }
  return "";
}

function fallbackChanges(req) {
  const body = req.body;
  if (!body || typeof body !== "object" || Array.isArray(body)) return null;
  const fields = [];
  for (const [key, value] of Object.entries(body)) {
    if (/password|token|salt|secret|authorization/i.test(key)) continue;
    if (value && typeof value === "object") continue;
    const text = asText(value);
    if (!text) continue;
    fields.push({ field: key, label: colLabel(key), from: null, to: text });
    if (fields.length >= 8) break;
  }
  if (req.file?.originalname) {
    fields.unshift({ field: "original_name", label: "文件名", from: null, to: asText(req.file.originalname, 80) });
  }
  return fields.length ? JSON.stringify({ fields }) : null;
}

function recordRequest(req, res, ctx) {
  const path = ctx.path || "";
  if (SKIP_PATHS.has(path)) return;
  const method = String(req.method || "").toUpperCase();
  if (method === "OPTIONS") return;
  const ok = res.statusCode < 400;
  const base = {
    requestId: ctx.requestId,
    userId: ctx.userId,
    username: ctx.username,
    displayName: ctx.displayName,
    role: ctx.role,
    feature: ctx.feature,
    method,
    path,
    status: res.statusCode,
    ok,
    resourceId: resourceIdOf(path),
  };

  if (path === "/api/auth/login" || path === "/api/auth/setup") {
    if (!ok) {
      const name = String(req.body?.username || "").trim();
      const found = name
        ? db.prepare("SELECT id, username, display_name, role FROM users WHERE username = ?").get(name)
        : null;
      writeEvent({
        ...base,
        userId: found?.id || null,
        username: found?.username || name,
        displayName: found?.display_name || name || "未知账号",
        role: found?.role || "",
        feature: "登录",
        action: "create",
        summary: "登录失败",
        ok: false,
      });
      return;
    }
    writeEvent({
      ...base,
      feature: "登录",
      action: "create",
      summary: "登录成功",
      ok: true,
    });
    return;
  }

  if (path === "/api/auth/logout") {
    writeEvent({ ...base, feature: "登录", action: "delete", summary: "退出登录", ok: true });
    return;
  }

  if (method === "GET" || method === "HEAD") {
    if (!ok || !ctx.userId) return;
    const verb = path.includes("/content") ? "查看了方案文件" : `查看了${ctx.feature}`;
    writeEvent({ ...base, action: "read", summary: verb, ok: true });
    return;
  }

  if (!["POST", "PUT", "PATCH", "DELETE"].includes(method)) return;
  const action = method === "DELETE" ? "delete" : method === "POST" ? "create" : "update";
  if (!ok) {
    const verb = { create: "新增", update: "修改", delete: "删除" }[action];
    writeEvent({ ...base, action, summary: `未能${verb}${ctx.feature}`, ok: false });
    return;
  }
  if ((ctx.touched || 0) > 0) return;
  const verb = { create: "新增了", update: "修改了", delete: "删除了" }[action];
  writeEvent({
    ...base,
    action,
    summary: `${verb}${ctx.feature}`,
    changed: fallbackChanges(req),
    ok: true,
  });
}

/** 包住 /api：查、失败的写、以及没有落表的写，由这里记；落表的写由触发器记。 */
export function auditMiddleware(req, res, next) {
  const raw = req.originalUrl || req.url || "";
  if (!raw.startsWith("/api")) return next();
  try {
    installAuditTriggers();
  } catch (err) {
    console.error("[audit] install", err);
  }
  const path = raw.split("?")[0];
  const user = req.user;
  const ctx = {
    requestId: id("req"),
    userId: user?.id || "",
    username: user?.username || "",
    displayName: user?.displayName || "",
    role: user?.role || "",
    feature: featureOf(path),
    method: req.method,
    path,
    touched: 0,
    note: "",
    lastPack: null,
  };
  res.on("finish", () => {
    try {
      recordRequest(req, res, ctx);
    } catch (err) {
      console.error("[audit] write", err);
    }
  });
  auditAls.run(ctx, () => next());
}

function mapEvent(row) {
  let changes = [];
  try {
    const parsed = JSON.parse(row.changed_json || "{}");
    changes = Array.isArray(parsed.fields) ? parsed.fields : [];
  } catch {
    changes = [];
  }
  return {
    id: row.id,
    at: row.at,
    action: row.action,
    feature: row.feature,
    summary: row.summary,
    ok: !!row.ok,
    actor: {
      id: row.actor_user_id,
      username: row.actor_username,
      displayName: row.actor_display_name || row.actor_username || "未知账号",
      role: row.actor_role,
    },
    changes,
  };
}

/** 个人中心只查自己；scope=all 仅超管，可再按 userId 收窄。 */
export function listAuditEvents(user, query = {}) {
  const scope = query.scope === "all" ? "all" : "mine";
  if (scope === "all" && user?.role !== "superadmin") {
    const err = new Error("权限不足");
    err.status = 403;
    throw err;
  }
  const action = ACTIONS.has(query.action) ? query.action : "";
  let limit = Number(query.limit);
  if (!Number.isFinite(limit) || limit < 1) limit = 40;
  if (limit > 80) limit = 80;
  const beforeAt = typeof query.beforeAt === "string" ? query.beforeAt : "";
  const beforeId = typeof query.beforeId === "string" ? query.beforeId : "";

  const where = [];
  const params = [];
  if (scope === "mine") {
    where.push("actor_user_id = ?");
    params.push(user.id);
  } else if (query.userId) {
    where.push("actor_user_id = ?");
    params.push(String(query.userId));
  }
  if (action) {
    where.push("action = ?");
    params.push(action);
  }
  if (beforeAt && beforeId) {
    where.push("(at < ? OR (at = ? AND id < ?))");
    params.push(beforeAt, beforeAt, beforeId);
  }
  const sql = `SELECT * FROM audit_events ${where.length ? `WHERE ${where.join(" AND ")}` : ""} ORDER BY at DESC, id DESC LIMIT ?`;
  params.push(limit);
  const rows = db.prepare(sql).all(...params);
  const last = rows[rows.length - 1];
  return {
    events: rows.map(mapEvent),
    next: rows.length === limit && last ? { at: last.at, id: last.id } : null,
  };
}
