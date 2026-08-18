/**
 * 模块：src/apps/web-admin/src/api/functions/city-home/registry.ts
 * 作用：city-home API 子表
 * 怎么用：登记 id/method/path/fn
 * 解决：端点与实现文件 harness 可追踪
 * 上游：pages/city-home
 * 下游：api/functions/city-home/catalog.fn.ts
 * 关联：pages/city-home/contracts/README.md
 */
import type { ApiRegistryEntry } from "@/api/registry.types";

export const API_MODULE_ENTRIES: ApiRegistryEntry[] = [
  {
    id: "mvp.city.catalog",
    module: "city-home",
    routeName: "city.home",
    method: "GET",
    path: "/v1/mvp-city/catalog",
    fn: "getMvpCityCatalog",
    summary: "MVP 城市演示全量目录",
    problem: "首页四象限与壳层禁止内联假数据",
    usage: "useMvpCityCatalog → getMvpCityCatalog()",
    acIds: ["M-08"],
  },
];
