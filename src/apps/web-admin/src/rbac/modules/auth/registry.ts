/**
 * 模块：src/apps/web-admin/src/rbac/modules/auth/registry.ts
 * 作用：auth 域权限子表
 * 怎么用：create:module 自动维护；evaluate 读取
 * 解决：module-id ↔ permission 模块化维护
 * 上游：pages/auth-login · router permissions
 * 下游：rbac/core/evaluate.ts
 * 关联：rbac/contracts/README.md
 */
import type { Permission, Role } from "@/rbac/core/types";

export const RBAC_DOMAIN = "auth" as const;

export const MODULE_PERMISSIONS: Record<string, Permission> = {
  "auth-login": "auth.login.view",
};

const ALL_AUTH_VIEW: Permission[] = ["auth.login.view"];

/** 登录页对所有演示角色开放（无 SSO）。 */
export const ROLE_PERMISSIONS: Record<Role, readonly Permission[]> = {
  integrator: ALL_AUTH_VIEW,
  admin: ALL_AUTH_VIEW,
  platform: ALL_AUTH_VIEW,
  business_owner: ALL_AUTH_VIEW,
  customer_it: ALL_AUTH_VIEW,
  operator: ALL_AUTH_VIEW,
};
