/**
 * 模块：src/apps/web-admin/src/mocks/handlers/ops-pulse.ts
 * 作用：ops-pulse MSW handlers
 * 怎么用：handlers/index.ts 聚合
 * 解决：无后端时本模块 API mock
 * 上游：api/functions/ops-pulse/×.fn.ts
 * 下游：mocks/server.ts
 * 关联：pages/ops-pulse/contracts/README.md
 */
import { http, HttpResponse } from "msw";

export const opspulseHandlers = [
  http.get("/v1/ops/pulse", () => HttpResponse.json({ moduleId: "ops-pulse", ok: true })),
];
