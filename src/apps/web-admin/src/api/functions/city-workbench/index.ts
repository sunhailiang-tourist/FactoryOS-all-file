/**
 * 模块：src/apps/web-admin/src/api/functions/city-workbench/index.ts
 * 作用：city-workbench API barrel
 * 怎么用：import from '@/api/functions/city-workbench'
 * 解决：模块 API 公共出口
 * 上游：api/functions/city-workbench/registry.ts
 * 下游：复用 useMvpCityCatalog（无本模块专用 hook）
 * 关联：pages/city-workbench/contracts/README.md
 */
export * from "./registry";
