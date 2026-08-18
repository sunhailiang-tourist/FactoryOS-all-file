/**
 * 模块：src/apps/web-admin/src/router/modules/city-workbench/registry.ts
 * 作用：city-workbench 路由子表（ROUTE_MODULE_ENTRIES）
 * 怎么用：登记 permissions · lazy；glob 自动聚合
 * 解决：单模块路由与 pages/city-workbench 追踪链一一对应
 * 上游：pages/city-workbench/CityWorkbenchPage.lazy.tsx
 * 下游：router/registry.ts
 * 关联：pages/city-workbench/contracts/README.md · rbac permission city.workbench.view
 */
import type { RouteModuleEntry } from "@/router/types";

export const ROUTE_MODULE_ENTRIES: RouteModuleEntry[] = [
  {
    name: "city.workbench",
    moduleId: "city-workbench",
    layoutId: "city",
    path: "workbench",
    permissions: ["city.workbench.view"],
    summary: "职能工作台 · 按钮/聊天/多模态",
    lazy: async () => {
      const m = await import("@/pages/city-workbench/CityWorkbenchPage.lazy");
      return { Component: m.default };
    },
  },
];
