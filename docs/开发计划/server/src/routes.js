/**
 * REST API：auth / users / projects / branches / weekly / assists / tasks / stats
 * 业务关联：宫格进项目 → 成长树 → 周计划/@ → 任务时间线
 */
import { Router } from "express";
import {
  hashPassword,
  verifyPassword,
  createSession,
  destroySession,
  clearSessionCookie,
  publicUser,
  requireAuth,
  requireRole,
  countUsers,
} from "./auth.js";
import { attachAuditActor, listAuditEvents, markAudit } from "./audit.js";
import {
  acceptDuty,
  closeBranchDuties,
  confirmDuty,
  createMentionDuty,
  finishDuty,
  listDuties,
  notifyBranchPending,
  openDuty,
  rejectDuty,
  subscribeDuty,
  syncTaskDuties,
  unsubscribeDuty,
} from "./duty.js";
import { db, id, nowIso } from "./db.js";
import {
  mapBranch,
  mapBranchLink,
  mapScenarioInterface,
  mapProject,
  mapWeekly,
  mapAssist,
  mapTask,
  weekKeyOf,
  todayYmd,
} from "./mappers.js";
import { computeContribution, computeWeightLedger } from "./contrib.js";
import multer from "multer";
import path from "node:path";
import fs from "node:fs";
import {
  folderFor,
  isAllowedUpload,
  uniqueStoredName,
  saveNodeFileMeta,
  listNodeFiles,
  getNodeFile,
  deleteNodeFile,
  absoluteFromRel,
} from "./uploads.js";
import {
  completeWorkItem,
  createWorkItem,
  getWorkItem,
  listProjects,
  listWeek,
  removeWorkFile,
  saveWorkFile,
  workFileFor,
} from "./workplan.js";

const router = Router();
const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: 20 * 1024 * 1024 },
});

function body(req) {
  return req.body || {};
}

function managerOrSuper(user) {
  return user && (user.role === "manager" || user.role === "superadmin");
}

/* ——— Health / bootstrap ——— */
router.get("/health", (_req, res) => {
  res.json({ ok: true, users: countUsers(), time: nowIso() });
});

router.get("/bootstrap", (req, res) => {
  res.json({
    needsSetup: countUsers() === 0,
    me: req.user,
  });
});

/* ——— Auth ——— */
router.post("/auth/setup", (req, res) => {
  if (countUsers() > 0) return res.status(400).json({ error: "已初始化" });
  const { username, password, displayName } = body(req);
  if (!username || !password) return res.status(400).json({ error: "用户名与密码必填" });
  const { hash, salt } = hashPassword(password);
  const uid = id("user");
  const t = nowIso();
  attachAuditActor({
    id: uid,
    username: username.trim(),
    displayName: displayName || username.trim(),
    role: "superadmin",
  });
  db.prepare(
    `INSERT INTO users(id,username,display_name,role,password_hash,password_salt,must_change_password,created_at,updated_at)
     VALUES(?,?,?,?,?,?,0,?,?)`
  ).run(uid, username.trim(), displayName || username.trim(), "superadmin", hash, salt, t, t);
  const { sid } = createSession(uid);
  clearSessionCookie(res);
  const user = publicUser(db.prepare("SELECT * FROM users WHERE id=?").get(uid));
  res.json({ user, token: sid });
});

router.post("/auth/login", (req, res) => {
  const { username, password } = body(req);
  const row = db.prepare("SELECT * FROM users WHERE username = ?").get((username || "").trim());
  if (!row || !verifyPassword(password || "", row.password_hash, row.password_salt)) {
    return res.status(401).json({ error: "用户名或密码错误" });
  }
  attachAuditActor(publicUser(row));
  const { sid } = createSession(row.id);
  clearSessionCookie(res);
  res.json({ user: publicUser(row), token: sid });
});

router.post("/auth/logout", requireAuth, (req, res) => {
  destroySession(req.sessionId);
  clearSessionCookie(res);
  res.json({ ok: true });
});

router.get("/auth/me", (req, res) => {
  res.json({ user: req.user });
});

router.post("/auth/change-password", requireAuth, (req, res) => {
  const { currentPassword, newPassword } = body(req);
  if (!newPassword || newPassword.length < 6) {
    return res.status(400).json({ error: "新密码至少 6 位" });
  }
  const row = req.userRow;
  if (!row.must_change_password) {
    if (!verifyPassword(currentPassword || "", row.password_hash, row.password_salt)) {
      return res.status(401).json({ error: "当前密码不正确" });
    }
  }
  const { hash, salt } = hashPassword(newPassword);
  markAudit("修改了登录密码");
  db.prepare(
    "UPDATE users SET password_hash=?, password_salt=?, must_change_password=0, updated_at=? WHERE id=?"
  ).run(hash, salt, nowIso(), row.id);
  res.json({ ok: true, user: publicUser(db.prepare("SELECT * FROM users WHERE id=?").get(row.id)) });
});

/* ——— Users ——— */
router.get("/users", requireAuth, (_req, res) => {
  const rows = db
    .prepare("SELECT id, username, display_name, role, must_change_password, created_at FROM users ORDER BY created_at")
    .all()
    .map((r) => ({
      id: r.id,
      username: r.username,
      displayName: r.display_name,
      role: r.role,
      mustChangePassword: !!r.must_change_password,
      createdAt: r.created_at,
    }));
  res.json({ users: rows });
});

