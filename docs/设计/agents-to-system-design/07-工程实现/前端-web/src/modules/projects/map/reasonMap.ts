/**
 * 结构预核 / 状态白话 map（列表与详情共用）。
 * 真源对齐：架构落地-优化步骤-功能详情向导化.md
 */

export const STRUCTURE_REASON_MAP: Record<string, string> = {
  empty_form_id: "无业务对象 FormId，多半是分组入口或失效菜单",
  objecttype_miss: "业务对象在元数据中不存在",
  objecttype_query_failed: "查询业务对象失败（库连不通或权限）",
  main_table_unparsed: "对象存在但解析不出主表（元数据 XML 不完整）",
  table_catalog_failed: "查物理表目录失败",
  physical_table_miss: "元数据有主表名，但库中无对应物理表",
  non_sop_hint: "名称命中设置/报表等规则，默认非独立 SOP",
  structure_ok: "结构预核通过",
};

export const GRADE_LABEL: Record<string, string> = {
  sop_ready: "结构已通过 · 可确认开拆",
  rea_reachable: "结构通过 · REA 证据可达",
  blocked: "已阻断 · 待确认",
  catalog_only: "仅目录",
};

export const LIFE_LABEL: Record<string, string> = {
  draft: "草稿",
  suspect: "存疑",
  standby: "已待命 · 可申请逆向",
  rejected: "已驳回",
};

export function explainStructureReason(code: string): string {
  return STRUCTURE_REASON_MAP[code] || code || "未知原因";
}

export function gradePlain(g?: string): string {
  return GRADE_LABEL[g || "catalog_only"] || g || "未知";
}

export function lifePlain(l?: string): string {
  return LIFE_LABEL[l || "draft"] || l || "未知";
}
