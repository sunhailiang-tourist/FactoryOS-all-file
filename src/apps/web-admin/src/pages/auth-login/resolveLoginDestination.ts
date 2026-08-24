/**
 * 模块：src/apps/web-admin/src/pages/auth-login/resolveLoginDestination.ts
 * 作用：演示账号 → 角色/端/落地路径
 * 怎么用：AuthLoginPage 提交时调用
 * 解决：V-02 登录后分端（平台超管 vs 租户顾问）
 * 上游：LoginFormCard onLogin(account)
 * 下游：mvp-session · react-router navigate
 * 关联：plan Step1 · materials 默认假设 1
 */
import type { MvpRoleId, MvpSurface } from "@/mocks/mvp-city";

export type LoginDestination = {
  /** 写入会话的演示角色 */
  role: MvpRoleId;
  /** 平台端或租户端 */
  surface: MvpSurface;
  /** 登录后落地路径 */
  path: string;
};

/**
 * 功能：按企业账号映射登录后去向。
 * 业务含义：admin → 平台治理；其余 → 制造全景（租户实施顾问）。
 * 上游：AuthLoginPage 表单提交。
 * 下游：useMvpSessionStore · navigate。
 */
export function resolveLoginDestination(account: string): LoginDestination {
  const key = account.trim().toLowerCase();
  if (key === "admin") {
    return { role: "platform_admin", surface: "platform", path: "/platform/tenants" };
  }
  return { role: "integrator", surface: "tenant", path: "/city" };
}