router.post("/users", requireAuth, requireRole("superadmin", "manager"), (req, res) => {
  const { username, password, displayName, role } = body(req);
  const r = role || "member";
  if (!["manager", "member"].includes(r) && req.user.role !== "superadmin") {
    return res.status(403).json({ error: "不可创建该角色" });
  }
  if (r === "superadmin" && req.user.role !== "superadmin") {
    return res.status(403).json({ error: "仅超管可建超管" });
  }
  if (!username || !password) return res.status(400).json({ error: "用户名与密码必填" });
  const exists = db.prepare("SELECT id FROM users WHERE username=?").get(username.trim());
  if (exists) return res.status(409).json({ error: "用户名已存在" });
  const { hash, salt } = hashPassword(password);
  const uid = id("user");
  const t = nowIso();
  db.prepare(
    `INSERT INTO users(id,username,display_name,role,password_hash,password_salt,must_change_password,created_at,updated_at)
     VALUES(?,?,?,?,?,?,1,?,?)`
  ).run(uid, username.trim(), displayName || username.trim(), r === "superadmin" ? "superadmin" : r, hash, salt, t, t);
  res.status(201).json({
    user: publicUser(db.prepare("SELECT * FROM users WHERE id=?").get(uid)),
  });
});

router.patch("/users/:id", requireAuth, requireRole("superadmin"), (req, res) => {
  const row = db.prepare("SELECT * FROM users WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "用户不存在" });
  const { displayName, role, password, username } = body(req);
  let nextRole = role != null ? role : row.role;
  if (!["superadmin", "manager", "member"].includes(nextRole)) {
    return res.status(400).json({ error: "角色无效" });
  }
  if (row.id === req.user.id && nextRole !== "superadmin") {
    return res.status(400).json({ error: "不能取消自己的超管身份" });
  }
  const nextName = displayName != null ? String(displayName).trim() : row.display_name;
  const nextUser = username != null ? String(username).trim() : row.username;
  if (!nextUser) return res.status(400).json({ error: "用户名必填" });
  if (nextUser !== row.username) {
    const clash = db.prepare("SELECT id FROM users WHERE username=? AND id!=?").get(nextUser, row.id);
    if (clash) return res.status(409).json({ error: "用户名已存在" });
  }
  const t = nowIso();
  if (password) {
    if (String(password).length < 6) return res.status(400).json({ error: "新密码至少 6 位" });
    const { hash, salt } = hashPassword(password);
    db.prepare(
      `UPDATE users SET username=?, display_name=?, role=?, password_hash=?, password_salt=?,
       must_change_password=1, updated_at=? WHERE id=?`
    ).run(nextUser, nextName || nextUser, nextRole, hash, salt, t, row.id);
  } else {
    db.prepare(
      `UPDATE users SET username=?, display_name=?, role=?, updated_at=? WHERE id=?`
    ).run(nextUser, nextName || nextUser, nextRole, t, row.id);
  }
  res.json({ user: publicUser(db.prepare("SELECT * FROM users WHERE id=?").get(row.id)) });
});

router.delete("/users/:id", requireAuth, requireRole("superadmin"), (req, res) => {
  const row = db.prepare("SELECT * FROM users WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "用户不存在" });
  if (row.id === req.user.id) return res.status(400).json({ error: "不能删除自己" });
  const supers = db.prepare("SELECT COUNT(*) AS c FROM users WHERE role='superadmin'").get().c;
  if (row.role === "superadmin" && supers <= 1) {
    return res.status(400).json({ error: "至少保留一名超管" });
  }
  db.prepare("DELETE FROM sessions WHERE user_id=?").run(row.id);
  db.prepare("DELETE FROM users WHERE id=?").run(row.id);
  res.json({ ok: true });
});

/* ——— Projects（九宫格） ——— */
router.get("/projects", requireAuth, (_req, res) => {
  const projects = db.prepare("SELECT * FROM projects ORDER BY created_at").all().map((p) => {
    const taskCount = db.prepare("SELECT COUNT(*) AS c FROM tasks WHERE project_id=?").get(p.id).c;
    const branchCount = db.prepare("SELECT COUNT(*) AS c FROM branches WHERE project_id=?").get(p.id).c;
    const delayed = db
      .prepare(
        `SELECT COUNT(*) AS c FROM tasks WHERE project_id=? AND sealed=0 AND nodes_json LIKE '%"status":"delayed"%'`
      )
      .get(p.id).c;
    let pulse = { label: "待开始", pill: "pill-pending" };
    if (delayed) pulse = { label: "有延期", pill: "pill-delayed" };
    else if (branchCount || taskCount) pulse = { label: "进行中", pill: "pill-active" };
    return mapProject(p, { taskCount, branchCount, pulse });
  });
  res.json({ projects, max: 16 });
});

router.post("/projects", requireAuth, requireRole("superadmin", "manager"), (req, res) => {
  const count = db.prepare("SELECT COUNT(*) AS c FROM projects").get().c;
  if (count >= 16) return res.status(400).json({ error: "最多 16 个项目（4×4）" });
  const { name, summary } = body(req);
  if (!name?.trim()) return res.status(400).json({ error: "项目名称必填" });
  const pid = id("proj");
  const t = nowIso();
  db.prepare(
    "INSERT INTO projects(id,name,summary,created_at,updated_at) VALUES(?,?,?,?,?)"
  ).run(pid, name.trim(), summary || "", t, t);
  // 默认根枝
  const rootId = id("br");
  db.prepare(
    `INSERT INTO branches(id,project_id,parent_id,title,scenario,value_score,estimate_days,estimate_cost,owner_user_id,quality_bar,status,note,created_at,updated_at)
     VALUES(?,?,NULL,?,?,3,0,0,?,?, 'approved', '',?,?)`
  ).run(rootId, pid, name.trim(), "项目根", req.user.id, "可用", t, t);
  db.prepare("UPDATE branches SET approved_at=?, approved_by=? WHERE id=?").run(t, req.user.id, rootId);
  res.status(201).json({ project: mapProject(db.prepare("SELECT * FROM projects WHERE id=?").get(pid)) });
});

router.patch("/projects/:id", requireAuth, requireRole("superadmin", "manager"), (req, res) => {
  const p = db.prepare("SELECT * FROM projects WHERE id=?").get(req.params.id);
  if (!p) return res.status(404).json({ error: "项目不存在" });
  const { name, summary } = body(req);
  const t = nowIso();
  db.prepare("UPDATE projects SET name=?, summary=?, updated_at=? WHERE id=?").run(
    name?.trim() || p.name,
    summary != null ? summary : p.summary,
    t,
    p.id
  );
  res.json({ project: mapProject(db.prepare("SELECT * FROM projects WHERE id=?").get(p.id)) });
});

router.delete("/projects/:id", requireAuth, requireRole("superadmin"), (req, res) => {
  db.prepare("DELETE FROM projects WHERE id=?").run(req.params.id);
  res.json({ ok: true });
});

/* ——— Branches（成长树） ——— */
function buildTree(flat) {
  const map = new Map(flat.map((b) => [b.id, { ...mapBranch(b), children: [] }]));
  const roots = [];
  for (const node of map.values()) {
    if (node.parentId && map.has(node.parentId)) map.get(node.parentId).children.push(node);
    else roots.push(node);
  }
  const bySort = (a, b) =>
    (a.sortOrder || 0) - (b.sortOrder || 0) || String(a.createdAt).localeCompare(String(b.createdAt));
  const sortNodes = (nodes) => {
    nodes.sort(bySort);
    for (const n of nodes) sortNodes(n.children);
  };
  sortNodes(roots);
  return roots;
}

function interfacesOf(linkId) {
  return db
    .prepare("SELECT * FROM scenario_interfaces WHERE link_id=? ORDER BY sort_order, created_at")
    .all(linkId)
    .map(mapScenarioInterface);
}

function activeLinks(projectId) {
  return db
    .prepare("SELECT * FROM branch_links WHERE project_id=? AND status='active' ORDER BY created_at")
    .all(projectId)
    .map((row) => mapBranchLink(row, interfacesOf(row.id)));
}

function explainText(relation, reason) {
  const rel = String(relation || "").trim();
  const why = String(reason || "").trim();
  if (rel.length < 8) return "业务关系至少 8 个字";
  if (why.length < 8) return "原因至少 8 个字";
  return "";
}

function interfaceNoteOk(note) {
  return String(note || "").trim().length >= 8;
}

router.get("/projects/:projectId/branches", requireAuth, (req, res) => {
  const flat = db
    .prepare("SELECT * FROM branches WHERE project_id=? ORDER BY sort_order, created_at")
    .all(req.params.projectId);
  res.json({
    branches: flat.map(mapBranch),
    tree: buildTree(flat),
    links: activeLinks(req.params.projectId),
  });
});

router.put("/projects/:projectId/branch-order", requireAuth, (req, res) => {
  const project = db.prepare("SELECT id FROM projects WHERE id=?").get(req.params.projectId);
  if (!project) return res.status(404).json({ error: "项目不存在" });
  const { parentId = null, ids } = body(req);
  if (!Array.isArray(ids) || !ids.length) return res.status(400).json({ error: "缺少顺序" });
  const siblings = parentId
    ? db.prepare("SELECT id FROM branches WHERE project_id=? AND parent_id=?").all(project.id, parentId)
    : db.prepare("SELECT id FROM branches WHERE project_id=? AND parent_id IS NULL").all(project.id);
  const allowed = new Set(siblings.map((s) => s.id));
  if (ids.length !== allowed.size || ids.some((bid) => !allowed.has(bid))) {
    return res.status(400).json({ error: "只能调整同一父节点下的左右顺序" });
  }
  const t = nowIso();
  const upd = db.prepare("UPDATE branches SET sort_order=?, updated_at=? WHERE id=?");
  db.transaction(() => {
    ids.forEach((bid, i) => upd.run(i, t, bid));
  })();
  res.json({ ok: true });
});

router.post("/projects/:projectId/branches", requireAuth, (req, res) => {
  const project = db.prepare("SELECT * FROM projects WHERE id=?").get(req.params.projectId);
  if (!project) return res.status(404).json({ error: "项目不存在" });
  const b = body(req);
  const bid = id("br");
  const t = nowIso();
  const parentId = b.parentId || null;
  const maxRow = parentId
    ? db.prepare("SELECT COALESCE(MAX(sort_order), -1) AS m FROM branches WHERE project_id=? AND parent_id=?").get(project.id, parentId)
    : db.prepare("SELECT COALESCE(MAX(sort_order), -1) AS m FROM branches WHERE project_id=? AND parent_id IS NULL").get(project.id);
  db.prepare(
    `INSERT INTO branches(id,project_id,parent_id,title,scenario,value_score,estimate_days,estimate_cost,owner_user_id,quality_bar,status,note,sort_order,created_at,updated_at)
     VALUES(?,?,?,?,?,?,?,?,?,?, 'draft',?,?,?,?)`
  ).run(
    bid,
    project.id,
    parentId,
    String(b.title || "新枝").trim() || "新枝",
    String(b.scenario || "").trim(),
    0,
    0,
    0,
    null,
    "可用",
    String(b.note || "").trim(),
    (maxRow?.m ?? -1) + 1,
    t,
    t
  );
  const created = mapBranch(db.prepare("SELECT * FROM branches WHERE id=?").get(bid));
  notifyBranchPending(created, req.user.id);
  res.status(201).json({ branch: created });
});

router.patch("/branches/:id", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM branches WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "枝不存在" });
  const b = body(req);
  const t = nowIso();
  db.prepare(
    `UPDATE branches SET
      title=?, scenario=?, value_score=?, estimate_days=?, estimate_cost=?,
      owner_user_id=?, quality_bar=?, note=?, offset_x=?, updated_at=?
     WHERE id=?`
  ).run(
    b.title != null ? b.title : row.title,
    b.scenario != null ? b.scenario : row.scenario,
    b.valueScore != null ? Number(b.valueScore) : row.value_score,
    b.estimateDays != null ? Number(b.estimateDays) : row.estimate_days,
    b.estimateCost != null ? Number(b.estimateCost) : row.estimate_cost,
    b.ownerUserId != null ? b.ownerUserId : row.owner_user_id,
    b.qualityBar != null ? b.qualityBar : row.quality_bar,
    b.note != null ? b.note : row.note,
    b.offsetX != null && Number.isFinite(Number(b.offsetX)) ? Number(b.offsetX) : row.offset_x || 0,
    t,
    row.id
  );
  res.json({ branch: mapBranch(db.prepare("SELECT * FROM branches WHERE id=?").get(row.id)) });
});

