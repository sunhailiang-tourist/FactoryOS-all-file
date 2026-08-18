/**
 * 模块：src/apps/web-admin/src/store/modules/platform-tenants/registry.ts
 * 作用：platform-tenants store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 自动聚合
 * 解决：模块 UI 状态与 pages/platform-tenants 契约一致
 * 上游：pages/platform-tenants
 * 下游：store/modules/platform-tenants/platform-tenants.store.ts
 * 关联：pages/platform-tenants/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "platform/tenants",
    moduleId: "platform-tenants",
    summary: "平台租户页局部 UI；租户列表走 useMvpCityCatalog",
  },
];
