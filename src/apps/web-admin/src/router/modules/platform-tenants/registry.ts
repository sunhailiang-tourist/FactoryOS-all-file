/**
 * 模块：src/apps/web-admin/src/router/modules/platform-tenants/registry.ts
 * 作用：平台租户 路由子表（ROUTE_MODULE_ENTRIES）
 * 怎么用：登记 name/moduleId/layout/lazy；glob 自动聚合
 * 解决：单模块路由与 pages/platform-tenants 追踪链一一对应
 * 上游：pages/platform-tenants/PlatformTenantsPage.lazy.tsx
 * 下游：router/registry.ts
 * 关联：pages/platform-tenants/contracts/README.md
 */
import type { RouteModuleEntry } from "@/router/types";

export const ROUTE_MODULE_ENTRIES: RouteModuleEntry[] = [
  {
    name: "platform.tenants",
    moduleId: "platform-tenants",
    layoutId: "platform",
    path: "tenants",
    permissions: ["platform.tenants.view"],
    summary: "平台租户卡片 · 进入租户切 city 壳",
    lazy: async () => {
      const m = await import("@/pages/platform-tenants/PlatformTenantsPage.lazy");
      return { Component: m.default };
    },
  },
];
