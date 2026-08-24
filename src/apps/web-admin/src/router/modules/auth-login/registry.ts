/**
 * 模块：src/apps/web-admin/src/router/modules/auth-login/registry.ts
 * 作用：auth-login 路由子表（ROUTE_MODULE_ENTRIES）
 * 怎么用：登记 permissions · lazy；glob 自动聚合
 * 解决：单模块路由与 pages/auth-login 追踪链一一对应；/login 为 index
 * 上游：pages/auth-login/AuthLoginPage.lazy.tsx
 * 下游：router/registry.ts
 * 关联：pages/auth-login/contracts/README.md · rbac permission auth.login.view
 */
import type { RouteModuleEntry } from "@/router/types";

export const ROUTE_MODULE_ENTRIES: RouteModuleEntry[] = [
  {
    name: "auth.login",
    moduleId: "auth-login",
    layoutId: "auth",
    index: true,
    permissions: ["auth.login.view"],
    summary: "Ax OS 登录 · Make PageLogin 1:1 · /login",
    lazy: async () => {
      const m = await import("@/pages/auth-login/AuthLoginPage.lazy");
      return { Component: m.default };
    },
  },
];
