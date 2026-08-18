/**
 * 模块：e2e/step3-platform-tenants-contracts.spec.ts
 * 作用：Step3 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step3-platform-tenants-contracts.spec.ts
 * 解决：确认 platform-tenants 已落盘且不内联假数据、不直引 functions/RQ
 * 上游：plan Step3
 * 下游：activate.sh e2e
 * 关联：M-01 · M-08 · R-WEB-04
 */
import { expect, test } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("Step3 platform-tenants · source contracts", () => {
  test("T3-01 · platform-tenants 源码与测试已落盘", () => {
    const pageRel = "src/pages/platform-tenants/PlatformTenantsPage.lazy.tsx";
    const testRel = "src/pages/platform-tenants/PlatformTenantsPage.test.tsx";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    expect(existsSync(path.join(root, testRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toContain("PlatformTenantsPage");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(pageSrc).toContain("useMvpCityCatalog");
    expect(read(testRel)).toContain("T3-01");
  });

  test("T3-03 · 进入租户切 city 壳（源码约定）", () => {
    const pageRel = "src/pages/platform-tenants/PlatformTenantsPage.lazy.tsx";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toMatch(/setTenantId/);
    expect(pageSrc).toMatch(/setSurface/);
    expect(pageSrc).toMatch(/\/city\/home/);
  });
});
