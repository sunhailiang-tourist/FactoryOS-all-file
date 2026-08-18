/**
 * 模块：src/apps/web-admin/src/store/modules/mvp-session/mvp-session.store.ts
 * 作用：MVP 演示会话 — 端/角色/当前租户
 * 怎么用：useMvpSessionStore()；顶栏切换
 * 解决：平台管理 vs 租户用户职能上下文
 * 上游：mocks/mvp-city roles
 * 下游：layout · workbench（后续）
 * 关联：plan Step1 · T1-04
 */
import { create } from "zustand";
import type { MvpRoleId, MvpSurface } from "@/mocks/mvp-city";

type MvpSessionState = {
  surface: MvpSurface;
  role: MvpRoleId;
  tenantId: string | null;
  setSurface: (surface: MvpSurface) => void;
  setRole: (role: MvpRoleId) => void;
  setTenantId: (tenantId: string | null) => void;
  reset: () => void;
};

const INITIAL: Pick<MvpSessionState, "surface" | "role" | "tenantId"> = {
  surface: "tenant",
  role: "integrator",
  tenantId: "tenant-duo-dingtalk-kingdee",
};

export const useMvpSessionStore = create<MvpSessionState>((set) => ({
  ...INITIAL,
  setSurface: (surface) => set({ surface }),
  setRole: (role) => set({ role }),
  setTenantId: (tenantId) => set({ tenantId }),
  reset: () => set({ ...INITIAL }),
}));