router.post("/branches/:id/approve", requireAuth, requireRole("superadmin"), (req, res) => {
  const row = db.prepare("SELECT * FROM branches WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "枝不存在" });
  if (!String(row.title || "").trim()) return res.status(400).json({ error: "请先写标题" });
  if (!String(row.scenario || "").trim()) return res.status(400).json({ error: "请先写这个分支做什么" });
  if (!String(row.note || "").trim()) return res.status(400).json({ error: "请先写为什么要新增这个分支" });
  const t = nowIso();
  db.prepare(
    "UPDATE branches SET status='approved', approved_at=?, approved_by=?, updated_at=? WHERE id=?"
  ).run(t, req.user.id, t, row.id);
  closeBranchDuties(row.id);
  res.json({ branch: mapBranch(db.prepare("SELECT * FROM branches WHERE id=?").get(row.id)) });
});

router.delete("/branches/:id", requireAuth, requireRole("superadmin", "manager"), (req, res) => {
  const row = db.prepare("SELECT * FROM branches WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "枝不存在" });
  if (!row.parent_id) {
    const roots = db
      .prepare("SELECT COUNT(*) AS c FROM branches WHERE project_id=? AND parent_id IS NULL")
      .get(row.project_id).c;
    if (roots <= 1) return res.status(400).json({ error: "至少保留一个根节点" });
  }
  closeBranchDuties(row.id);
  db.prepare("DELETE FROM branches WHERE id=?").run(row.id);
  res.json({ ok: true });
});

router.post("/projects/:projectId/branch-links", requireAuth, (req, res) => {
  const project = db.prepare("SELECT id FROM projects WHERE id=?").get(req.params.projectId);
  if (!project) return res.status(404).json({ error: "项目不存在" });
  const b = body(req);
  const err = explainText(b.relation, b.reason);
  if (err) return res.status(400).json({ error: err });
  if (!b.fromId || !b.toId || b.fromId === b.toId) {
    return res.status(400).json({ error: "请在两个不同模块之间拉关系" });
  }
  const from = db.prepare("SELECT id FROM branches WHERE id=? AND project_id=?").get(b.fromId, project.id);
  const to = db.prepare("SELECT id FROM branches WHERE id=? AND project_id=?").get(b.toId, project.id);
  if (!from || !to) return res.status(404).json({ error: "模块不存在" });
  const lid = id("lnk");
  const t = nowIso();
  const title = String(b.title || "").trim() || String(b.relation).trim().slice(0, 24);
  db.prepare(
    `INSERT INTO branch_links(id,project_id,from_id,to_id,title,relation,reason,status,created_by,created_at)
     VALUES(?,?,?,?,?,?,?, 'active',?,?)`
  ).run(
    lid,
    project.id,
    b.fromId,
    b.toId,
    title,
    String(b.relation).trim(),
    String(b.reason).trim(),
    req.user.id,
    t
  );
  const link = mapBranchLink(db.prepare("SELECT * FROM branch_links WHERE id=?").get(lid), []);
  res.status(201).json({ link, links: activeLinks(project.id) });
});

router.patch("/branch-links/:id", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM branch_links WHERE id=?").get(req.params.id);
  if (!row || row.status !== "active") return res.status(404).json({ error: "场景不存在" });
  const b = body(req);
  const relation = b.relation != null ? String(b.relation).trim() : row.relation;
  const reason = b.reason != null ? String(b.reason).trim() : row.reason;
  const title =
    b.title != null ? String(b.title).trim() || relation.slice(0, 24) : row.title || relation.slice(0, 24);
  if (relation.length < 8) return res.status(400).json({ error: "业务关系至少 8 个字" });
  if (reason.length < 8) return res.status(400).json({ error: "原因至少 8 个字" });
  db.prepare("UPDATE branch_links SET title=?, relation=?, reason=? WHERE id=?").run(title, relation, reason, row.id);
  const link = mapBranchLink(db.prepare("SELECT * FROM branch_links WHERE id=?").get(row.id), interfacesOf(row.id));
  res.json({ link, links: activeLinks(row.project_id) });
});

router.post("/branch-links/:id/interfaces", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM branch_links WHERE id=?").get(req.params.id);
  if (!row || row.status !== "active") return res.status(404).json({ error: "场景不存在" });
  const b = body(req);
  const apiKey = String(b.apiKey || "").trim();
  const note = String(b.note || "").trim();
  if (!apiKey) return res.status(400).json({ error: "接口标识必填" });
  if (!interfaceNoteOk(note)) return res.status(400).json({ error: "接口注释至少 8 个字" });
  const dup = db
    .prepare("SELECT id FROM scenario_interfaces WHERE link_id=? AND api_key=?")
    .get(row.id, apiKey);
  if (dup) return res.status(400).json({ error: "该场景下已有同名接口" });
  const max = db.prepare("SELECT COALESCE(MAX(sort_order), -1) AS m FROM scenario_interfaces WHERE link_id=?").get(row.id);
  const iid = id("api");
  const t = nowIso();
  db.prepare(
    `INSERT INTO scenario_interfaces(id,link_id,api_key,note,sort_order,created_by,created_at)
     VALUES(?,?,?,?,?,?,?)`
  ).run(iid, row.id, apiKey, note, (max?.m ?? -1) + 1, req.user.id, t);
  const link = mapBranchLink(row, interfacesOf(row.id));
  res.status(201).json({ link, links: activeLinks(row.project_id), interface: mapScenarioInterface(db.prepare("SELECT * FROM scenario_interfaces WHERE id=?").get(iid)) });
});

