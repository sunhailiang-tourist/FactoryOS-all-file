/**
 * 待办闭环：指定负责、添加协作、@ 都会生成一条事项
 * 待回应 → 接受后成为进行中记录 → 当事人办完 → 发起人确认才结束
 * 拒绝必须写理由，并立刻推给发起人
 * 上游：任务保存、协助 @；下游：待办列表与实时推送
 */
import { db, id, nowIso } from "./db.js";

const listeners = new Map();

db.exec(`
CREATE TABLE IF NOT EXISTS duty_items (
  id TEXT PRIMARY KEY,
  project_id TEXT,
  branch_id TEXT,
  task_id TEXT,
  node_id TEXT,
  assist_id TEXT,
  kind TEXT NOT NULL,
  status TEXT NOT NULL,
  assignee_id TEXT NOT NULL,
  initiator_id TEXT NOT NULL,
  assignee_name TEXT NOT NULL DEFAULT '',
  initiator_name TEXT NOT NULL DEFAULT '',
  title TEXT NOT NULL DEFAULT '',
  brief TEXT NOT NULL DEFAULT '',
  starts_at TEXT NOT NULL DEFAULT '',
  reject_reason TEXT NOT NULL DEFAULT '',
  assignee_alert INTEGER NOT NULL DEFAULT 0,
  initiator_alert INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  accepted_at TEXT,
  finished_at TEXT,
  confirmed_at TEXT,
  rejected_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_duty_assignee ON duty_items(assignee_id, status);
CREATE INDEX IF NOT EXISTS idx_duty_initiator ON duty_items(initiator_id, status);
`);

function clip(text, n = 160) {
  const s = String(text || "").trim();
  return s.length > n ? `${s.slice(0, n)}…` : s;
}

function displayName(userId) {
  if (!userId) return "";
  const row = db.prepare("SELECT display_name FROM users WHERE id=?").get(userId);
  return row?.display_name || "";
}

function push(userIds) {
  const payload = `data: ${JSON.stringify({ type: "duty" })}\n\n`;
  for (const userId of new Set((userIds || []).filter(Boolean))) {
    for (const res of listeners.get(userId) || []) {
      try {
        res.write(payload);
      } catch {
        /* 连接已断 */
      }
    }
  }
}

export function subscribeDuty(userId, res) {
  if (!listeners.has(userId)) listeners.set(userId, new Set());
  listeners.get(userId).add(res);
}

export function unsubscribeDuty(userId, res) {
  const set = listeners.get(userId);
  if (!set) return;
  set.delete(res);
  if (!set.size) listeners.delete(userId);
}

function mapDuty(row) {
  if (!row) return null;
  const kindLabel = { lead: "指定你负责", collab: "添加你协助", mention: "@了你", branch: "请确认新分支" }[row.kind] || row.kind;
  return {
    id: row.id,
    projectId: row.project_id,
    branchId: row.branch_id,
    taskId: row.task_id,
    nodeId: row.node_id,
    assistId: row.assist_id,
    kind: row.kind,
    kindLabel,
    status: row.status,
    assigneeId: row.assignee_id,
    initiatorId: row.initiator_id,
    assigneeName: row.assignee_name,
    initiatorName: row.initiator_name,
    title: row.title,
    brief: row.brief,
    startsAt: row.starts_at || "",
    rejectReason: row.reject_reason || "",
    createdAt: row.created_at,
    updatedAt: row.updated_at,
    acceptedAt: row.accepted_at,
    finishedAt: row.finished_at,
  };
}

const SELECT_DUTY = `SELECT d.*,
  COALESCE(NULLIF(d.assignee_name, ''), au.display_name, '') AS assignee_name,
  COALESCE(NULLIF(d.initiator_name, ''), iu.display_name, '') AS initiator_name
  FROM duty_items d
  LEFT JOIN users au ON au.id = d.assignee_id
  LEFT JOIN users iu ON iu.id = d.initiator_id`;

function readDuty(dutyId) {
  return db.prepare(`${SELECT_DUTY} WHERE d.id=?`).get(dutyId);
}

function activeDuty(whereSql, params) {
  return db
    .prepare(
      `SELECT * FROM duty_items WHERE status IN ('pending','doing','review') AND ${whereSql}`
    )
    .get(...params);
}

function withdraw(row) {
  if (!row || !["pending", "doing"].includes(row.status)) return;
  db.prepare(
    `UPDATE duty_items
     SET status='withdrawn', assignee_alert=0, initiator_alert=0, updated_at=?
     WHERE id=?`
  ).run(nowIso(), row.id);
}

