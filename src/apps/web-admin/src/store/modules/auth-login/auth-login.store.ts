/**
 * 模块：src/apps/web-admin/src/store/modules/auth-login/auth-login.store.ts
 * 作用：登录页局部 UI 态（最近一次提交的账号）
 * 怎么用：页面 import useAuthLoginStore
 * 解决：与 mvp-session 分离；不接 Server State
 * 上游：pages/auth-login
 * 下游：同模块页面组件
 * 关联：pages/auth-login/contracts/README.md
 */
import { create } from "zustand";

type AuthLoginState = {
  /** 业务：最近一次点击登录时的企业账号（演示回显/测试探针） */
  lastAccount: string;
  setLastAccount: (value: string) => void;
};

/**
 * 功能：登录页局部 UI store。
 * 业务含义：记录提交账号；角色落地走 mvp-session。
 * 上游：AuthLoginPage。
 * 下游：测试探针。
 */
export const useAuthLoginStore = create<AuthLoginState>((set) => ({
  lastAccount: "",
  setLastAccount: (lastAccount) => set({ lastAccount }),
}));
