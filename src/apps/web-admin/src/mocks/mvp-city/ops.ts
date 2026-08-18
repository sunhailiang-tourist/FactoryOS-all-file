/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/ops.ts
 * 作用：卡点/通知/外呼/警告演示数据
 * 怎么用：mvpCityCatalog.ops
 * 解决：运营脉搏 Mock 真源
 * 上游：types.ts
 * 下游：index.ts · ops-pulse（后续 Step）
 * 关联：M-02
 */
import type { MvpOpsBucket } from "./types";

export const MVP_OPS: MvpOpsBucket = {
  blockers: [
    {
      id: "blk-1",
      node: "Prove 双签",
      reason: "业务负责人未签字",
      ownerRole: "business_owner",
    },
  ],
  notifications: [
    {
      id: "ntf-1",
      channel: "IM · 钉钉",
      summary: "影子第 12/14 天：对账样例已通过",
      handled: false,
    },
  ],
  outbound: [
    {
      id: "out-1",
      target: "张工（实施）",
      reason: "金蝶凭证权限待开通",
      status: "pending",
    },
  ],
  alerts: [
    {
      id: "alt-1",
      level: "warn",
      source: "对账",
      summary: "演示租户无未解释 drift",
    },
  ],
};
