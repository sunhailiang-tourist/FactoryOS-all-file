/**
 * 行 → API JSON 映射（下划线转驼峰）
 */
export function mapBranch(row) {
  if (!row) return null;
  return {
    id: row.id,
    projectId: row.project_id,
    parentId: row.parent_id,
    title: row.title,
    scenario: row.scenario,
    valueScore: row.value_score,
    estimateDays: row.estimate_days,
    estimateCost: row.estimate_cost,
    ownerUserId: row.owner_user_id,
    qualityBar: row.quality_bar,
    status: row.status,
    approvedAt: row.approved_at,
    approvedBy: row.approved_by,
    note: row.note,
    sortOrder: row.sort_order || 0,
    offsetX: Number(row.offset_x) || 0,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

export function mapBranchLink(row, interfaces = []) {
  if (!row) return null;
  return {
    id: row.id,
    projectId: row.project_id,
    fromId: row.from_id,
    toId: row.to_id,
    title: row.title || "",
    relation: row.relation,
    reason: row.reason,
    status: row.status,
    removeRelation: row.remove_relation,
    removeReason: row.remove_reason,
    createdBy: row.created_by,
    removedBy: row.removed_by,
    createdAt: row.created_at,
    removedAt: row.removed_at,
    interfaces,
  };
}

export function mapScenarioInterface(row) {
  if (!row) return null;
  return {
    id: row.id,
    linkId: row.link_id,
    apiKey: row.api_key,
    note: row.note,
    sortOrder: row.sort_order || 0,
    createdBy: row.created_by,
    createdAt: row.created_at,
  };
}

export function mapProject(row, extras = {}) {
  return {
    id: row.id,
    name: row.name,
    summary: row.summary,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
    ...extras,
  };
}

export function mapWeekly(row) {
  return {
    id: row.id,
    branchId: row.branch_id,
    weekKey: row.week_key,
    ownerUserId: row.owner_user_id,
    goals: JSON.parse(row.goals_json || "[]"),
    resultSummary: row.result_summary,
    resultQuality: row.result_quality,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

export function mapAssist(row) {
  return {
    id: row.id,
    fromUserId: row.from_user_id,
    toUserId: row.to_user_id,
    branchId: row.branch_id,
    weeklyPlanId: row.weekly_plan_id,
    content: row.content,
    dueDate: row.due_date,
    status: row.status,
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

export function mapTask(row) {
  return {
    id: row.id,
    projectId: row.project_id,
    branchId: row.branch_id,
    title: row.title,
    description: row.description,
    startDate: row.start_date || "",
    endDate: row.end_date || "",
    sealed: !!row.sealed,
    sealedAt: row.sealed_at,
    nodes: JSON.parse(row.nodes_json || "[]"),
    createdAt: row.created_at,
    updatedAt: row.updated_at,
  };
}

export function weekKeyOf(date = new Date()) {
  const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
  const dayNum = d.getUTCDay() || 7;
  d.setUTCDate(d.getUTCDate() + 4 - dayNum);
  const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
  const weekNo = Math.ceil(((d - yearStart) / 86400000 + 1) / 7);
  return `${d.getUTCFullYear()}-W${String(weekNo).padStart(2, "0")}`;
}

export function todayYmd() {
  const n = new Date();
  return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, "0")}-${String(n.getDate()).padStart(2, "0")}`;
}
