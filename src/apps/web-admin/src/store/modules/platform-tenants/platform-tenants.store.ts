/**
 * 模块：src/apps/web-admin/src/store/modules/platform-tenants/platform-tenants.store.ts
 * 作用：platform-tenants 局部 UI 态（预留；列表走 useMvpCityCatalog）
 * 怎么用：页面 import usePlatformTenantsStore（本 Step 列表未用）
 * 解决：模块局部 UI 状态与 API 层分离
 * 上游：pages/platform-tenants
 * 下游：同模块页面组件
 * 关联：pages/platform-tenants/contracts/README.md
 */
import { create } from "zustand";

type PlatformTenantsState = {
  /** 业务：最近点过「进入」的租户 id（演示反馈） */
  lastEnteredId: string | null;
  setLastEnteredId: (id: string | null) => void;
};

/**
 * 功能：平台租户页局部 UI store。
 * 业务含义：与 catalog Server State 分离的纯 UI 标记。
 * 上游：PlatformTenantsPage（可选）。
 * 下游：无。
 */
export const usePlatformTenantsStore = create<PlatformTenantsState>((set) => ({
  lastEnteredId: null,
  setLastEnteredId: (id) => set({ lastEnteredId: id }),
}));
