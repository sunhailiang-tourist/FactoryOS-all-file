/**
 * 模块：src/apps/web-admin/src/store/modules/city-workbench/city-workbench.store.ts
 * 作用：city-workbench 局部 UI 态（预留；执行记录走页面本地 state）
 * 怎么用：页面 import useCityWorkbenchStore（本 Step 未用）
 * 解决：模块局部 UI 状态与 API 层分离
 * 上游：pages/city-workbench
 * 下游：同模块页面组件
 * 关联：pages/city-workbench/contracts/README.md
 */
import { create } from "zustand";

type CityWorkbenchState = {
  /** 业务：最近执行的链 id（演示预留） */
  lastChainId: string | null;
  setLastChainId: (id: string | null) => void;
};

/**
 * 功能：职能工作台局部 UI store。
 * 业务含义：与 catalog Server State 分离；本 Step 执行态在页面 useState。
 * 上游：CityWorkbenchPage（可选）。
 * 下游：无。
 */
export const useCityWorkbenchStore = create<CityWorkbenchState>((set) => ({
  lastChainId: null,
  setLastChainId: (id) => set({ lastChainId: id }),
}));
