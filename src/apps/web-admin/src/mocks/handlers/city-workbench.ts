/**
 * 模块：src/apps/web-admin/src/mocks/handlers/city-workbench.ts
 * 作用：city-workbench MSW handlers
 * 怎么用：handlers/index.ts 聚合
 * 解决：无后端时本模块 API mock
 * 上游：api/functions/city-workbench/×.fn.ts
 * 下游：mocks/server.ts
 * 关联：pages/city-workbench/contracts/README.md
 */
import { http, HttpResponse } from "msw";

export const cityworkbenchHandlers = [
  http.get("/v1/city/workbench", () => HttpResponse.json({ moduleId: "city-workbench", ok: true })),
];
