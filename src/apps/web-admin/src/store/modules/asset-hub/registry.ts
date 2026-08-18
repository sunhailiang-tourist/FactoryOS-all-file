/**
 * 模块：src/apps/web-admin/src/store/modules/asset-hub/registry.ts
 * 作用：asset-hub store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 自动聚合
 * 解决：模块 UI 状态与 pages/asset-hub 契约一致
 * 上游：pages/asset-hub
 * 下游：store/modules/asset-hub/asset-hub.store.ts
 * 关联：pages/asset-hub/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "asset/hub",
    moduleId: "asset-hub",
    summary: "资产中枢局部 UI（向导态走页面本地 state）",
  },
];
