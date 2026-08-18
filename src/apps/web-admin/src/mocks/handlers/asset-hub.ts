/**
 * 模块：src/apps/web-admin/src/mocks/handlers/asset-hub.ts
 * 作用：asset-hub MSW handlers
 * 怎么用：handlers/index.ts 聚合
 * 解决：无后端时本模块 API mock
 * 上游：api/functions/asset-hub/×.fn.ts
 * 下游：mocks/server.ts
 * 关联：pages/asset-hub/contracts/README.md
 */
import { http, HttpResponse } from "msw";

export const assethubHandlers = [
  http.get("/v1/asset/hub", () => HttpResponse.json({ moduleId: "asset-hub", ok: true })),
];
