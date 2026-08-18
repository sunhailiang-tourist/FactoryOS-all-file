/**
 * 模块：src/apps/web-admin/src/store/modules/city-home/registry.ts
 * 作用：city-home store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 自动聚合
 * 解决：模块 UI 状态与 pages/city-home 契约一致
 * 上游：pages/city-home
 * 下游：store/modules/city-home/city-home.store.ts
 * 关联：pages/city-home/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "city/home",
    moduleId: "city-home",
    summary: "城市首页局部 UI（AI 采纳标记）；目录数据走 Query",
  },
];