router.delete("/branch-links/:linkId/interfaces/:id", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM branch_links WHERE id=?").get(req.params.linkId);
  if (!row || row.status !== "active") return res.status(404).json({ error: "场景不存在" });
  const iface = db.prepare("SELECT * FROM scenario_interfaces WHERE id=? AND link_id=?").get(req.params.id, row.id);
  if (!iface) return res.status(404).json({ error: "接口不存在" });
  db.prepare("DELETE FROM scenario_interfaces WHERE id=?").run(iface.id);
  const link = mapBranchLink(row, interfacesOf(row.id));
  res.json({ link, links: activeLinks(row.project_id) });
});

router.post("/branch-links/:id/remove", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM branch_links WHERE id=?").get(req.params.id);
  if (!row || row.status !== "active") return res.status(404).json({ error: "场景不存在" });
  const b = body(req);
  const err = explainText(b.relation, b.reason);
  if (err) return res.status(400).json({ error: err });
  const t = nowIso();
  db.prepare(
    `UPDATE branch_links
     SET status='removed', remove_relation=?, remove_reason=?, removed_by=?, removed_at=?
     WHERE id=?`
  ).run(String(b.relation).trim(), String(b.reason).trim(), req.user.id, t, row.id);
  res.json({ ok: true, links: activeLinks(row.project_id) });
});

