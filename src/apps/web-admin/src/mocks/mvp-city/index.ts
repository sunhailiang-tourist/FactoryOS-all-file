/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/index.ts
 * 作用：MVP 城市 Mock 唯一导出入口
 * 怎么用：import { mvpCityCatalog, getDemoTenants, listChainsForRole, ... } from '@/mocks/mvp-city'
 * 解决：M-08 集中假数据，禁止页面内联业务假数据
 * 上游：tenants/systems/roles/ops/assets/ai-scripts/chains
 * 下游：handlers/mvp-city · pages · AiCoach · session · workbench
 * 关联：plan Step1 · Step7 · M-08
 */
import { MVP_AI_SCRIPTS } from "./ai-scripts";
import { MVP_ASSETS } from "./assets";
import { listChainsForRole, MVP_CHAINS } from "./chains";
import { MVP_OPS } from "./ops";
import { MVP_ROLES } from "./roles";
import { MVP_SYSTEMS } from "./systems";
import { MVP_TENANTS } from "./tenants";
import type { MvpAiScript, MvpCityCatalog, MvpRole, MvpSystem, MvpTenant } from "./types";

export type * from "./types";
export { listChainsForRole };

/** 全量目录（页面/测试只读此对象或其 getter） */
export const mvpCityCatalog: MvpCityCatalog = {
  tenants: [...MVP_TENANTS],
  systems: [...MVP_SYSTEMS],
  ops: MVP_OPS,
  assets: [...MVP_ASSETS],
  aiScripts: [...MVP_AI_SCRIPTS],
  roles: [...MVP_ROLES],
  chains: MVP_CHAINS.map((c) => ({ ...c, steps: [...c.steps] })),
};

/**
 * 功能：列出演示租户。
 * 业务含义：平台管租户 / 故事线选客。
 * 上游：MVP_TENANTS。
 * 下游：platform-tenants · 测试 T1-01。
 */
export function getDemoTenants(): MvpTenant[] {
  return mvpCityCatalog.tenants;
}

/**
 * 功能：按租户取已接系统。
 * 业务含义：接入健康灯。
 * 上游：MVP_SYSTEMS。
 * 下游：city-home · 测试 T1-01b。
 */
export function getSystemsForTenant(tenantId: string): MvpSystem[] {
  return mvpCityCatalog.systems.filter((s) => s.tenantId === tenantId);
}

/**
 * 功能：列出演示角色。
 * 业务含义：顶栏职能切换。
 * 上游：MVP_ROLES。
 * 下游：mvp-session · 测试 T1-02。
 */
export function listRoles(): MvpRole[] {
  return mvpCityCatalog.roles;
}

/**
 * 功能：列出 AI 脚本。
 * 业务含义：全节点旁白建议。
 * 上游：MVP_AI_SCRIPTS。
 * 下游：AiCoach · 测试 T1-02。
 */
export function listAiScripts(): MvpAiScript[] {
  return mvpCityCatalog.aiScripts;
}
