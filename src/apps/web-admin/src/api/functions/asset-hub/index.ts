/**
 * 模块：src/apps/web-admin/src/api/functions/asset-hub/index.ts
 * 作用：asset-hub API barrel
 * 怎么用：import from '@/api/functions/asset-hub'
 * 解决：模块 API 公共出口
 * 上游：api/functions/asset-hub/registry.ts
 * 下游：复用 useMvpCityCatalog（无本模块专用 hook）
 * 关联：pages/asset-hub/contracts/README.md
 */
export * from "./registry";
