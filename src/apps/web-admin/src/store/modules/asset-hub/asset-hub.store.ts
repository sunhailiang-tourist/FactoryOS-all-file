/**
 * 模块：src/apps/web-admin/src/store/modules/asset-hub/asset-hub.store.ts
 * 作用：asset-hub 局部 UI 态（预留；向导态走页面本地 state）
 * 怎么用：页面 import useAssetHubStore（本 Step 向导未用）
 * 解决：模块局部 UI 状态与 API 层分离
 * 上游：pages/asset-hub
 * 下游：同模块页面组件
 * 关联：pages/asset-hub/contracts/README.md
 */
import { create } from "zustand";

type AssetHubState = {
  /** 业务：最近完成复用的资产包 id（演示预留） */
  lastReusedPackId: string | null;
  setLastReusedPackId: (id: string | null) => void;
};

/**
 * 功能：资产中枢页局部 UI store。
 * 业务含义：与 catalog Server State 分离；本 Step 向导在页面 useState。
 * 上游：AssetHubPage（可选）。
 * 下游：无。
 */
export const useAssetHubStore = create<AssetHubState>((set) => ({
  lastReusedPackId: null,
  setLastReusedPackId: (id) => set({ lastReusedPackId: id }),
}));
