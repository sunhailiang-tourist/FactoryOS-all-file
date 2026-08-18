/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/types.ts
 * 作用：MVP 智能城市演示 · 集中 Mock 类型
 * 怎么用：mvp-city 各数据文件与页面只读引用
 * 解决：M-08 假数据结构统一
 * 上游：plan Step1
 * 下游：tenants/systems/roles 等
 * 关联：materials M-08
 */

/** 平台/租户演示端 */
export type MvpSurface = "platform" | "tenant";

/** 演示职能角色 */
export type MvpRoleId =
  | "platform_admin"
  | "tenant_admin"
  | "integrator"
  | "business_owner"
  | "supervisor";

export type MvpRole = {
  id: MvpRoleId;
  label: string;
  surface: MvpSurface;
};

export type MvpSystemVendor =
  | "dingtalk"
  | "kingdee"
  | "mes"
  | "wms"
  | "oa"
  | "qms";

export type MvpSystem = {
  id: string;
  tenantId: string;
  vendor: MvpSystemVendor;
  displayName: string;
  status: "online" | "shadow" | "offline";
};

export type MvpTenant = {
  id: string;
  name: string;
  systemCount: number;
  shadowMode: boolean;
  writeApproved: boolean;
  pathLabel: string;
};

export type MvpOpsBucket = {
  blockers: Array<{ id: string; node: string; reason: string; ownerRole: MvpRoleId }>;
  notifications: Array<{ id: string; channel: string; summary: string; handled: boolean }>;
  outbound: Array<{ id: string; target: string; reason: string; status: "pending" | "done" }>;
  alerts: Array<{ id: string; level: "info" | "warn" | "critical"; source: string; summary: string }>;
};

export type MvpAssetPack = {
  id: string;
  name: string;
  version: string;
  systems: string[];
  sourceTenantId: string;
};

export type MvpAiScript = {
  id: string;
  nodeId: string;
  narration: string;
  suggestion: string;
};

/** 职能工作台主业务链 */
export type MvpBusinessChain = {
  id: string;
  roleId: MvpRoleId;
  title: string;
  steps: string[];
  primaryAction: string;
};

export type MvpCityCatalog = {
  tenants: MvpTenant[];
  systems: MvpSystem[];
  ops: MvpOpsBucket;
  assets: MvpAssetPack[];
  aiScripts: MvpAiScript[];
  roles: MvpRole[];
  chains: MvpBusinessChain[];
};
