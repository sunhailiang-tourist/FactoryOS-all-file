/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/chains.ts
 * 作用：四职能主业务链演示数据
 * 怎么用：listChainsForRole · mvpCityCatalog.chains
 * 解决：M-03 工作台按钮/聊天意图真源；禁止页面内联链标题
 * 上游：types.ts · roles
 * 下游：index.ts · CityWorkbenchPage
 * 关联：plan Step7 · M-03 · M-08
 */
import type { MvpBusinessChain, MvpRoleId } from "./types";

export const MVP_CHAINS: readonly MvpBusinessChain[] = [
  {
    id: "chain-integrator-connect",
    roleId: "integrator",
    title: "钉钉金蝶连通自检",
    steps: ["选模板", "测连通", "记录结果"],
    primaryAction: "开始连通自检",
  },
  {
    id: "chain-tenant-admin-approve",
    roleId: "tenant_admin",
    title: "影子转开写审批",
    steps: ["看证明", "核对权限", "批准开写"],
    primaryAction: "提交开写审批",
  },
  {
    id: "chain-business-owner-sign",
    roleId: "business_owner",
    title: "Prove 业务双签",
    steps: ["打开证明", "确认口径", "签字确认"],
    primaryAction: "完成双签",
  },
  {
    id: "chain-supervisor-exception",
    roleId: "supervisor",
    title: "现场异常上报",
    steps: ["登记异常", "选责任人", "通知闭环"],
    primaryAction: "提交异常单",
  },
] as const;

/**
 * 功能：按职能取业务链。
 * 业务含义：工作台只展示当前角色可跑的主链。
 * 上游：MVP_CHAINS。
 * 下游：CityWorkbenchPage · 测试 T7-00。
 */
export function listChainsForRole(roleId: MvpRoleId): MvpBusinessChain[] {
  return MVP_CHAINS.filter((c) => c.roleId === roleId).map((c) => ({
    ...c,
    steps: [...c.steps],
  }));
}
