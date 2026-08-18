/**
 * 模块：src/apps/web-admin/src/api/functions/ops-pulse/index.ts
 * 作用：ops-pulse API barrel
 * 怎么用：import from '@/api/functions/ops-pulse'
 * 解决：模块 API 公共出口
 * 上游：api/functions/ops-pulse/registry.ts
 * 下游：复用 useMvpCityCatalog（无本模块专用 hook）
 * 关联：pages/ops-pulse/contracts/README.md
 */
export * from "./registry";
