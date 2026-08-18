/**
 * 模块：e2e/step8-city-polish-contracts.spec.ts
 * 作用：Step8 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step8-city-polish-contracts.spec.ts
 * 解决：默认进城市、壳导航、象限可连点已落盘
 * 上游：plan Step8
 * 下游：activate.sh e2e
 * 关联：W-06 · M-01 · M-02
 */
import { expect, test } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("Step8 city polish · source contracts", () => {
  test("T8-00 · 默认进 /city 且 city-home 为 index", () => {
    const router = read("src/router/browser-router.tsx");
    expect(router).toContain('Navigate to="/city"');
    expect(router).not.toContain('Navigate to="/studio"');
    const homeReg = read("src/router/modules/city-home/registry.ts");
    expect(homeReg).toContain("index: true");
  });

  test("T8-01 · 城市壳含导航且平台管理落到租户页", () => {
    const shellRel = "src/layout/modules/city/CityShellLayout.tsx";
    expect(existsSync(path.join(root, shellRel))).toBe(true);
    const shell = read(shellRel);
    expect(shell).toContain("城市导航");
    expect(shell).toContain("/city/pulse");
    expect(shell).toContain("/city/hub");
    expect(shell).toContain("/city/workbench");
    expect(shell).toContain("/studio/connect");
    expect(shell).toContain("/platform/tenants");
    expect(read("src/layout/modules/city/CityShellLayout.step8.test.tsx")).toContain("T8-01");
  });

  test("T8-03 · 城市首页象限可连点且 Playwright 覆盖主路径", () => {
    const pageSrc = read("src/pages/city-home/CityHomePage.lazy.tsx");
    expect(pageSrc).toContain("/city/pulse");
    expect(pageSrc).toContain("/city/hub");
    expect(pageSrc).toContain("/studio/connect");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(read("src/pages/city-home/CityHomePage.step8.test.tsx")).toContain("T8-03");
    const cityE2e = read("e2e/city-shell.spec.ts");
    expect(cityE2e).toContain("/city/home");
    expect(cityE2e).toContain("/city/pulse");
    expect(cityE2e).toContain("/city/hub");
    expect(cityE2e).toContain("/city/workbench");
  });
});
