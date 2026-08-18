/**
 * 模块：src/apps/web-admin/src/rbac/modules/platform/registry.ts
 * 作用：platform 域权限子表
 * 怎么用：create:module 自动维护；evaluate 读取
 * 解决：module-id ↔ permission 模块化维护
 * 上游：pages/× · router permissions
 * 下游：rbac/core/evaluate.ts
 * 关联：rbac/contracts/README.md
 */
import type { Permission, Role } from "@/rbac/core/types";

export const RBAC_DOMAIN = "platform" as const;

export const MODULE_PERMISSIONS: Record<string, Permission> = {
  "platform-tenants": "platform.tenants.view",
};

const ALL_PLATFORM_VIEW: Permission[] = ["platform.tenants.view"];

export const ROLE_PERMISSIONS: Record<Role, readonly Permission[]> = {
  integrator: ALL_PLATFORM_VIEW,
  admin: ALL_PLATFORM_VIEW,
  platform: ALL_PLATFORM_VIEW,
  business_owner: ALL_PLATFORM_VIEW,
  customer_it: ALL_PLATFORM_VIEW,
  operator: [],
};
