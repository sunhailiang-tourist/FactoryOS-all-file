/**
 * 模块：src/apps/web-admin/src/store/modules/ops-pulse/ops-pulse.store.ts
 * 作用：ops-pulse 局部 UI 态（预留；处理态走页面本地 state）
 * 怎么用：页面 import useOpsPulseStore（本 Step 四卡未用）
 * 解决：模块局部 UI 状态与 API 层分离
 * 上游：pages/ops-pulse
 * 下游：同模块页面组件
 * 关联：pages/ops-pulse/contracts/README.md
 */
import { create } from "zustand";

type OpsPulseState = {
  /** 业务：最近采纳 AI 建议的时间戳（演示预留） */
  lastAdoptedAt: string | null;
  setLastAdoptedAt: (iso: string | null) => void;
};

/**
 * 功能：运营脉搏页局部 UI store。
 * 业务含义：与 catalog Server State 分离；本 Step 处理态在页面 useState。
 * 上游：OpsPulsePage（可选）。
 * 下游：无。
 */
export const useOpsPulseStore = create<OpsPulseState>((set) => ({
  lastAdoptedAt: null,
  setLastAdoptedAt: (iso) => set({ lastAdoptedAt: iso }),
}));
