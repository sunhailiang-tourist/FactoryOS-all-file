/**
 * 方案节点附件：按 项目名/枝名/节点名 落盘
 * 上游：路由上传；下游：data/uploads 目录
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { db, id, nowIso } from "./db.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../..");
export const UPLOAD_ROOT = path.join(ROOT, "data", "uploads");

fs.mkdirSync(UPLOAD_ROOT, { recursive: true });

db.exec(`
CREATE TABLE IF NOT EXISTS node_files (
  id TEXT PRIMARY KEY,
  project_id TEXT NOT NULL,
  branch_id TEXT NOT NULL,
  node_id TEXT NOT NULL,
  task_id TEXT,
  original_name TEXT NOT NULL,
  stored_name TEXT NOT NULL,
  mime TEXT NOT NULL DEFAULT '',
  size INTEGER NOT NULL DEFAULT 0,
  rel_path TEXT NOT NULL,
  created_at TEXT NOT NULL
);
`);

const ALLOWED_EXT = new Set([".pdf", ".docx", ".png", ".jpg", ".jpeg"]);
const ALLOWED_MIME = new Set([
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "image/png",
  "image/jpeg",
  "image/jpg",
]);

export function sanitizeSegment(name, fallback = "未命名") {
  const raw = String(name || "")
    .trim()
    .replace(/[\\/:*?"<>|\u0000-\u001f]/g, "_")
    .replace(/\s+/g, " ")
    .slice(0, 80);
  return raw || fallback;
}

export function extOf(name = "") {
  const i = name.lastIndexOf(".");
  return i >= 0 ? name.slice(i).toLowerCase() : "";
}

export function isAllowedUpload(originalName, mime) {
  const ext = extOf(originalName);
  if (!ALLOWED_EXT.has(ext)) return false;
  if (mime && ALLOWED_MIME.has(mime)) return true;
  // 部分浏览器对 docx/pdf 的 mime 不稳定，按扩展名放行
  return [".pdf", ".docx", ".png", ".jpg", ".jpeg"].includes(ext);
}

export function previewKind(name, mime = "") {
  const ext = extOf(name);
  if (ext === ".pdf" || mime === "application/pdf") return "pdf";
  if (ext === ".docx" || mime.includes("wordprocessingml")) return "docx";
  if ([".png", ".jpg", ".jpeg"].includes(ext) || mime.startsWith("image/")) return "image";
  return "other";
}

export function mapNodeFile(row) {
  return {
    id: row.id,
    projectId: row.project_id,
    branchId: row.branch_id,
    nodeId: row.node_id,
    taskId: row.task_id,
    name: row.original_name,
    storedName: row.stored_name,
    mime: row.mime,
    size: row.size,
    relPath: row.rel_path,
    preview: previewKind(row.original_name, row.mime),
    createdAt: row.created_at,
    url: `/api/node-files/${row.id}/content`,
  };
}

export function folderFor(projectName, branchName, nodeName) {
  const segments = [
    sanitizeSegment(projectName, "项目"),
    sanitizeSegment(branchName, "分枝"),
    sanitizeSegment(nodeName, "节点"),
  ];
  const abs = path.join(UPLOAD_ROOT, ...segments);
  fs.mkdirSync(abs, { recursive: true });
  return { abs, rel: segments.join("/") };
}

export function absoluteFromRel(relPath) {
  const cleaned = String(relPath || "")
    .split(/[/\\]+/)
    .filter(Boolean)
    .map((s) => sanitizeSegment(s, "_"));
  if (!cleaned.length) throw new Error("无效路径");
  const abs = path.resolve(UPLOAD_ROOT, ...cleaned);
  if (!abs.startsWith(path.resolve(UPLOAD_ROOT) + path.sep) && abs !== path.resolve(UPLOAD_ROOT)) {
    throw new Error("非法路径");
  }
  return abs;
}

export function listNodeFiles(nodeId) {
  return db
    .prepare("SELECT * FROM node_files WHERE node_id=? ORDER BY created_at DESC")
    .all(nodeId)
    .map(mapNodeFile);
}

export function getNodeFile(fileId) {
  const row = db.prepare("SELECT * FROM node_files WHERE id=?").get(fileId);
  return row ? mapNodeFile(row) : null;
}

export function saveNodeFileMeta({
  projectId,
  branchId,
  nodeId,
  taskId,
  originalName,
  storedName,
  mime,
  size,
  relPath,
}) {
  const fid = id("file");
  const t = nowIso();
  db.prepare(
    `INSERT INTO node_files(id,project_id,branch_id,node_id,task_id,original_name,stored_name,mime,size,rel_path,created_at)
     VALUES(?,?,?,?,?,?,?,?,?,?,?)`
  ).run(
    fid,
    projectId,
    branchId,
    nodeId,
    taskId || null,
    originalName,
    storedName,
    mime || "",
    size || 0,
    relPath,
    t
  );
  return getNodeFile(fid);
}

export function deleteNodeFile(fileId) {
  const row = db.prepare("SELECT * FROM node_files WHERE id=?").get(fileId);
  if (!row) return null;
  try {
    const abs = absoluteFromRel(row.rel_path);
    if (fs.existsSync(abs)) fs.unlinkSync(abs);
  } catch {
    /* 文件缺失也删库 */
  }
  db.prepare("DELETE FROM node_files WHERE id=?").run(fileId);
  return mapNodeFile(row);
}

export function uniqueStoredName(dirAbs, originalName) {
  const ext = extOf(originalName);
  const base = sanitizeSegment(path.basename(originalName, ext), "file");
  let name = `${base}${ext}`;
  let n = 1;
  while (fs.existsSync(path.join(dirAbs, name))) {
    name = `${base}_${n}${ext}`;
    n += 1;
  }
  return name;
}
