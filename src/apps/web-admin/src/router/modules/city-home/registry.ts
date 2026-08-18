/**
 * 模块：src/apps/web-admin/src/router/modules/city-home/registry.ts
 * 作用：城市首页 路由子表（ROUTE_MODULE_ENTRIES）
 * 怎么用：登记 name/moduleId/layout/lazy；glob 自动聚合到 router/registry.ts
 * 解决：/city（index）与 /city/home 同页；追踪链 module-id=city-home
 * 上游：pages/city-home/CityHomePage.lazy.tsx
 * 下游：router/registry.ts · router/compose.tsx
 * 关联：pages/city-home/contracts/README.md · plan Step8
 */
import type { RouteModuleEntry } from "@/router/types";

export const ROUTE_MODULE_ENTRIES: RouteModuleEntry[] = [
  {
    name: "city.home",
    moduleId: "city-home",
    layoutId: "city",
    index: true,
    path: "home",
    permissions: ["city.home.view"],
    summary: "城市首页 · /city 与 /city/home 四象限",
    lazy: async () => {
      const m = await import("@/pages/city-home/CityHomePage.lazy");
      return { Component: m.default };
    },
  },
];
