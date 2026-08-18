/**
 * 模块：src/apps/web-admin/src/store/modules/city-home/city-home.store.ts
 * 作用：city-home 局部 UI 态（预留；Server State 走 useMvpCityCatalog）
 * 怎么用：页面 import useCityHomeStore（本 Step 首页未用）
 * 解决：模块局部 UI 状态与 API 层分离
 * 上游：pages/city-home
 * 下游：同模块页面组件
 * 关联：pages/city-home/contracts/README.md
 */
import { create } from "zustand";

type CityHomeState = {
  /** 业务：AI 今日是否已点过采纳（演示反馈） */
  aiAdopted: boolean;
  setAiAdopted: (value: boolean) => void;
};

/**
 * 功能：城市首页局部 UI store。
 * 业务含义：与 catalog Server State 分离的纯 UI 标记。
 * 上游：CityHomePage（可选）。
 * 下游：无。
 */
export const useCityHomeStore = create<CityHomeState>((set) => ({
  aiAdopted: false,
  setAiAdopted: (value) => set({ aiAdopted: value }),
}));
