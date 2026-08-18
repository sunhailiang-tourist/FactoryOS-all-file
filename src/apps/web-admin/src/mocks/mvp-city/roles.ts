/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/roles.ts
 * 作用：演示角色枚举
 * 怎么用：listRoles / 会话切换
 * 解决：平台与租户职能分清
 * 上游：types.ts
 * 下游：index.ts · mvp-session
 * 关联：M-01
 */
import type { MvpRole } from "./types";

export const MVP_ROLES: readonly MvpRole[] = [
  { id: "platform_admin", label: "平台超管", surface: "platform" },
  { id: "tenant_admin", label: "租户管理员", surface: "tenant" },
  { id: "integrator", label: "实施顾问", surface: "tenant" },
  { id: "business_owner", label: "业务负责人", surface: "tenant" },
  { id: "supervisor", label: "现场主管", surface: "tenant" },
] as const;