/* ——— Weekly ——— */
router.get("/branches/:branchId/weekly", requireAuth, (req, res) => {
  const rows = db
    .prepare("SELECT * FROM weekly_plans WHERE branch_id=? ORDER BY week_key DESC")
    .all(req.params.branchId)
    .map(mapWeekly);
  res.json({ plans: rows, currentWeek: weekKeyOf() });
});

router.put("/branches/:branchId/weekly/:weekKey", requireAuth, (req, res) => {
  const branch = db.prepare("SELECT * FROM branches WHERE id=?").get(req.params.branchId);
  if (!branch) return res.status(404).json({ error: "枝不存在" });
  if (branch.status !== "approved") return res.status(400).json({ error: "超管确认后才能写周计划" });
  const b = body(req);
  const t = nowIso();
  const existing = db
    .prepare("SELECT * FROM weekly_plans WHERE branch_id=? AND week_key=?")
    .get(branch.id, req.params.weekKey);
  const goals = Array.isArray(b.goals) ? b.goals : existing ? JSON.parse(existing.goals_json) : [];
  if (existing) {
    db.prepare(
      `UPDATE weekly_plans SET goals_json=?, result_summary=?, result_quality=?, owner_user_id=?, updated_at=? WHERE id=?`
    ).run(
      JSON.stringify(goals),
      b.resultSummary != null ? b.resultSummary : existing.result_summary,
      b.resultQuality !== undefined ? b.resultQuality : existing.result_quality,
      b.ownerUserId || existing.owner_user_id || req.user.id,
      t,
      existing.id
    );
    return res.json({ plan: mapWeekly(db.prepare("SELECT * FROM weekly_plans WHERE id=?").get(existing.id)) });
  }
  const wid = id("wk");
  db.prepare(
    `INSERT INTO weekly_plans(id,branch_id,week_key,owner_user_id,goals_json,result_summary,result_quality,created_at,updated_at)
     VALUES(?,?,?,?,?,?,?,?,?)`
  ).run(
    wid,
    branch.id,
    req.params.weekKey,
    b.ownerUserId || branch.owner_user_id || req.user.id,
    JSON.stringify(goals),
    b.resultSummary || "",
    b.resultQuality || null,
    t,
    t
  );
  res.status(201).json({ plan: mapWeekly(db.prepare("SELECT * FROM weekly_plans WHERE id=?").get(wid)) });
});

/* ——— Assists ——— */
router.get("/assists/mine", requireAuth, (req, res) => {
  const rows = db
    .prepare("SELECT * FROM assists WHERE to_user_id=? AND status='open' ORDER BY created_at DESC")
    .all(req.user.id)
    .map(mapAssist);
  res.json({ assists: rows });
});

router.post("/assists", requireAuth, (req, res) => {
  const b = body(req);
  if (!b.toUserId || !b.branchId || !b.content?.trim()) {
    return res.status(400).json({ error: "协助对象、枝、内容必填" });
  }
  const aid = id("as");
  const t = nowIso();
  db.prepare(
    `INSERT INTO assists(id,from_user_id,to_user_id,branch_id,weekly_plan_id,content,due_date,status,created_at,updated_at)
     VALUES(?,?,?,?,?,?,?,'open',?,?)`
  ).run(
    aid,
    req.user.id,
    b.toUserId,
    b.branchId,
    b.weeklyPlanId || null,
    b.content.trim(),
    b.dueDate || null,
    t,
    t
  );
  const assist = mapAssist(db.prepare("SELECT * FROM assists WHERE id=?").get(aid));
  createMentionDuty(assist, req.user.id);
  res.status(201).json({ assist });
});

router.patch("/assists/:id", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM assists WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "不存在" });
  if (row.to_user_id !== req.user.id && !managerOrSuper(req.user)) {
    return res.status(403).json({ error: "权限不足" });
  }
  const { status } = body(req);
  db.prepare("UPDATE assists SET status=?, updated_at=? WHERE id=?").run(
    status || row.status,
    nowIso(),
    row.id
  );
  res.json({ assist: mapAssist(db.prepare("SELECT * FROM assists WHERE id=?").get(row.id)) });
});

