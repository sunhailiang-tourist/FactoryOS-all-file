/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/tenants.ts
 * 作用：演示租户（双系统 / 五系统）
 * 怎么用：getDemoTenants
 * 解决：首客钉钉+金蝶与多系统客户故事
 * 上游：types.ts
 * 下游：index.ts · systems.ts
 * 关联：M-02 · M-08
 */
import type { MvpTenant } from "./types";

export const MVP_TENANTS: readonly MvpTenant[] = [
  {
    id: "tenant-duo-dingtalk-kingdee",
    name: "灯塔鞋业（钉钉+金蝶）",
    systemCount: 2,
    shadowMode: true,
    writeApproved: false,
    pathLabel: "Overlay · 双系统",
  },
  {
    id: "tenant-multi-five",
    name: "华东智造（五系统）",
    systemCount: 5,
    shadowMode: false,
    writeApproved: true,
    pathLabel: "Overlay · 五系统",
  },
] as const;
