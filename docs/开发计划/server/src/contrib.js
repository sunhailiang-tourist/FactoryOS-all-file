/**
 * 权重 / 贡献度：同一套公开公式。
 * 规则：人人从 0 起；只有明确场景触发才加减分；每次查询按源数据重算，保证口径贯穿始终。
 */
import { db } from "./db.js";
import { todayYmd } from "./mappers.js";

/** 结果系数：未评必须是 0，不得默认赠分 */
const QUALITY = {
  低于预期: 0.6,
  达标: 1.0,
  超预期: 1.2,
};

const QUALITY_LABEL = {
  低于预期: "低于预期",
  达标: "达标",
  超预期: "超预期",
};

/** 计分触发场景（与流水 kind 一一对应）——公平口径的唯一清单 */
export const SCORE_TRIGGERS = [
  {
    kind: "价值入账",
    sign: "+",
    when: "管理者对本枝给出结果评价后，按已完成任务节点把价值分摊给节点主责",
    note: "未评系数 = 0。本枝没有任务节点时，整枝价值记给枝主责。有节点时只给已完成节点的主责，完成比例变了分数立刻变",
  },
  {
    kind: "超时",
    sign: "−",
    when: "周目标逾期，或未封存任务节点已过日期仍未完成 / 标为延期",
    note: "每条扣 λ 一次，记在该节点主责；封存后不再新计节点超时",
  },
  {
    kind: "成本效率",
    sign: "−",
    when: "该主责已有「结果评价」的枝，按其成本相对价值分摊",
    note: "未评的枝不参与成本扣分，避免只扣不加",
  },
  {
    kind: "协助",
    sign: "+",
    when: "协助标记完成，或已完成节点上主责给出协作满意度",
    note: "协助完成：价值分 × 协助系数。节点满意度：该节点分摊价值 × 协助系数 × 满意度/5；满意度 0 不加分",
  },
  {
    kind: "建议采纳",
    sign: "+",
    when: "管理者采纳建议池中的建议",
    note: "按系统配置的采纳加分入账",
  },
];

function setting(key, fallback) {
  const row = db.prepare("SELECT value FROM settings WHERE key = ?").get(key);
  return row ? Number(row.value) : fallback;
}

function r2(n) {
  return Math.round(Number(n) * 100) / 100;
}

function tasksOf(projectId) {
  if (projectId) return db.prepare("SELECT * FROM tasks WHERE project_id=?").all(projectId);
  return db.prepare("SELECT * FROM tasks").all();
}

function parseTaskNodes(task) {
  try {
    const nodes = JSON.parse(task.nodes_json || "[]");
    return Array.isArray(nodes) ? nodes : [];
  } catch {
    return [];
  }
}

function personUserId(person, users) {
  if (!person) return null;
  if (person.userId && users.some((u) => u.id === person.userId)) return person.userId;
  const name = String(person.name || "").trim();
  if (!name) return null;
  const hit = users.find((u) => u.display_name === name || u.username === name);
  return hit ? hit.id : null;
}

function nodesOfBranch(tasks, branchId) {
  const items = [];
  for (const task of tasks) {
    if (task.branch_id !== branchId) continue;
    for (const node of parseTaskNodes(task)) {
      items.push({ task, node, sealed: Number(task.sealed) === 1 });
    }
  }
  return items;
}

function nodeIsOverdue(item, today) {
  if (item.sealed) return false;
  const n = item.node || {};
  if (n.status === "delayed") return true;
  return !!(n.date && n.date < today && n.status !== "done");
}

function qualityOf(weekliesForBranch) {
  let qualityFactor = 0;
  let qualityName = "未评";
  let ratedAt = null;
  let rated = false;
  for (const w of weekliesForBranch) {
    if (w.result_quality && QUALITY[w.result_quality] != null) {
      qualityFactor = QUALITY[w.result_quality];
      qualityName = QUALITY_LABEL[w.result_quality] || w.result_quality;
      rated = true;
      if (w.updated_at && (!ratedAt || w.updated_at > ratedAt)) ratedAt = w.updated_at;
    }
  }
  return { qualityFactor, qualityName, rated, ratedAt };
}

