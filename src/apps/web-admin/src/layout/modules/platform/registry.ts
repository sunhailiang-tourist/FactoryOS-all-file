/**
 * 模块：src/apps/web-admin/src/layout/modules/platform/registry.ts
 * 作用：platform domain layout 子表（pathPrefix /platform）
 * 怎么用：登记 PlatformShellLayout；router layoutId=platform
 * 解决：平台管理端与租户城市壳分离
 * 上游：layout/modules/platform/PlatformShellLayout.tsx
 * 下游：platform-tenants（Step 3）
 * 关联：layout/contracts/README.md · plan Step2
 */
import { PlatformShellLayout } from "@/layout/modules/platform/PlatformShellLayout";
import type { LayoutModuleEntry } from "@/layout/types";

export const LAYOUT_MODULE_ENTRIES: LayoutModuleEntry[] = [
  {
    id: "platform",
    pathPrefix: "/platform",
    summary: "MVP 平台管理端壳",
    component: PlatformShellLayout,
  },
];
