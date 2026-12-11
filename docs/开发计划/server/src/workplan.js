/**
 * 工作计划：每周计划与项目计划，和分支上的周计划互不读写
 * 确认后才落成记录；完成时按产出类型交材料
 * 上游：/api/work；下游：work_items、work_files、data/uploads/工作计划
 */
import fs from "node:fs";
import path from "node:path";
import { db, id, nowIso } from "./db.js";
import { weekKeyOf } from "./mappers.js";
import {
  UPLOAD_ROOT,
  absoluteFromRel,
  isAllowedUpload,
  previewKind,
  sanitizeSegment,
  uniqueStoredName,
} from "./uploads.js";

db.exec(`
CREATE TABLE IF NOT EXISTS work_items (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK(kind IN ('week','project')),
  week_key TEXT NOT NULL DEFAULT '',
  project_name TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL,
  assignee_id TEXT NOT NULL,
  assignee_name TEXT NOT NULL DEFAULT '',
  created_by TEXT NOT NULL,
  hours REAL NOT NULL DEFAULT 0,
  output_kind TEXT NOT NULL CHECK(output_kind IN ('scheme','demo','feature')),
  output_text TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','done')),
  result_url TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  done_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_work_week ON work_items(kind, week_key);
CREATE INDEX IF NOT EXISTS idx_work_assignee ON work_items(assignee_id, kind);
CREATE TABLE IF NOT EXISTS work_files (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL,
  original_name TEXT NOT NULL,
  stored_name TEXT NOT NULL,
  mime TEXT NOT NULL DEFAULT '',
  size INTEGER NOT NULL DEFAULT 0,
  rel_path TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_work_files_item ON work_files(item_id);
`);

const OUTPUT_LABEL = { scheme: "方案", demo: "demo", feature: "功能" };

function fail(status, message) {
  const err = new Error(message);
  err.status = status;
  throw err;
}

function clip(text, n) {
  return String(text || "").trim().slice(0, n);
}

function mondayOf(weekKey) {
  const m = /^(\d{4})-W(\d{2})$/.exec(String(weekKey || ""));
  if (!m) return null;
  const year = Number(m[1]);
  const week = Number(m[2]);
  if (week < 1 || week > 53) return null;
  const jan4 = new Date(Date.UTC(year, 0, 4));
  const jan4Day = jan4.getUTCDay() || 7;
  const week1Monday = new Date(jan4);
  week1Monday.setUTCDate(jan4.getUTCDate() - jan4Day + 1);
  const monday = new Date(week1Monday);
  monday.setUTCDate(week1Monday.getUTCDate() + (week - 1) * 7);
  return monday;
}

function localNoon(utcDate) {
  return new Date(utcDate.getUTCFullYear(), utcDate.getUTCMonth(), utcDate.getUTCDate(), 12);
}

function dayLabel(utcDate) {
  return `${utcDate.getUTCMonth() + 1}月${utcDate.getUTCDate()}日`;
}

export function describeWeek(weekKey) {
  const monday = mondayOf(weekKey);
  if (!monday) return null;
  const check = weekKeyOf(localNoon(monday));
  if (check !== weekKey) return null;
  const sunday = new Date(monday);
  sunday.setUTCDate(monday.getUTCDate() + 6);
  const prevDate = new Date(monday);
  prevDate.setUTCDate(monday.getUTCDate() - 7);
  const nextDate = new Date(monday);
  nextDate.setUTCDate(monday.getUTCDate() + 7);
  return {
    weekKey,
    label: `${dayLabel(monday)} – ${dayLabel(sunday)}`,
    prev: weekKeyOf(localNoon(prevDate)),
    next: weekKeyOf(localNoon(nextDate)),
    isCurrent: weekKey === weekKeyOf(new Date()),
  };
}

export function currentWeekKey() {
  return weekKeyOf(new Date());
}

