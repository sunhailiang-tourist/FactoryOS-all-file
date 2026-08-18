/**
 * 模块：src/apps/web-admin/src/store/modules/mvp-session/registry.ts
 * 作用：mvp-session store 子表登记
 * 怎么用：导出 STORE_MODULE_ENTRIES；glob 聚合
 * 解决：演示端/角色/租户会话与 mvp-city 契约可发现
 * 上游：plan Step1 · mocks/mvp-city roles
 * 下游：mvp-session.store.ts · store/registry.ts
 * 关联：store/contracts/README.md
 */
import type { StoreModuleEntry } from "@/store/types";

export const STORE_MODULE_ENTRIES: StoreModuleEntry[] = [
  {
    key: "mvp/session",
    moduleId: "mvp-session",
    summary: "MVP 演示会话（surface/role/tenantId）；假数据真源在 mocks/mvp-city",
  },
];
