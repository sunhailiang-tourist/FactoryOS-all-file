/**
 * 模块：src/apps/web-admin/src/mocks/handlers/auth-login.ts
 * 作用：auth-login MSW handlers
 * 怎么用：handlers/index.ts 聚合
 * 解决：无后端时本模块 API mock
 * 上游：api/functions/auth-login/×.fn.ts
 * 下游：mocks/server.ts
 * 关联：pages/auth-login/contracts/README.md
 */
import { http, HttpResponse } from "msw";

export const authloginHandlers = [
  http.get("/v1/auth/login", () => HttpResponse.json({ moduleId: "auth-login", ok: true })),
];
