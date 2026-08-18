/**
 * 模块：src/apps/web-admin/src/store/modules/city-workbench/registry.ts
 * 作用：city-workbench store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 自动聚合
 * 解决：模块 UI 状态与 pages/city-workbench 契约一致
 * 上游：pages/city-workbench
 * 下游：store/modules/city-workbench/city-workbench.store.ts
 * 关联：pages/city-workbench/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "city/workbench",
    moduleId: "city-workbench",
    summary: "职能工作台局部 UI（执行记录走页面本地 state）",
  },
];
