/**
 * 模块：src/apps/web-admin/src/layout/modules/auth/registry.ts
 * 作用：auth domain layout 子表（pathPrefix /login）
 * 怎么用：登记 AuthShellLayout；router layoutId=auth
 * 解决：登录页挂在 /login，与 /city /studio /platform 分离
 * 上游：layout/modules/auth/AuthShellLayout.tsx
 * 下游：router/modules/auth-login
 * 关联：layout/contracts/README.md · plan Step1
 */
import { AuthShellLayout } from "@/layout/modules/auth/AuthShellLayout";
import type { LayoutModuleEntry } from "@/layout/types";

export const LAYOUT_MODULE_ENTRIES: LayoutModuleEntry[] = [
  {
    id: "auth",
    pathPrefix: "/login",
    summary: "登录全屏透传壳（无五域侧栏）",
    component: AuthShellLayout,
  },
];
