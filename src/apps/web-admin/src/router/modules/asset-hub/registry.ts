/**
 * 模块：src/apps/web-admin/src/router/modules/asset-hub/registry.ts
 * 作用：asset-hub 路由子表（ROUTE_MODULE_ENTRIES）
 * 怎么用：登记 permissions · lazy；glob 自动聚合
 * 解决：单模块路由与 pages/asset-hub 追踪链一一对应
 * 上游：pages/asset-hub/AssetHubPage.lazy.tsx
 * 下游：router/registry.ts
 * 关联：pages/asset-hub/contracts/README.md · rbac permission asset.hub.view
 */
import type { RouteModuleEntry } from "@/router/types";

export const ROUTE_MODULE_ENTRIES: RouteModuleEntry[] = [
  {
    name: "asset.hub",
    moduleId: "asset-hub",
    layoutId: "city",
    path: "hub",
    permissions: ["asset.hub.view"],
    summary: "资产中枢 · 包列表/摘要/复用向导",
    lazy: async () => {
      const m = await import("@/pages/asset-hub/AssetHubPage.lazy");
      return { Component: m.default };
    },
  },
];
