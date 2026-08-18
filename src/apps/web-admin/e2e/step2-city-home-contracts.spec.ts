/**
 * 模块：e2e/step2-city-home-contracts.spec.ts
 * 作用：Step2 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step2-city-home-contracts.spec.ts
 * 解决：确认 city-home / city·platform layout / catalog query 已落盘且页面不内联假数据
 * 上游：plan Step2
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

test.describe("Step2 city-home + SaaS 壳 · source contracts", () => {
  test("T2-01 · city-home 源码与测试已落盘", () => {
    const pageRel = "src/pages/city-home/CityHomePage.lazy.tsx";
    const testRel = "src/pages/city-home/CityHomePage.test.tsx";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    expect(existsSync(path.join(root, testRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toContain("CityHomePage");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(read(testRel)).toContain("T2-01");
  });

  test("T2-05 · city / platform layout 已落盘", () => {
    expect(existsSync(path.join(root, "src/layout/modules/city/registry.ts"))).toBe(true);
    expect(existsSync(path.join(root, "src/layout/modules/platform/registry.ts"))).toBe(true);
    expect(read("src/layout/modules/city/registry.ts")).toContain('pathPrefix: "/city"');
    expect(read("src/layout/modules/platform/registry.ts")).toContain('pathPrefix: "/platform"');
    expect(existsSync(path.join(root, "src/layout/modules/city/CityShellLayout.test.tsx"))).toBe(
      true,
    );
  });

  test("T2-06 · useMvpCityCatalog 已落盘", () => {
    const hookRel = "src/api/query/hooks/useMvpCityCatalog.ts";
    expect(existsSync(path.join(root, hookRel))).toBe(true);
    const hookSrc = read(hookRel);
    expect(hookSrc).toContain("useMvpCityCatalog");
    expect(hookSrc).toMatch(/mvp-city\/catalog/);
  });
});
