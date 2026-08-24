/**
 * 模块：src/apps/web-admin/src/store/modules/auth-login/registry.ts
 * 作用：auth-login store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 自动聚合
 * 解决：模块 UI 状态与 pages/auth-login 契约一致
 * 上游：pages/auth-login
 * 下游：store/modules/auth-login/auth-login.store.ts
 * 关联：pages/auth-login/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "auth/login",
    moduleId: "auth-login",
    summary: "登录页局部 UI（最近提交账号）；角色落地走 mvp-session",
  },
];
