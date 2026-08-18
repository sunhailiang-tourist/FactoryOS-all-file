/**
 * 模块：src/apps/web-admin/src/store/modules/ops-pulse/registry.ts
 * 作用：ops-pulse store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 自动聚合
 * 解决：模块 UI 状态与 pages/ops-pulse 契约一致
 * 上游：pages/ops-pulse
 * 下游：store/modules/ops-pulse/ops-pulse.store.ts
 * 关联：pages/ops-pulse/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "ops/pulse",
    moduleId: "ops-pulse",
    summary: "运营脉搏局部 UI（处理态走页面本地 state）",
  },
];
