/**
 * 模块：src/apps/web-admin/src/mocks/handlers/mvp-city.ts
 * 作用：MVP 城市 MSW — 只读 mvp-city 目录
 * 怎么用：handlers/index 聚合
 * 解决：禁止 handler 内联业务假数据
 * 上游：@/mocks/mvp-city
 * 下游：MSW server/browser
 * 关联：M-08
 */
import { http, HttpResponse } from "msw";
import { mvpCityCatalog } from "@/mocks/mvp-city";

export const mvpCityHandlers = [
  http.get("/v1/mvp-city/catalog", () => HttpResponse.json(mvpCityCatalog)),
];
