/**
 * 模块：src/apps/web-admin/src/layout/modules/city/registry.ts
 * 作用：city domain layout 子表（pathPrefix /city）
 * 怎么用：登记 CityShellLayout；router layoutId=city
 * 解决：租户侧城市演示共享顶栏壳
 * 上游：layout/modules/city/CityShellLayout.tsx
 * 下游：router/modules/city-home
 * 关联：layout/contracts/README.md · plan Step2
 */
import { CityShellLayout } from "@/layout/modules/city/CityShellLayout";
import type { LayoutModuleEntry } from "@/layout/types";

export const LAYOUT_MODULE_ENTRIES: LayoutModuleEntry[] = [
  {
    id: "city",
    pathPrefix: "/city",
    summary: "MVP 城市/租户演示壳（端切换·角色·AI）",
    component: CityShellLayout,
  },
];