/**
 * 旧排行接口：与权重流水同一口径（未评 = 0，未评枝不计成本罚）。
 */
export function computeContribution(projectId = null) {
  const lambda = setting("contrib_lambda", 2);
  const mu = setting("contrib_mu", 0.01);
  const assistW = setting("contrib_assist_weight", 0.2);
  const adoptPts = setting("suggestion_adopt_points", 2);
  const today = todayYmd();

  const users = db.prepare("SELECT id, username, display_name, role FROM users").all();
  const branchSql = projectId
    ? "SELECT * FROM branches WHERE project_id = ? AND status = 'approved' AND parent_id IS NOT NULL"
    : "SELECT * FROM branches WHERE status = 'approved' AND parent_id IS NOT NULL";
  const branches = projectId ? db.prepare(branchSql).all(projectId) : db.prepare(branchSql).all();

  const weeklies = db
    .prepare(
      `SELECT wp.* FROM weekly_plans wp
       JOIN branches b ON b.id = wp.branch_id
       ${projectId ? "WHERE b.project_id = ?" : ""}`
    )
    .all(...(projectId ? [projectId] : []));
  const tasks = tasksOf(projectId);

  const assistsDone = db
    .prepare(
      `SELECT a.* FROM assists a
       JOIN branches b ON b.id = a.branch_id
       WHERE a.status = 'done' ${projectId ? "AND b.project_id = ?" : ""}`
    )
    .all(...(projectId ? [projectId] : []));

  const byUser = new Map();
  for (const u of users) {
    byUser.set(u.id, {
      userId: u.id,
      username: u.username,
      displayName: u.display_name,
      role: u.role,
      score: 0,
      ownedBranches: 0,
      valueSum: 0,
      costSum: 0,
      overdueCount: 0,
      assistBonus: 0,
      suggestionBonus: 0,
      parallelBranches: 0,
      detail: [],
    });
  }

  for (const b of branches) {
    if (!b.owner_user_id || !byUser.has(b.owner_user_id)) continue;
    const u = byUser.get(b.owner_user_id);
    u.ownedBranches += 1;
    u.parallelBranches += 1;

    const related = weeklies.filter((w) => w.branch_id === b.id);
    const { qualityFactor, qualityName, rated } = qualityOf(related);
    const items = nodesOfBranch(tasks, b.id);
    const totalNodes = items.length;
    const doneItems = items.filter((it) => it.node.status === "done");

    let overdue = 0;
    for (const w of related) {
      const goals = JSON.parse(w.goals_json || "[]");
      for (const g of goals) {
        if (g.dueDate && g.dueDate < today && g.status !== "done") overdue += 1;
      }
    }
    u.overdueCount += overdue;
    for (const it of items) {
      if (!nodeIsOverdue(it, today)) continue;
      const uid = personUserId(it.node.lead, users) || b.owner_user_id;
      const lead = byUser.get(uid);
      if (lead) lead.overdueCount += 1;
    }
    for (const it of doneItems) {
      const nodeValue = totalNodes ? (b.value_score || 0) / totalNodes : 0;
      for (const c of it.node.collaborators || []) {
        const sat = Number(c.satisfaction) || 0;
        if (sat <= 0 || !nodeValue) continue;
        const uid = personUserId(c, users);
        const cu = uid && byUser.get(uid);
        if (!cu) continue;
        const bonus = assistW * nodeValue * (sat / 5);
        cu.assistBonus += bonus;
        cu.score += bonus;
      }
    }

    if (rated && !totalNodes) {
      u.valueSum += b.value_score || 0;
      u.costSum += b.estimate_cost || 0;
      const piece = (b.value_score || 0) * qualityFactor;
      u.score += piece;
      u.detail.push({ branchId: b.id, title: b.title, piece, qualityFactor, qualityName, overdue });
    } else if (rated) {
      const share = ((b.value_score || 0) * qualityFactor) / totalNodes;
      const shareValue = (b.value_score || 0) / totalNodes;
      const shareCost = (b.estimate_cost || 0) / totalNodes;
      for (const it of doneItems) {
        const uid = personUserId(it.node.lead, users) || b.owner_user_id;
        const lead = byUser.get(uid);
        if (!lead) continue;
        lead.valueSum += shareValue;
        lead.costSum += shareCost;
        lead.score += share;
        lead.detail.push({
          branchId: b.id,
          title: `${b.title} / ${it.node.deliverable || "节点"}`,
          piece: share,
          qualityFactor,
          qualityName,
          overdue,
        });
      }
    } else {
      u.detail.push({
        branchId: b.id,
        title: b.title,
        piece: 0,
        qualityFactor: 0,
        qualityName: "未评",
        overdue,
      });
    }
  }

  for (const a of assistsDone) {
    if (!byUser.has(a.to_user_id)) continue;
    const branch = branches.find((b) => b.id === a.branch_id);
    const bonus = assistW * (branch?.value_score || 0);
    const u = byUser.get(a.to_user_id);
    u.assistBonus += bonus;
    u.score += bonus;
  }

  const adoptedSql = projectId
    ? "SELECT author_user_id, score_delta FROM suggestions WHERE status='adopted' AND project_id=?"
    : "SELECT author_user_id, score_delta FROM suggestions WHERE status='adopted'";
  const adopted = projectId ? db.prepare(adoptedSql).all(projectId) : db.prepare(adoptedSql).all();
  for (const s of adopted) {
    if (!byUser.has(s.author_user_id)) continue;
    const bonus = Number(s.score_delta) || adoptPts;
    const u = byUser.get(s.author_user_id);
    u.suggestionBonus += bonus;
    u.score += bonus;
  }

  const list = [...byUser.values()].map((u) => {
    const penalty =
      lambda * u.overdueCount + (u.valueSum > 0 ? mu * (u.costSum / Math.max(1, u.valueSum)) : 0);
    const finalScore = r2(u.score - penalty);
    return {
      ...u,
      penalty: r2(penalty),
      score: finalScore,
    };
  });

  list.sort((a, b) => b.score - a.score);
  return {
    formula: "权重 = Σ(价值分×结果系数) − λ×超时 − μ×(Σ成本/max(1,Σ价值分)) + 协助 + 采纳建议；未评=0",
    params: { lambda, mu, assistWeight: assistW, suggestionAdoptPoints: adoptPts, unratedFactor: 0 },
    triggers: SCORE_TRIGGERS,
    ranking: list,
  };
}

