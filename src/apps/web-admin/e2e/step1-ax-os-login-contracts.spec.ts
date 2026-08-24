/**
 * 模块：e2e/step1-ax-os-login-contracts.spec.ts
 * 作用：Step1 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step1-ax-os-login-contracts.spec.ts
 * 解决：确认 AuthLoginPage / HubDiagram / /login 已落盘，且非 login.html 终稿
 * 上游：plan Step1
 * 下游：activate.sh e2e
 * 关联：V-01 · V-02
 */
import { expect, test } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("Step1 Ax OS 登录 · source contracts", () => {
  test("V-01 · AuthLoginPage / HubDiagram / layout auth 已落盘", () => {
    const pageRel = "src/pages/auth-login/AuthLoginPage.lazy.tsx";
    const hubRel = "src/pages/auth-login/components/HubDiagram.tsx";
    const layoutRel = "src/layout/modules/auth/registry.ts";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    expect(existsSync(path.join(root, hubRel))).toBe(true);
    expect(existsSync(path.join(root, layoutRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toContain("HubDiagram");
    expect(pageSrc).toContain("LoginFormCard");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(read(hubRel)).toContain("DATA  HUB");
    expect(read(layoutRel)).toContain('pathPrefix: "/login"');
  });

  test("V-01 · 默认路由指向 /login 且禁止 login.html 终稿", () => {
    const router = read("src/router/browser-router.tsx");
    expect(router).toContain('Navigate to="/login"');
    expect(router).not.toContain('Navigate to="/city"');
    const pageSrc = read("src/pages/auth-login/AuthLoginPage.lazy.tsx");
    expect(pageSrc).not.toMatch(/from ["'][^"']*login\.html/);
  });

  test("V-02 · 分端映射已落盘", () => {
    const dest = read("src/pages/auth-login/resolveLoginDestination.ts");
    expect(dest).toContain("platform_admin");
    expect(dest).toContain("/platform/tenants");
    expect(dest).toContain("integrator");
    expect(read("src/pages/auth-login/AuthLoginPage.test.tsx")).toContain("V-02");
  });
});
