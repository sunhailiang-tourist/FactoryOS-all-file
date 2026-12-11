/**
 * 密码哈希与会话：PBKDF2 + 按标签页 Bearer 令牌
 * 业务关联：超管/管理者/成员登录与首次改密；不同浏览器标签可登录不同账号
 * 上游：auth 路由；下游：users / sessions 表
 */
import crypto from "node:crypto";
import { db, id, nowIso } from "./db.js";

const COOKIE = "devplan_sid";
const SESSION_DAYS = 14;
const PBKDF2_ITERS = 120000;
const KEYLEN = 32;

export function hashPassword(password, salt = crypto.randomBytes(16).toString("hex")) {
  const hash = crypto.pbkdf2Sync(password, salt, PBKDF2_ITERS, KEYLEN, "sha256").toString("hex");
  return { hash, salt };
}

export function verifyPassword(password, hash, salt) {
  const again = crypto.pbkdf2Sync(password, salt, PBKDF2_ITERS, KEYLEN, "sha256").toString("hex");
  try {
    return crypto.timingSafeEqual(Buffer.from(hash, "hex"), Buffer.from(again, "hex"));
  } catch {
    return false;
  }
}

export function publicUser(row) {
  if (!row) return null;
  return {
    id: row.id,
    username: row.username,
    displayName: row.display_name,
    role: row.role,
    mustChangePassword: !!row.must_change_password,
  };
}

export function createSession(userId) {
  const sid = id("sess");
  const created = nowIso();
  const expires = new Date(Date.now() + SESSION_DAYS * 86400000).toISOString();
  db.prepare(
    "INSERT INTO sessions(id, user_id, expires_at, created_at) VALUES (?,?,?,?)"
  ).run(sid, userId, expires, created);
  return { sid, expires };
}

export function destroySession(sid) {
  if (!sid) return;
  db.prepare("DELETE FROM sessions WHERE id = ?").run(sid);
}

export function loadSessionUser(sid) {
  if (!sid) return null;
  const row = db
    .prepare(
      `SELECT u.* FROM sessions s
       JOIN users u ON u.id = s.user_id
       WHERE s.id = ? AND s.expires_at > ?`
    )
    .get(sid, nowIso());
  return row || null;
}

export function setSessionCookie(res, sid, expiresIso) {
  res.cookie(COOKIE, sid, {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    expires: new Date(expiresIso),
  });
}

export function clearSessionCookie(res) {
  res.clearCookie(COOKIE, { path: "/" });
}

function bearerSid(req) {
  const h = req.headers.authorization || req.headers.Authorization || "";
  if (typeof h === "string" && h.startsWith("Bearer ")) return h.slice(7).trim();
  // 附件预览（img/iframe）无法带 Authorization，允许短期用 query
  const q = req.query?.access_token;
  if (typeof q === "string" && q.trim()) return q.trim();
  return null;
}

export function authMiddleware(req, res, next) {
  // 只认本标签页带来的 Bearer（预览允许 access_token），不回落共享 Cookie
  const sid = bearerSid(req);
  const user = loadSessionUser(sid);
  req.sessionId = sid || null;
  req.user = user ? publicUser(user) : null;
  req.userRow = user || null;
  next();
}

export function requireAuth(req, res, next) {
  if (!req.user) return res.status(401).json({ error: "未登录" });
  if (req.user.mustChangePassword && !req.path.includes("/change-password") && !req.path.includes("/me")) {
    // allow me + change-password; others blocked by route checks
  }
  next();
}

export function requireRole(...roles) {
  return (req, res, next) => {
    if (!req.user) return res.status(401).json({ error: "未登录" });
    if (!roles.includes(req.user.role)) return res.status(403).json({ error: "权限不足" });
    next();
  };
}

export function countUsers() {
  return db.prepare("SELECT COUNT(*) AS c FROM users").get().c;
}

export { COOKIE };