/**
 * 权重流水：每一行对应一个触发场景；无人默认 0。
 */
export function computeWeightLedger(projectId) {
  const lambda = setting("contrib_lambda", 2);
  const mu = setting("contrib_mu", 0.01);
  const assistW = setting("contrib_assist_weight", 0.2);
  const adoptPts = setting("suggestion_adopt_points", 2);
  const today = todayYmd();
  const formula =
    "权重 = Σ(价值分×结果系数) − λ×超时次数 − μ×(Σ成本/max(1,Σ价值分)) + 协助加成 + 采纳建议；人人从 0 起，未评不得分";

  const users = db.prepare("SELECT id, display_name, username FROM users").all();
  const nameOf = new Map(users.map((u) => [u.id, u.display_name]));

  const branches = db
    .prepare(
      "SELECT * FROM branches WHERE project_id = ? AND status = 'approved' AND parent_id IS NOT NULL"
    )
    .all(projectId);
  const weeklies = db
    .prepare(
      `SELECT wp.* FROM weekly_plans wp
       JOIN branches b ON b.id = wp.branch_id
       WHERE b.project_id = ?`
    )
    .all(projectId);
  const assistsDone = db
    .prepare(
      `SELECT a.* FROM assists a
       JOIN branches b ON b.id = a.branch_id
       WHERE a.status = 'done' AND b.project_id = ?`
    )
    .all(projectId);
  const adopted = db
    .prepare("SELECT * FROM suggestions WHERE status='adopted' AND project_id=?")
    .all(projectId);
  const tasks = tasksOf(projectId);

  const events = [];
  const push = (ev) => {
    if (!ev.userId || !nameOf.has(ev.userId)) return;
    events.push({
      ...ev,
      userName: nameOf.get(ev.userId),
      delta: r2(ev.delta),
    });
  };

  /** 仅「已评价」的枝进入价值 / 成本袋，保证未评保持 0 */
  const byOwner = new Map();

  for (const b of branches) {
    if (!b.owner_user_id) continue;
    const related = weeklies.filter((w) => w.branch_id === b.id);
    const { qualityFactor, qualityName, rated, ratedAt } = qualityOf(related);
    const items = nodesOfBranch(tasks, b.id);
    const totalNodes = items.length;
    const doneItems = items.filter((it) => it.node.status === "done");

    for (const w of related) {
      const goals = JSON.parse(w.goals_json || "[]");
      const who = w.owner_user_id || b.owner_user_id;
      for (const g of goals) {
        if (g.dueDate && g.dueDate < today && g.status !== "done") {
          push({
            id: `overdue_${w.id}_${g.id || g.text}`,
            at: `${g.dueDate}T23:59:59.000Z`,
            userId: who,
            kind: "超时",
            title: b.title,
            evidence: `目标「${g.text || "未命名"}」截止 ${g.dueDate} 未完成`,
            trigger: "周目标逾期未完成",
            target: { type: "branch", id: b.id, label: b.title },
            delta: -lambda,
          });
        }
      }
    }

    for (const it of items) {
      if (!nodeIsOverdue(it, today)) continue;
      const uid = personUserId(it.node.lead, users) || b.owner_user_id;
      const label = it.node.deliverable || "节点";
      push({
        id: `overdue_node_${it.task.id}_${it.node.id || label}`,
        at: it.node.date ? `${it.node.date}T23:59:59.000Z` : it.task.updated_at,
        userId: uid,
        kind: "超时",
        title: b.title,
        evidence: it.node.status === "delayed"
          ? `节点「${label}」延期${it.node.delayReason ? `：${it.node.delayReason}` : ""}`
          : `节点「${label}」截止 ${it.node.date} 未完成`,
        trigger: "任务节点逾期或延期",
        target: { type: "branch", id: b.id, label: `${b.title} / ${label}` },
        delta: -lambda,
      });
    }

    for (const it of doneItems) {
      const nodeValue = totalNodes ? (b.value_score || 0) / totalNodes : 0;
      const label = it.node.deliverable || "节点";
      for (const c of it.node.collaborators || []) {
        const sat = Number(c.satisfaction) || 0;
        if (sat <= 0 || !nodeValue) continue;
        const uid = personUserId(c, users);
        const delta = assistW * nodeValue * (sat / 5);
        if (!uid || !delta) continue;
        push({
          id: `node_assist_${it.task.id}_${it.node.id || label}_${uid}`,
          at: it.task.updated_at,
          userId: uid,
          kind: "协助",
          title: b.title,
          evidence: `节点「${label}」满意度 ${sat}/5`,
          trigger: "已完成节点的协作满意度",
          target: { type: "branch", id: b.id, label: `${b.title} / ${label}` },
          delta,
        });
      }
    }

    if (!rated) continue;

    if (!byOwner.has(b.owner_user_id)) {
      byOwner.set(b.owner_user_id, {
        cost: 0,
        value: 0,
        at: ratedAt || b.approved_at || b.updated_at,
        branches: [],
      });
    }
    const bag = byOwner.get(b.owner_user_id);
    const stamp = ratedAt || b.updated_at || b.approved_at;
    if (stamp && stamp > bag.at) bag.at = stamp;

    const slices = totalNodes
      ? doneItems.map((it) => ({
          userId: personUserId(it.node.lead, users) || b.owner_user_id,
          label: it.node.deliverable || "节点",
          nodeId: it.node.id || it.node.deliverable || "node",
          taskId: it.task.id,
        }))
      : [{ userId: b.owner_user_id, label: b.title, nodeId: "", taskId: "" }];
    const shareValue = totalNodes ? (b.value_score || 0) / totalNodes : b.value_score || 0;
    const shareCost = totalNodes ? (b.estimate_cost || 0) / totalNodes : b.estimate_cost || 0;
    const shareScore = shareValue * qualityFactor;
    for (const slice of slices) {
      if (!byOwner.has(slice.userId)) {
        byOwner.set(slice.userId, { cost: 0, value: 0, at: stamp, branches: [] });
      }
      const who = byOwner.get(slice.userId);
      who.cost += shareCost;
      who.value += shareValue;
      who.branches.push({
        id: b.id,
        title: slice.label,
        estimate_cost: shareCost,
        updated_at: b.updated_at,
        approved_at: b.approved_at,
      });
      if (stamp && (!who.at || stamp > who.at)) who.at = stamp;
      push({
        id: totalNodes ? `value_${b.id}_${slice.taskId}_${slice.nodeId}` : `value_${b.id}`,
        at: ratedAt || b.approved_at || b.updated_at || b.created_at,
        userId: slice.userId,
        kind: "价值入账",
        title: b.title,
        evidence: totalNodes
          ? `节点「${slice.label}」已完成，分摊价值分 ${r2(shareValue)} × 结果系数 ${qualityFactor}（${qualityName}）`
          : `价值分 ${b.value_score} × 结果系数 ${qualityFactor}（${qualityName}）`,
        trigger: "结果评价已给出",
        target: { type: "branch", id: b.id, label: totalNodes ? `${b.title} / ${slice.label}` : b.title },
        delta: shareScore,
      });
    }
  }

  for (const [userId, bag] of byOwner) {
    if (!(bag.cost > 0) || !(bag.value > 0)) continue;
    const penalty = mu * (bag.cost / Math.max(1, bag.value));
    if (!penalty) continue;
    const priced = bag.branches.filter((b) => (b.estimate_cost || 0) > 0);
    let used = 0;
    priced.forEach((b, i) => {
      const share =
        i === priced.length - 1 ? penalty - used : penalty * ((b.estimate_cost || 0) / bag.cost);
      used += share;
      push({
        id: `cost_${userId}_${b.id}_${i}`,
        at: b.updated_at || b.approved_at || bag.at,
        userId,
        kind: "成本效率",
        title: b.title,
        evidence: `这件事成本 ¥${r2(b.estimate_cost)}，按已评价价值分摊扣分`,
        trigger: "已评价枝的成本相对价值",
        target: { type: "branch", id: b.id, label: b.title },
        delta: -share,
      });
    });
  }

  for (const a of assistsDone) {
    const branch = branches.find((b) => b.id === a.branch_id);
    const delta = assistW * (branch?.value_score || 0);
    if (!delta) continue;
    push({
      id: `assist_${a.id}`,
      at: a.updated_at || a.created_at,
      userId: a.to_user_id,
      kind: "协助",
      title: branch?.title || "协助",
      evidence: a.content || "协助完成",
      trigger: "协助标记完成",
      target: branch ? { type: "branch", id: branch.id, label: branch.title } : null,
      delta,
    });
  }

  for (const s of adopted) {
    const label = (s.content || "建议").slice(0, 42);
    push({
      id: `sug_${s.id}`,
      at: s.decided_at || s.updated_at,
      userId: s.author_user_id,
      kind: "建议采纳",
      title: "建议被采纳",
      evidence: label,
      trigger: "建议被采纳",
      target: { type: "suggestion", id: s.id, label },
      delta: Number(s.score_delta) || adoptPts,
    });
  }

  events.sort((a, b) => String(b.at || "").localeCompare(String(a.at || "")));

  // 人人从 0 起：先铺全员 0，再叠流水
  const totals = new Map(
    users.map((u) => [u.id, { userId: u.id, displayName: u.display_name, weight: 0 }])
  );
  for (const ev of events) {
    if (!totals.has(ev.userId)) {
      totals.set(ev.userId, { userId: ev.userId, displayName: ev.userName, weight: 0 });
    }
    totals.get(ev.userId).weight = r2(totals.get(ev.userId).weight + ev.delta);
  }
  const people = [...totals.values()].sort((a, b) => b.weight - a.weight);
  const positive = people.reduce((s, p) => s + Math.max(0, p.weight), 0);

  return {
    formula,
    params: {
      lambda,
      mu,
      assistWeight: assistW,
      suggestionAdoptPoints: adoptPts,
      unratedFactor: 0,
    },
    triggers: SCORE_TRIGGERS,
    people: people.map((p) => ({
      ...p,
      share: positive > 0 ? r2((Math.max(0, p.weight) / positive) * 100) : 0,
    })),
    events,
  };
}