function httpUrl(raw) {
  const text = String(raw || "").trim();
  if (!text) return "";
  let parsed;
  try {
    parsed = new URL(text);
  } catch {
    return "";
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return "";
  return parsed.toString();
}

function canSee(user, row) {
  if (!user || !row) return false;
  if (user.role === "superadmin") return true;
  return row.assignee_id === user.id || row.created_by === user.id;
}

function canFinish(user, row) {
  return canSee(user, row);
}

const SELECT_ITEM = `SELECT w.*,
  COALESCE(NULLIF(au.display_name, ''), w.assignee_name, '') AS assignee_name,
  COALESCE(cu.display_name, '') AS creator_name
  FROM work_items w
  LEFT JOIN users au ON au.id = w.assignee_id
  LEFT JOIN users cu ON cu.id = w.created_by`;

function filesOf(itemId) {
  return db
    .prepare("SELECT * FROM work_files WHERE item_id=? ORDER BY created_at")
    .all(itemId)
    .map((row) => ({
      id: row.id,
      name: row.original_name,
      mime: row.mime,
      size: row.size,
      preview: previewKind(row.original_name, row.mime),
      createdAt: row.created_at,
    }));
}

function mapItem(row) {
  if (!row) return null;
  return {
    id: row.id,
    kind: row.kind,
    weekKey: row.week_key || "",
    projectName: row.project_name || "",
    title: row.title,
    assigneeId: row.assignee_id,
    assigneeName: row.assignee_name || "",
    createdBy: row.created_by,
    createdByName: row.creator_name || "",
    hours: row.hours,
    outputKind: row.output_kind,
    outputLabel: OUTPUT_LABEL[row.output_kind] || row.output_kind,
    outputText: row.output_text || "",
    status: row.status,
    statusLabel: row.status === "done" ? "已完成" : "未完成",
    resultUrl: row.result_url || "",
    files: filesOf(row.id),
    createdAt: row.created_at,
    doneAt: row.done_at || "",
  };
}

function readItem(itemId) {
  return db.prepare(`${SELECT_ITEM} WHERE w.id=?`).get(itemId);
}

function scopeClause(user, scope) {
  if (user.role === "superadmin" && scope === "all") return { sql: "", params: [] };
  return { sql: " AND (w.assignee_id=? OR w.created_by=?)", params: [user.id, user.id] };
}

/** 某一周的计划。不传 weekKey 时用今天所在的周。 */
export function listWeek(user, weekKey, scope) {
  const key = weekKey || currentWeekKey();
  const meta = describeWeek(key);
  if (!meta) fail(400, "周次不正确");
  const own = scopeClause(user, scope);
  const rows = db
    .prepare(
      `${SELECT_ITEM} WHERE w.kind='week' AND w.week_key=?${own.sql} ORDER BY CASE w.status WHEN 'open' THEN 0 ELSE 1 END, w.created_at DESC`
    )
    .all(key, ...own.params);
  return { ...meta, scope: own.sql ? "mine" : "all", items: rows.map(mapItem) };
}

/** 项目计划，不按周。 */
export function listProjects(user, scope) {
  const own = scopeClause(user, scope);
  const rows = db
    .prepare(
      `${SELECT_ITEM} WHERE w.kind='project'${own.sql} ORDER BY w.project_name, w.assignee_name, w.created_at DESC`
    )
    .all(...own.params);
  return { scope: own.sql ? "mine" : "all", items: rows.map(mapItem) };
}

export function getWorkItem(user, itemId) {
  const row = readItem(itemId);
  if (!row) fail(404, "计划不存在");
  if (!canSee(user, row)) fail(403, "不能查看这条计划");
  return mapItem(row);
}

/** 确认后才写入。字段只收这件事、谁来做、工时、产出。 */
export function createWorkItem(user, input) {
  const kind = input.kind === "project" ? "project" : input.kind === "week" ? "week" : "";
  if (!kind) fail(400, "计划类型不正确");
  const title = clip(input.title, 80);
  if (!title) fail(400, "请写清什么事");
  const assignee = db.prepare("SELECT id, display_name FROM users WHERE id=?").get(input.assigneeId);
  if (!assignee) fail(400, "请选择谁来做");
  const hours = Number(input.hours);
  if (!Number.isFinite(hours) || hours <= 0 || hours > 200) fail(400, "请填写计划工时");
  const outputKind = OUTPUT_LABEL[input.outputKind] ? input.outputKind : "";
  if (!outputKind) fail(400, "请选择产出是方案、demo 还是功能");
  const outputText = clip(input.outputText, 200);
  if (!outputText) fail(400, "请写产出结果是什么");
  let weekKey = "";
  let projectName = "";
  if (kind === "week") {
    weekKey = input.weekKey || currentWeekKey();
    if (!describeWeek(weekKey)) fail(400, "周次不正确");
  } else {
    projectName = clip(input.projectName, 80);
    if (!projectName) fail(400, "请写所属项目");
  }
  const t = nowIso();
  const itemId = id("wp");
  db.prepare(
    `INSERT INTO work_items(
      id, kind, week_key, project_name, title, assignee_id, assignee_name, created_by,
      hours, output_kind, output_text, status, result_url, created_at, updated_at
    ) VALUES(?,?,?,?,?,?,?,?,?,?,?, 'open', '', ?, ?)`
  ).run(
    itemId,
    kind,
    weekKey,
    projectName,
    title,
    assignee.id,
    assignee.display_name || "",
    user.id,
    Math.round(hours * 10) / 10,
    outputKind,
    outputText,
    t,
    t
  );
  return getWorkItem(user, itemId);
}

export function saveWorkFile(user, itemId, file) {
  const row = readItem(itemId);
  if (!row) fail(404, "计划不存在");
  if (!canFinish(user, row)) fail(403, "不能上传到这条计划");
  if (row.status !== "open") fail(400, "完成后不能再改材料");
  if (row.output_kind !== "scheme") fail(400, "只有方案需要上传文件");
  if (!file?.buffer) fail(400, "请选择文件");
  if (!isAllowedUpload(file.originalname, file.mimetype)) fail(400, "仅支持 pdf、docx、png、jpg");
  const folder = path.join(UPLOAD_ROOT, "工作计划", sanitizeSegment(itemId, "item"));
  fs.mkdirSync(folder, { recursive: true });
  const stored = uniqueStoredName(folder, file.originalname);
  fs.writeFileSync(path.join(folder, stored), file.buffer);
  const rel = `工作计划/${sanitizeSegment(itemId, "item")}/${stored}`;
  db.prepare(
    `INSERT INTO work_files(id, item_id, original_name, stored_name, mime, size, rel_path, created_at)
     VALUES(?,?,?,?,?,?,?,?)`
  ).run(id("wpf"), itemId, file.originalname, stored, file.mimetype || "", file.size || 0, rel, nowIso());
  db.prepare("UPDATE work_items SET updated_at=? WHERE id=?").run(nowIso(), itemId);
  return getWorkItem(user, itemId);
}

export function removeWorkFile(user, fileId) {
  const file = db.prepare("SELECT * FROM work_files WHERE id=?").get(fileId);
  if (!file) fail(404, "文件不存在");
  const row = readItem(file.item_id);
  if (!row) fail(404, "计划不存在");
  if (!canFinish(user, row)) fail(403, "不能删除这份材料");
  if (row.status !== "open") fail(400, "完成后不能再改材料");
  try {
    const abs = absoluteFromRel(file.rel_path);
    if (fs.existsSync(abs)) fs.unlinkSync(abs);
  } catch {
    /* 磁盘上没有也继续删记录 */
  }
  db.prepare("DELETE FROM work_files WHERE id=?").run(fileId);
  return getWorkItem(user, file.item_id);
}

/** 方案必须有文件，demo 必须有代码链接，功能必须有测试地址。 */
export function completeWorkItem(user, itemId, url) {
  const row = readItem(itemId);
  if (!row) fail(404, "计划不存在");
  if (!canFinish(user, row)) fail(403, "不能完成这条计划");
  if (row.status === "done") fail(400, "已经完成");
  let result = "";
  if (row.output_kind === "scheme") {
    const count = db.prepare("SELECT COUNT(*) AS c FROM work_files WHERE item_id=?").get(itemId).c;
    if (!count) fail(400, "方案要先上传文件才能完成");
  } else if (row.output_kind === "demo") {
    result = httpUrl(url);
    if (!result) fail(400, "demo 要填写代码链接才能完成");
  } else {
    result = httpUrl(url);
    if (!result) fail(400, "功能要填写测试地址才能完成");
  }
  const t = nowIso();
  db.prepare(
    "UPDATE work_items SET status='done', result_url=?, done_at=?, updated_at=? WHERE id=?"
  ).run(result, t, t, itemId);
  return getWorkItem(user, itemId);
}

export function workFileFor(user, fileId) {
  const file = db.prepare("SELECT * FROM work_files WHERE id=?").get(fileId);
  if (!file) return null;
  const row = readItem(file.item_id);
  if (!row || !canSee(user, row)) return null;
  return {
    id: file.id,
    name: file.original_name,
    mime: file.mime,
    relPath: file.rel_path,
    preview: previewKind(file.original_name, file.mime),
  };
}