/* ——— Tasks（时间线 · 规则保留 + branchId） ——— */
router.get("/projects/:projectId/tasks", requireAuth, (req, res) => {
  const { branchId } = req.query;
  let rows;
  if (branchId) {
    rows = db
      .prepare("SELECT * FROM tasks WHERE project_id=? AND branch_id=? ORDER BY created_at")
      .all(req.params.projectId, branchId);
  } else {
    rows = db
      .prepare("SELECT * FROM tasks WHERE project_id=? ORDER BY created_at")
      .all(req.params.projectId);
  }
  res.json({ tasks: rows.map(mapTask) });
});

function validateTaskDates(startDate, endDate) {
  if (!startDate) return "开始时间必填";
  if (!endDate) return "结束时间必填";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(startDate) || !/^\d{4}-\d{2}-\d{2}$/.test(endDate)) {
    return "开始/结束时间格式须为 YYYY-MM-DD";
  }
  if (endDate < startDate) return "结束时间不能早于开始时间";
  return null;
}

router.post("/projects/:projectId/tasks", requireAuth, (req, res) => {
  const b = body(req);
  if (!b.title?.trim()) return res.status(400).json({ error: "任务标题必填" });
  if (!b.branchId) return res.status(400).json({ error: "任务必须挂在当前枝上" });
  const branch = db
    .prepare("SELECT id, status FROM branches WHERE id=? AND project_id=?")
    .get(b.branchId, req.params.projectId);
  if (!branch) return res.status(400).json({ error: "挂载枝不存在或不属于本项目" });
  if (branch.status !== "approved") return res.status(400).json({ error: "超管确认后，这个分支才能挂任务" });
  const startDate = String(b.startDate || "").trim();
  const endDate = String(b.endDate || "").trim();
  const dateErr = validateTaskDates(startDate, endDate);
  if (dateErr) return res.status(400).json({ error: dateErr });
  const tid = id("task");
  const t = nowIso();
  const nodes = Array.isArray(b.nodes) ? b.nodes : [];
  db.prepare(
    `INSERT INTO tasks(id,project_id,branch_id,title,description,start_date,end_date,sealed,nodes_json,created_at,updated_at)
     VALUES(?,?,?,?,?,?,?,0,?,?,?)`
  ).run(
    tid,
    req.params.projectId,
    b.branchId,
    b.title.trim(),
    b.description || "",
    startDate,
    endDate,
    JSON.stringify(nodes),
    t,
    t
  );
  const created = mapTask(db.prepare("SELECT * FROM tasks WHERE id=?").get(tid));
  for (const n of created.nodes || []) {
    db.prepare("UPDATE node_files SET task_id=? WHERE node_id=? AND (task_id IS NULL OR task_id='')").run(
      tid,
      n.id
    );
    const files = listNodeFiles(n.id);
    if (files.length) {
      n.files = files;
    }
  }
  if ((created.nodes || []).some((n) => (n.files || []).length)) {
    db.prepare("UPDATE tasks SET nodes_json=?, updated_at=? WHERE id=?").run(
      JSON.stringify(created.nodes),
      nowIso(),
      tid
    );
  }
  const fresh = mapTask(db.prepare("SELECT * FROM tasks WHERE id=?").get(tid));
  syncTaskDuties([], fresh, req.user.id);
  res.status(201).json({ task: fresh });
});

router.put("/tasks/:id", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM tasks WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "任务不存在" });
  const b = body(req);
  const t = nowIso();
  const startDate = b.startDate !== undefined ? String(b.startDate || "").trim() : row.start_date || "";
  const endDate = b.endDate !== undefined ? String(b.endDate || "").trim() : row.end_date || "";
  if (b.startDate !== undefined || b.endDate !== undefined) {
    const dateErr = validateTaskDates(startDate, endDate);
    if (dateErr) return res.status(400).json({ error: dateErr });
  }
  const prevNodes = JSON.parse(row.nodes_json || "[]");
  db.prepare(
    `UPDATE tasks SET title=?, description=?, start_date=?, end_date=?, sealed=?, sealed_at=?, nodes_json=?, updated_at=? WHERE id=?`
  ).run(
    b.title != null ? b.title : row.title,
    b.description != null ? b.description : row.description,
    startDate,
    endDate,
    b.sealed != null ? (b.sealed ? 1 : 0) : row.sealed,
    b.sealed ? b.sealedAt || t : b.sealed === false ? null : row.sealed_at,
    b.nodes ? JSON.stringify(b.nodes) : row.nodes_json,
    t,
    row.id
  );
  const fresh = mapTask(db.prepare("SELECT * FROM tasks WHERE id=?").get(row.id));
  if (b.nodes) syncTaskDuties(prevNodes, fresh, req.user.id);
  res.json({ task: fresh });
});

router.delete("/tasks/:id", requireAuth, (req, res) => {
  db.prepare("DELETE FROM tasks WHERE id=?").run(req.params.id);
  res.json({ ok: true });
});

