/**
 * 模块：src/apps/web-admin/src/router/modules/ops-pulse/registry.ts
 * 作用：ops-pulse 路由子表（ROUTE_MODULE_ENTRIES）
 * 怎么用：登记 permissions · lazy；glob 自动聚合
 * 解决：单模块路由与 pages/ops-pulse 追踪链一一对应
 * 上游：pages/ops-pulse/OpsPulsePage.lazy.tsx
 * 下游：router/registry.ts
 * 关联：pages/ops-pulse/contracts/README.md · rbac permission ops.pulse.view
 */
import type { RouteModuleEntry } from "@/router/types";

export const ROUTE_MODULE_ENTRIES: RouteModuleEntry[] = [
  {
    name: "ops.pulse",
    moduleId: "ops-pulse",
    layoutId: "city",
    path: "pulse",
    permissions: ["ops.pulse.view"],
    summary: "运营脉搏 · 卡点/通知/外呼/警告",
    lazy: async () => {
      const m = await import("@/pages/ops-pulse/OpsPulsePage.lazy");
      return { Component: m.default };
    },
  },
];
