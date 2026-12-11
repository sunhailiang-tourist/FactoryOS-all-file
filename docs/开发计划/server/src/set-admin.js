/**
 * 设置/重置超管 admin（密码仅以 PBKDF2 哈希入库，不可逆）
 * 用法：node src/set-admin.js
 * 密码由环境变量 DEVPLAN_ADMIN_PASSWORD 传入，避免落盘明文。
 */
import { db, id, nowIso } from "./db.js";
import { hashPassword } from "./auth.js";

const username = "admin";
const password = process.env.DEVPLAN_ADMIN_PASSWORD;
if (!password) {
  console.error("请设置环境变量 DEVPLAN_ADMIN_PASSWORD");
  process.exit(1);
}

const { hash, salt } = hashPassword(password);
const t = nowIso();
const existing = db.prepare("SELECT id FROM users WHERE username = ?").get(username);

if (existing) {
  db.prepare(
    `UPDATE users SET password_hash=?, password_salt=?, role='superadmin',
     display_name=?, must_change_password=0, updated_at=? WHERE id=?`
  ).run(hash, salt, "超管", t, existing.id);
  console.log(`已重置超管 ${username}（仅存 hash+salt）`);
} else {
  const uid = id("user");
  db.prepare(
    `INSERT INTO users(id,username,display_name,role,password_hash,password_salt,must_change_password,created_at,updated_at)
     VALUES(?,?,?,?,?,?,0,?,?)`
  ).run(uid, username, "超管", "superadmin", hash, salt, t, t);
  console.log(`已创建超管 ${username}（仅存 hash+salt）`);
}

const row = db.prepare("SELECT username, role, password_hash, password_salt FROM users WHERE username=?").get(username);
console.log({
  username: row.username,
  role: row.role,
  hashLen: row.password_hash.length,
  saltLen: row.password_salt.length,
  plaintextInDb: false,
});