/* ——— 建议池 ——— */
function mapSuggestion(row) {
  return {
    id: row.id,
    projectId: row.project_id,
    authorUserId: row.author_user_id,
    content: row.content,
    status: row.status,
    rejectReason: row.reject_reason,
    decidedBy: row.decided_by,
    decidedAt: row.decided_at,
    ackAt: row.ack_at,
    scoreDelta: row.score_delta,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

router.get("/projects/:projectId/suggestions", requireAuth, (req, res) => {
  const rows = db
    .prepare("SELECT * FROM suggestions WHERE project_id=? ORDER BY created_at DESC")
    .all(req.params.projectId)
    .map(mapSuggestion);
  const pts = db.prepare("SELECT value FROM settings WHERE key='suggestion_adopt_points'").get();
  res.json({ suggestions: rows, adoptPoints: pts ? Number(pts.value) : 2 });
});

router.post("/projects/:projectId/suggestions", requireAuth, (req, res) => {
  const project = db.prepare("SELECT id FROM projects WHERE id=?").get(req.params.projectId);
  if (!project) return res.status(404).json({ error: "项目不存在" });
  const content = String(body(req).content || "").trim();
  if (content.length < 4) return res.status(400).json({ error: "建议至少 4 个字" });
  const sid = id("sug");
  const t = nowIso();
  db.prepare(
    `INSERT INTO suggestions(id,project_id,author_user_id,content,status,reject_reason,score_delta,created_at,updated_at)
     VALUES(?,?,?,?,'pending','',0,?,?)`
  ).run(sid, project.id, req.user.id, content, t, t);
  res.status(201).json({ suggestion: mapSuggestion(db.prepare("SELECT * FROM suggestions WHERE id=?").get(sid)) });
});

router.post("/suggestions/:id/adopt", requireAuth, requireRole("superadmin", "manager"), (req, res) => {
  const row = db.prepare("SELECT * FROM suggestions WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "建议不存在" });
  if (row.status !== "pending") return res.status(400).json({ error: "仅待定建议可采纳" });
  const ptsRow = db.prepare("SELECT value FROM settings WHERE key='suggestion_adopt_points'").get();
  const pts = ptsRow ? Number(ptsRow.value) : 2;
  const t = nowIso();
  db.prepare(
    `UPDATE suggestions SET status='adopted', decided_by=?, decided_at=?, score_delta=?, updated_at=? WHERE id=?`
  ).run(req.user.id, t, pts, t, row.id);
  res.json({ suggestion: mapSuggestion(db.prepare("SELECT * FROM suggestions WHERE id=?").get(row.id)) });
});

router.post("/suggestions/:id/reject", requireAuth, requireRole("superadmin", "manager"), (req, res) => {
  const row = db.prepare("SELECT * FROM suggestions WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "建议不存在" });
  if (row.status !== "pending") return res.status(400).json({ error: "仅待定建议可拒绝" });
  const reason = String(body(req).reason || "").trim();
  if (reason.length < 8) return res.status(400).json({ error: "拒绝必须写出理由（至少 8 个字）" });
  const t = nowIso();
  db.prepare(
    `UPDATE suggestions SET status='reject_pending', reject_reason=?, decided_by=?, decided_at=?, updated_at=? WHERE id=?`
  ).run(reason, req.user.id, t, t, row.id);
  res.json({ suggestion: mapSuggestion(db.prepare("SELECT * FROM suggestions WHERE id=?").get(row.id)) });
});

router.post("/suggestions/:id/ack-reject", requireAuth, (req, res) => {
  const row = db.prepare("SELECT * FROM suggestions WHERE id=?").get(req.params.id);
  if (!row) return res.status(404).json({ error: "建议不存在" });
  if (row.author_user_id !== req.user.id) return res.status(403).json({ error: "仅发起人可确认拒绝理由" });
  if (row.status !== "reject_pending") return res.status(400).json({ error: "当前无需确认" });
  const t = nowIso();
  db.prepare(
    `UPDATE suggestions SET status='rejected', ack_at=?, updated_at=? WHERE id=?`
  ).run(t, t, row.id);
  res.json({ suggestion: mapSuggestion(db.prepare("SELECT * FROM suggestions WHERE id=?").get(row.id)) });
});

/* ——— Stats / 贡献度 ——— */
router.get("/stats/contribution", requireAuth, (req, res) => {
  const { projectId } = req.query;
  res.json(computeContribution(projectId || null));
});

router.get("/stats/weight", requireAuth, (req, res) => {
  const { projectId } = req.query;
  if (!projectId) return res.status(400).json({ error: "缺少项目" });
  res.json(computeWeightLedger(projectId));
});

router.get("/stats/overdue", requireAuth, (req, res) => {
  const today = todayYmd();
  const plans = db.prepare("SELECT * FROM weekly_plans").all();
  const items = [];
  for (const p of plans) {
    const goals = JSON.parse(p.goals_json || "[]");
    for (const g of goals) {
      if (g.dueDate && g.dueDate < today && g.status !== "done") {
        items.push({
          weeklyPlanId: p.id,
          branchId: p.branch_id,
          weekKey: p.week_key,
          goal: g,
        });
      }
    }
  }
  res.json({ today, items });
});

/* ——— 方案节点附件：项目/分枝/节点 ——— */
function syncFilesOntoNode(taskId, nodeId, files) {
  if (!taskId) return;
  const row = db.prepare("SELECT * FROM tasks WHERE id=?").get(taskId);
  if (!row) return;
  const nodes = JSON.parse(row.nodes_json || "[]");
  const next = nodes.map((n) => (n.id === nodeId ? { ...n, files } : n));
  db.prepare("UPDATE tasks SET nodes_json=?, updated_at=? WHERE id=?").run(
    JSON.stringify(next),
    nowIso(),
    taskId
  );
}

router.get("/nodes/:nodeId/files", requireAuth, (req, res) => {
  res.json({ files: listNodeFiles(req.params.nodeId) });
});

router.post(
  "/nodes/:nodeId/files",
  requireAuth,
  upload.single("file"),
  (req, res) => {
    const nodeId = req.params.nodeId;
    const projectId = String(req.body.projectId || "");
    const branchId = String(req.body.branchId || "");
    const taskId = String(req.body.taskId || "") || null;
    const nodeName = String(req.body.nodeName || nodeId);
    if (!projectId || !branchId) return res.status(400).json({ error: "缺少项目或分枝" });
    if (!req.file) return res.status(400).json({ error: "请选择文件" });
    if (!isAllowedUpload(req.file.originalname, req.file.mimetype)) {
      return res.status(400).json({ error: "仅支持 pdf / docx / png / jpg" });
    }
    const project = db.prepare("SELECT * FROM projects WHERE id=?").get(projectId);
    const branch = db.prepare("SELECT * FROM branches WHERE id=? AND project_id=?").get(branchId, projectId);
    if (!project || !branch) return res.status(404).json({ error: "项目或分枝不存在" });

    const { abs, rel } = folderFor(project.name, branch.title, nodeName);
    const storedName = uniqueStoredName(abs, req.file.originalname);
    const absFile = path.join(abs, storedName);
    fs.writeFileSync(absFile, req.file.buffer);
    const meta = saveNodeFileMeta({
      projectId,
      branchId,
      nodeId,
      taskId,
      originalName: req.file.originalname,
      storedName,
      mime: req.file.mimetype,
      size: req.file.size,
      relPath: `${rel}/${storedName}`,
    });
    const files = listNodeFiles(nodeId);
    syncFilesOntoNode(taskId, nodeId, files);
    res.status(201).json({ file: meta, files, folder: rel });
  }
);

router.get("/node-files/:id/content", requireAuth, (req, res) => {
  const file = getNodeFile(req.params.id);
  if (!file) return res.status(404).json({ error: "文件不存在" });
  try {
    const abs = absoluteFromRel(file.relPath);
    if (!fs.existsSync(abs)) return res.status(404).json({ error: "磁盘文件已丢失" });
    res.setHeader("Content-Type", file.mime || "application/octet-stream");
    res.setHeader(
      "Content-Disposition",
      `inline; filename*=UTF-8''${encodeURIComponent(file.name)}`
    );
    fs.createReadStream(abs).pipe(res);
  } catch (e) {
    res.status(400).json({ error: e.message || "无法读取文件" });
  }
});

router.get("/duties/stream", requireAuth, (req, res) => {
  res.setHeader("Content-Type", "text/event-stream; charset=utf-8");
  res.setHeader("Cache-Control", "no-cache, no-transform");
  res.setHeader("Connection", "keep-alive");
  res.flushHeaders?.();
  res.write(`data: ${JSON.stringify({ type: "hello" })}\n\n`);
  subscribeDuty(req.user.id, res);
  const timer = setInterval(() => {
    try {
      res.write(`: ping\n\n`);
    } catch {
      clearInterval(timer);
    }
  }, 25000);
  req.on("close", () => {
    clearInterval(timer);
    unsubscribeDuty(req.user.id, res);
  });
});

router.get("/duties", requireAuth, (req, res) => {
  res.json(listDuties(req.user));
});

router.post("/duties/:id/accept", requireAuth, (req, res) => {
  try {
    acceptDuty(req.user, req.params.id);
    res.json(listDuties(req.user));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "处理失败" });
  }
});

router.post("/duties/:id/reject", requireAuth, (req, res) => {
  try {
    rejectDuty(req.user, req.params.id, body(req).reason);
    res.json(listDuties(req.user));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "处理失败" });
  }
});