function upsertAssignment({ kind, assigneeId, initiatorId, task, node, briefExtra, assistId }) {
  if (!assigneeId || assigneeId === initiatorId) return null;
  const where = assistId
    ? ["assist_id=?", [assistId]]
    : ["task_id=? AND node_id=? AND kind=? AND assignee_id=?", [task.id, node?.id || "", kind, assigneeId]];
  const existing = activeDuty(where[0], where[1]);
  const title = clip(task?.title || node?.deliverable || "一件需要你的事", 80);
  const startsAt = String(task?.startDate || node?.date || "").slice(0, 10);
  const brief = clip(
    [node?.deliverable, briefExtra].filter(Boolean).join(" · "),
    160
  );
  const t = nowIso();
  if (existing) {
    db.prepare(
      `UPDATE duty_items SET title=?, brief=?, starts_at=?, updated_at=? WHERE id=? AND status='pending'`
    ).run(title, brief, startsAt, t, existing.id);
    return null;
  }
  const dutyId = id("duty");
  db.prepare(
    `INSERT INTO duty_items(
      id, project_id, branch_id, task_id, node_id, assist_id, kind, status,
      assignee_id, initiator_id, assignee_name, initiator_name,
      title, brief, starts_at, assignee_alert, initiator_alert, created_at, updated_at
    ) VALUES(?,?,?,?,?,?,?, 'pending', ?,?,?,?,?,?,?, 1, 0, ?, ?)`
  ).run(
    dutyId,
    task?.projectId || null,
    task?.branchId || null,
    task?.id || null,
    node?.id || null,
    assistId || null,
    kind,
    assigneeId,
    initiatorId,
    displayName(assigneeId),
    displayName(initiatorId),
    title,
    brief,
    startsAt,
    t,
    t
  );
  return assigneeId;
}

/** 保存任务节点后，按主责和协作人补齐或撤回待回应。 */
export function syncTaskDuties(prevNodes, task, initiatorId) {
  const notify = [];
  const prevLead = new Map();
  const prevCollab = new Map();
  for (const node of prevNodes || []) {
    prevLead.set(node.id, node.lead?.userId || "");
    prevCollab.set(
      node.id,
      new Set((node.collaborators || []).map((c) => c.userId).filter(Boolean))
    );
  }
  const seen = new Set((task.nodes || []).map((node) => node.id));
  const tx = db.transaction(() => {
    for (const [nodeId, userId] of prevLead) {
      if (seen.has(nodeId) || !userId) continue;
      const row = activeDuty("task_id=? AND node_id=? AND kind='lead' AND assignee_id=?", [
        task.id,
        nodeId,
        userId,
      ]);
      withdraw(row);
      if (row) notify.push(userId);
    }
    for (const node of task.nodes || []) {
      const leadId = node.lead?.userId || "";
      const oldLead = prevLead.get(node.id) || "";
      if (oldLead && oldLead !== leadId) {
        const row = activeDuty("task_id=? AND node_id=? AND kind='lead' AND assignee_id=?", [
          task.id,
          node.id,
          oldLead,
        ]);
        withdraw(row);
        if (row) notify.push(oldLead);
      }
      const who = upsertAssignment({
        kind: "lead",
        assigneeId: leadId,
        initiatorId,
        task,
        node,
      });
      if (who) notify.push(who);

      const nextCollab = new Set();
      for (const collab of node.collaborators || []) {
        if (!collab.userId) continue;
        nextCollab.add(collab.userId);
        const added = upsertAssignment({
          kind: "collab",
          assigneeId: collab.userId,
          initiatorId,
          task,
          node,
          briefExtra: collab.workContent || collab.role || "",
        });
        if (added) notify.push(added);
      }
      for (const userId of prevCollab.get(node.id) || []) {
        if (nextCollab.has(userId)) continue;
        const row = activeDuty("task_id=? AND node_id=? AND kind='collab' AND assignee_id=?", [
          task.id,
          node.id,
          userId,
        ]);
        withdraw(row);
        if (row) notify.push(userId);
      }
    }
  });
  tx();
  push(notify);
}

/** 分支是谁提交的。优先用当场登录人，旧数据再回看操作记录。 */
function branchSubmitter(branchId, initiatorId) {
  if (initiatorId) return { id: initiatorId, name: displayName(initiatorId) };
  const row = db
    .prepare(
      `SELECT actor_user_id AS id, actor_display_name AS name
       FROM audit_events
       WHERE resource_type='branches' AND resource_id=? AND action='create' AND ok=1
         AND actor_user_id IS NOT NULL AND actor_user_id != ''
       ORDER BY at ASC LIMIT 1`
    )
    .get(branchId);
  if (!row?.id) return { id: "", name: "未记录" };
  return { id: row.id, name: row.name || displayName(row.id) || "未记录" };
}

