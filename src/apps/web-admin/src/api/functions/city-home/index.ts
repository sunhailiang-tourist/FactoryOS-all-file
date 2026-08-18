/**
 * 模块：src/apps/web-admin/src/api/functions/city-home/index.ts
 * 作用：city-home API barrel
 * 怎么用：import from '@/api/functions/city-home'
 * 解决：模块 API 公共出口
 * 上游：api/functions/city-home/registry.ts · catalog.fn
 * 下游：api/query/hooks/useMvpCityCatalog
 * 关联：pages/city-home/contracts/README.md
 */
export { getMvpCityCatalog } from "./catalog.fn";
export { API_MODULE_ENTRIES } from "./registry";
