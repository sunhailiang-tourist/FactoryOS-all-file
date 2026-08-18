/**
 * 模块：src/apps/web-admin/src/rbac/modules/ops/registry.ts
 * 作用：ops 域权限子表
 * 怎么用：create:module 自动维护；evaluate 读取
 * 解决：module-id ↔ permission 模块化维护
 * 上游：pages/× · router permissions
 * 下游：rbac/core/evaluate.ts
 * 关联：rbac/contracts/README.md
 */
import type { Permission, Role } from "@/rbac/core/types";

export const RBAC_DOMAIN = "ops" as const;

export const MODULE_PERMISSIONS: Record<string, Permission> = {
  "ops-pulse": "ops.pulse.view",
};

const ALL_OPS_VIEW: Permission[] = ["ops.pulse.view"];

export const ROLE_PERMISSIONS: Record<Role, readonly Permission[]> = {
  integrator: ALL_OPS_VIEW,
  admin: ALL_OPS_VIEW,
  platform: ALL_OPS_VIEW,
  business_owner: ALL_OPS_VIEW,
  customer_it: ALL_OPS_VIEW,
  operator: [],
};