/** 草稿分支发给每一位超管。brief 只放「为什么新增」，不写说明性套话。 */
export function notifyBranchPending(branch, initiatorId) {
  if (!branch?.id) return;
  const supers = db.prepare("SELECT id FROM users WHERE role='superadmin'").all();
  const notify = [];
  const t = nowIso();
  const title = clip(branch.title || "新分支", 80);
  const brief = clip(String(branch.note || "").trim(), 160);
  const who = branchSubmitter(branch.id, initiatorId);
  const startsAt = String(branch.createdAt || branch.created_at || t).slice(0, 10);
  for (const su of supers) {
    const fromId = who.id || su.id;
    const fromName = who.id ? who.name : "未记录";
    const existing = activeDuty("kind='branch' AND branch_id=? AND assignee_id=?", [branch.id, su.id]);
    if (existing) {
      db.prepare(
        `UPDATE duty_items
         SET title=?, brief=?, initiator_id=?, initiator_name=?, updated_at=?
         WHERE id=? AND status='pending'`
      ).run(title, brief, fromId, fromName, t, existing.id);
      continue;
    }
    db.prepare(
      `INSERT INTO duty_items(
        id, project_id, branch_id, task_id, node_id, assist_id, kind, status,
        assignee_id, initiator_id, assignee_name, initiator_name,
        title, brief, starts_at, assignee_alert, initiator_alert, created_at, updated_at
      ) VALUES(?,?,?,?,?,?,?, 'pending', ?,?,?,?,?,?,?, 1, 0, ?, ?)`
    ).run(
      id("duty"),
      branch.projectId || branch.project_id || null,
      branch.id,
      null,
      null,
      null,
      "branch",
      su.id,
      fromId,
      displayName(su.id),
      fromName,
      title,
      brief,
      startsAt,
      t,
      t
    );
    notify.push(su.id);
  }
  if (notify.length) push(notify);
}

/** 分支已确认或删除后，收掉超管手上的待确认通知。 */
export function closeBranchDuties(branchId) {
  const rows = db
    .prepare(
      "SELECT assignee_id FROM duty_items WHERE kind='branch' AND branch_id=? AND status NOT IN ('closed','withdrawn')"
    )
    .all(branchId);
  if (!rows.length) return;
  const t = nowIso();
  db.prepare(
    `UPDATE duty_items
     SET status='closed', assignee_alert=0, initiator_alert=0, confirmed_at=?, updated_at=?
     WHERE kind='branch' AND branch_id=? AND status NOT IN ('closed','withdrawn')`
  ).run(t, t, branchId);
  push(rows.map((row) => row.assignee_id));
}

/** @ 协助：被点到的人立刻收到一条待回应。 */
export function createMentionDuty(assist, initiatorId) {
  if (!assist?.toUserId || assist.toUserId === initiatorId) return;
  const branch = assist.branchId
    ? db.prepare("SELECT id, project_id, title FROM branches WHERE id=?").get(assist.branchId)
    : null;
  const task = {
    id: null,
    projectId: branch?.project_id || null,
    branchId: assist.branchId || null,
    title: branch?.title ? `${branch.title} 的协助` : "协助",
    startDate: assist.dueDate || String(assist.createdAt || "").slice(0, 10),
  };
  const who = upsertAssignment({
    kind: "mention",
    assigneeId: assist.toUserId,
    initiatorId,
    task,
    node: { id: null, deliverable: assist.content || "" },
    assistId: assist.id,
  });
  if (who) push([who]);
}

