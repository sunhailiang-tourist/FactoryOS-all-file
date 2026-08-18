/**
 * 模块：src/apps/web-admin/src/rbac/modules/asset/registry.ts
 * 作用：asset 域权限子表
 * 怎么用：create:module 自动维护；evaluate 读取
 * 解决：module-id ↔ permission 模块化维护
 * 上游：pages/× · router permissions
 * 下游：rbac/core/evaluate.ts
 * 关联：rbac/contracts/README.md
 */
import type { Permission, Role } from "@/rbac/core/types";

export const RBAC_DOMAIN = "asset" as const;

export const MODULE_PERMISSIONS: Record<string, Permission> = {
  "asset-hub": "asset.hub.view",
};

const ALL_ASSET_VIEW: Permission[] = ["asset.hub.view"];

export const ROLE_PERMISSIONS: Record<Role, readonly Permission[]> = {
  integrator: ALL_ASSET_VIEW,
  admin: ALL_ASSET_VIEW,
  platform: ALL_ASSET_VIEW,
  business_owner: ALL_ASSET_VIEW,
  customer_it: ALL_ASSET_VIEW,
  operator: [],
};