router.post("/duties/:id/finish", requireAuth, (req, res) => {
  try {
    finishDuty(req.user, req.params.id);
    res.json(listDuties(req.user));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "处理失败" });
  }
});

router.post("/duties/:id/confirm", requireAuth, (req, res) => {
  try {
    confirmDuty(req.user, req.params.id);
    res.json(listDuties(req.user));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "处理失败" });
  }
});

router.post("/duties/:id/open", requireAuth, (req, res) => {
  try {
    openDuty(req.user, req.params.id);
    res.json(listDuties(req.user));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "处理失败" });
  }
});

router.get("/work/week", requireAuth, (req, res) => {
  try {
    res.json(listWeek(req.user, String(req.query.week || ""), String(req.query.scope || "mine")));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法读取每周计划" });
  }
});

router.get("/work/projects", requireAuth, (req, res) => {
  try {
    res.json(listProjects(req.user, String(req.query.scope || "mine")));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法读取项目计划" });
  }
});

router.get("/work/items/:id", requireAuth, (req, res) => {
  try {
    res.json({ item: getWorkItem(req.user, req.params.id) });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法读取计划" });
  }
});

router.post("/work/items", requireAuth, (req, res) => {
  try {
    const item = createWorkItem(req.user, body(req));
    res.status(201).json({ item });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法记下计划" });
  }
});

router.post("/work/items/:id/done", requireAuth, (req, res) => {
  try {
    const item = completeWorkItem(req.user, req.params.id, body(req).url);
    res.json({ item });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法完成" });
  }
});

router.post("/work/items/:id/files", requireAuth, upload.single("file"), (req, res) => {
  try {
    const item = saveWorkFile(req.user, req.params.id, req.file);
    res.status(201).json({ item });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法上传" });
  }
});

router.delete("/work/files/:id", requireAuth, (req, res) => {
  try {
    const item = removeWorkFile(req.user, req.params.id);
    res.json({ item });
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法删除文件" });
  }
});

router.get("/work/files/:id/content", requireAuth, (req, res) => {
  const file = workFileFor(req.user, req.params.id);
  if (!file) return res.status(404).json({ error: "文件不存在" });
  try {
    const abs = absoluteFromRel(file.relPath);
    if (!fs.existsSync(abs)) return res.status(404).json({ error: "磁盘文件已丢失" });
    res.setHeader("Content-Type", file.mime || "application/octet-stream");
    res.setHeader("Content-Disposition", `inline; filename*=UTF-8''${encodeURIComponent(file.name)}`);
    fs.createReadStream(abs).pipe(res);
  } catch (err) {
    res.status(400).json({ error: err.message || "无法读取文件" });
  }
});

router.get("/audit/events", requireAuth, (req, res) => {
  try {
    res.json(listAuditEvents(req.user, req.query || {}));
  } catch (err) {
    res.status(err.status || 500).json({ error: err.message || "无法读取操作记录" });
  }
});

router.delete("/node-files/:id", requireAuth, (req, res) => {
  const existing = db.prepare("SELECT * FROM node_files WHERE id=?").get(req.params.id);
  if (!existing) return res.status(404).json({ error: "文件不存在" });
  const removed = deleteNodeFile(req.params.id);
  const files = listNodeFiles(existing.node_id);
  syncFilesOntoNode(existing.task_id, existing.node_id, files);
  res.json({ ok: true, file: removed, files });
});

export default router;