export function listDuties(user) {
  if (user?.role === "superadmin") {
    const drafts = db.prepare("SELECT * FROM branches WHERE status='draft'").all();
    for (const row of drafts) {
      notifyBranchPending(
        {
          id: row.id,
          projectId: row.project_id,
          title: row.title,
          scenario: row.scenario,
          note: row.note,
          createdAt: row.created_at,
        },
        null
      );
    }
  }
  const mine = db
    .prepare(
      `${SELECT_DUTY}
       WHERE d.assignee_id=? AND d.status IN ('pending','doing')
       ORDER BY d.updated_at DESC`
    )
    .all(user.id)
    .map(mapDuty);
  const incoming = db
    .prepare(
      `${SELECT_DUTY}
       WHERE d.initiator_id=? AND d.status IN ('review','rejected')
       ORDER BY d.updated_at DESC LIMIT 40`
    )
    .all(user.id)
    .map(mapDuty);
  const alerts = [
    ...mine.filter((item) => item.status === "pending"),
    ...incoming.filter((item) => item.status === "review" || item.status === "rejected"),
  ].filter((item) => {
    const row = db.prepare("SELECT assignee_alert, initiator_alert, assignee_id FROM duty_items WHERE id=?").get(item.id);
    if (!row) return false;
    if (row.assignee_id === user.id) return !!row.assignee_alert;
    return !!row.initiator_alert;
  });
  return {
    dot: alerts.length,
    alerts,
    pending: mine.filter((item) => item.status === "pending"),
    doing: mine.filter((item) => item.status === "doing"),
    review: incoming.filter((item) => item.status === "review"),
    rejected: incoming.filter((item) => item.status === "rejected"),
  };
}

function mustDuty(dutyId) {
  const row = db.prepare("SELECT * FROM duty_items WHERE id=?").get(dutyId);
  if (!row) {
    const err = new Error("事项不存在");
    err.status = 404;
    throw err;
  }
  return row;
}

export function acceptDuty(user, dutyId) {
  const row = mustDuty(dutyId);
  if (row.assignee_id !== user.id) {
    const err = new Error("只能接受发给你的事项");
    err.status = 403;
    throw err;
  }
  if (row.status !== "pending") {
    const err = new Error("这件事已经处理过了");
    err.status = 400;
    throw err;
  }
  const t = nowIso();
  db.prepare(
    `UPDATE duty_items
     SET status='doing', assignee_alert=0, accepted_at=?, updated_at=?
     WHERE id=?`
  ).run(t, t, row.id);
  push([row.assignee_id, row.initiator_id]);
  return mapDuty(readDuty(row.id));
}

export function rejectDuty(user, dutyId, reason) {
  const text = String(reason || "").trim();
  if (text.length < 2) {
    const err = new Error("请写下拒绝理由");
    err.status = 400;
    throw err;
  }
  const row = mustDuty(dutyId);
  if (row.assignee_id !== user.id) {
    const err = new Error("只能拒绝发给你的事项");
    err.status = 403;
    throw err;
  }
  if (row.status !== "pending") {
    const err = new Error("这件事已经处理过了");
    err.status = 400;
    throw err;
  }
  const t = nowIso();
  db.prepare(
    `UPDATE duty_items
     SET status='rejected', reject_reason=?, assignee_alert=0, initiator_alert=1, rejected_at=?, updated_at=?
     WHERE id=?`
  ).run(text, t, t, row.id);
  push([row.assignee_id, row.initiator_id]);
  return mapDuty(readDuty(row.id));
}

export function finishDuty(user, dutyId) {
  const row = mustDuty(dutyId);
  if (row.assignee_id !== user.id) {
    const err = new Error("只能办结你接受的事项");
    err.status = 403;
    throw err;
  }
  if (row.status !== "doing") {
    const err = new Error("先接受，才能标记处理完毕");
    err.status = 400;
    throw err;
  }
  const t = nowIso();
  db.prepare(
    `UPDATE duty_items
     SET status='review', initiator_alert=1, finished_at=?, updated_at=?
     WHERE id=?`
  ).run(t, t, row.id);
  push([row.assignee_id, row.initiator_id]);
  return mapDuty(readDuty(row.id));
}

export function confirmDuty(user, dutyId) {
  const row = mustDuty(dutyId);
  if (row.initiator_id !== user.id) {
    const err = new Error("只有发起人可以确认结束");
    err.status = 403;
    throw err;
  }
  if (row.status !== "review") {
    const err = new Error("对方还没有标记处理完毕");
    err.status = 400;
    throw err;
  }
  const t = nowIso();
  db.prepare(
    `UPDATE duty_items
     SET status='closed', initiator_alert=0, confirmed_at=?, updated_at=?
     WHERE id=?`
  ).run(t, t, row.id);
  push([row.assignee_id, row.initiator_id]);
  return mapDuty(readDuty(row.id));
}

export function openDuty(user, dutyId) {
  const row = mustDuty(dutyId);
  if (row.initiator_id !== user.id) {
    const err = new Error("权限不足");
    err.status = 403;
    throw err;
  }
  if (row.status === "rejected") {
    db.prepare("UPDATE duty_items SET initiator_alert=0, updated_at=? WHERE id=?").run(nowIso(), row.id);
    push([user.id]);
  }
  return mapDuty(readDuty(row.id));
}
