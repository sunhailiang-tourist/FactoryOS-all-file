/**
 * 模块：e2e/step8-city-polish-contracts.spec.ts
 * 作用：城市壳/首页源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step8-city-polish-contracts.spec.ts
 * 解决：默认登录、五域导航、首页主路径已落盘
 * 上游：plan Step2
 * 下游：activate.sh e2e
 * 关联：V-03 · V-04 · W-06
 */
import { expect, test } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("city polish · source contracts", () => {
  test("T8-00 · 默认进 /login 且 city-home 为 index", () => {
    const router = read("src/router/browser-router.tsx");
    expect(router).toContain('Navigate to="/login"');
    expect(router).not.toContain('Navigate to="/studio"');
    const homeReg = read("src/router/modules/city-home/registry.ts");
    expect(homeReg).toContain("index: true");
  });

  test("T8-01 · 五域导航真源已落盘", () => {
    const navRel = "src/components/ax-shell/nav.ts";
    expect(existsSync(path.join(root, navRel))).toBe(true);
    const nav = read(navRel);
    expect(nav).toContain("制造全景");
    expect(nav).toContain("/city/pulse");
    expect(nav).toContain("/city/hub");
    expect(nav).toContain("/studio/connect");
    expect(nav).toContain("/platform/tenants");
    expect(nav).not.toMatch(/to:\s*"\/city\/workbench"/);
    expect(nav).not.toContain('label: "职能工作台"');
    expect(read("src/layout/modules/city/CityShellLayout.tsx")).toContain("AxAppShell");
    expect(read("src/layout/modules/city/CityShellLayout.step8.test.tsx")).toContain("T8-01");
  });

  test("T8-03 · 城市首页主路径可连点且 Playwright 覆盖", () => {
    const pageSrc = read("src/pages/city-home/CityHomePage.lazy.tsx");
    expect(pageSrc).toContain("/city/pulse");
    expect(pageSrc).toContain("/city/hub");
    expect(pageSrc).toContain("/studio/connect");
    expect(pageSrc).toContain("待办事项");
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
