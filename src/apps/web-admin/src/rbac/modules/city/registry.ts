/**
 * 模块：src/apps/web-admin/src/rbac/modules/city/registry.ts
 * 作用：city 域权限子表
 * 怎么用：create:module 自动维护；evaluate 读取
 * 解决：module-id ↔ permission 模块化维护
 * 上游：pages/× · router permissions
 * 下游：rbac/core/evaluate.ts
 * 关联：rbac/contracts/README.md
 */
import type { Permission, Role } from "@/rbac/core/types";

export const RBAC_DOMAIN = "city" as const;

export const MODULE_PERMISSIONS: Record<string, Permission> = {
  "city-workbench": "city.workbench.view",
  "city-home": "city.home.view",
};

const ALL_CITY_VIEW: Permission[] = [
  "city.workbench.view",
  "city.home.view",
];

export const ROLE_PERMISSIONS: Record<Role, readonly Permission[]> = {
  integrator: ALL_CITY_VIEW,
  admin: ALL_CITY_VIEW,
  platform: ALL_CITY_VIEW,
  business_owner: ALL_CITY_VIEW,
  customer_it: ALL_CITY_VIEW,
  operator: [],
};
