/**
 * 模块：src/apps/web-admin/src/rbac/registry.ts
 * 作用：rbac 板块聚合各域子表
 * 怎么用：evaluate.ts import；harness 对账
 * 解决：多域权限可扩展
 * 上游：rbac/modules 下 studio · city · platform · ops · asset · auth
 * 下游：rbac/core/evaluate.ts
 * 关联：rbac/contracts/README.md
 */
import {
  MODULE_PERMISSIONS as STUDIO_MODULE_PERMISSIONS,
  RBAC_DOMAIN as STUDIO_DOMAIN,
  ROLE_PERMISSIONS as STUDIO_ROLE_PERMISSIONS,
} from "@/rbac/modules/studio/registry";
import {
  MODULE_PERMISSIONS as AUTH_MODULE_PERMISSIONS,
  RBAC_DOMAIN as AUTH_DOMAIN,
  ROLE_PERMISSIONS as AUTH_ROLE_PERMISSIONS,
} from "@/rbac/modules/auth/registry";
import {
  MODULE_PERMISSIONS as CITY_MODULE_PERMISSIONS,
  RBAC_DOMAIN as CITY_DOMAIN,
  ROLE_PERMISSIONS as CITY_ROLE_PERMISSIONS,
} from "@/rbac/modules/city/registry";
import {
  MODULE_PERMISSIONS as PLATFORM_MODULE_PERMISSIONS,
  RBAC_DOMAIN as PLATFORM_DOMAIN,
  ROLE_PERMISSIONS as PLATFORM_ROLE_PERMISSIONS,
} from "@/rbac/modules/platform/registry";
import {
  MODULE_PERMISSIONS as OPS_MODULE_PERMISSIONS,
  RBAC_DOMAIN as OPS_DOMAIN,
  ROLE_PERMISSIONS as OPS_ROLE_PERMISSIONS,
} from "@/rbac/modules/ops/registry";
import {
  MODULE_PERMISSIONS as ASSET_MODULE_PERMISSIONS,
  RBAC_DOMAIN as ASSET_DOMAIN,
  ROLE_PERMISSIONS as ASSET_ROLE_PERMISSIONS,
} from "@/rbac/modules/asset/registry";

export const RBAC_DOMAINS = [
  STUDIO_DOMAIN,
  CITY_DOMAIN,
  PLATFORM_DOMAIN,
  OPS_DOMAIN,
  ASSET_DOMAIN,
  AUTH_DOMAIN,
] as const;

/** 合并各域 module-id → permission。 */
export const MODULE_PERMISSIONS: Record<string, string> = {
  ...STUDIO_MODULE_PERMISSIONS,
  ...CITY_MODULE_PERMISSIONS,
  ...PLATFORM_MODULE_PERMISSIONS,
  ...OPS_MODULE_PERMISSIONS,
  ...ASSET_MODULE_PERMISSIONS,
  ...AUTH_MODULE_PERMISSIONS,
};

/**
 * 功能：按角色合并多域权限列表。
 * 业务含义：路由/按钮 RBAC 判定真源。
 * 上游：各域 ROLE_PERMISSIONS。
 * 下游：can() · canAccessRoute。
 */
export function getRolePermissions(role: string): readonly string[] {
  // 业务：合并 studio/city/platform/ops/asset/auth 各域权限，供路由过滤
  const merged = [
    ...(STUDIO_ROLE_PERMISSIONS[role] ?? []),
    ...(CITY_ROLE_PERMISSIONS[role] ?? []),
    ...(PLATFORM_ROLE_PERMISSIONS[role] ?? []),
    ...(OPS_ROLE_PERMISSIONS[role] ?? []),
    ...(ASSET_ROLE_PERMISSIONS[role] ?? []),
    ...(AUTH_ROLE_PERMISSIONS[role] ?? []),
  ];
  if (!merged.length) return [];
  return [...new Set(merged)];
}
