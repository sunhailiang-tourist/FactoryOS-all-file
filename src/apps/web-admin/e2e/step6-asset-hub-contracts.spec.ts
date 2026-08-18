/**
 * 模块：e2e/step6-asset-hub-contracts.spec.ts
 * 作用：Step6 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step6-asset-hub-contracts.spec.ts
 * 解决：确认 asset-hub 已落盘、走 catalog、挂 city 壳、有 AI 脚本
 * 上游：plan Step6
 * 下游：activate.sh e2e
 * 关联：M-02 · M-07 · M-08
 */
import { expect, test } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("Step6 asset-hub · source contracts", () => {
  test("T6-00 · ai-scripts 含 asset-hub", () => {
    const src = read("src/mocks/mvp-city/ai-scripts.ts");
    expect(src).toContain('nodeId: "asset-hub"');
    expect(src).toContain("复用");
  });

  test("T6-01 · AssetHubPage 走 catalog 且列表/向导已落盘", () => {
    const pageRel = "src/pages/asset-hub/AssetHubPage.lazy.tsx";
    const testRel = "src/pages/asset-hub/AssetHubPage.test.tsx";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    expect(existsSync(path.join(root, testRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toContain("AssetHubPage");
    expect(pageSrc).toContain("useMvpCityCatalog");
    expect(pageSrc).toContain("复用到新租户");
    expect(pageSrc).toContain("选包");
    expect(pageSrc).toContain("差量确认");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(read(testRel)).toContain("T6-01");
  });

  test("T6-01b · 路由挂 city 壳且含 AiCoach", () => {
    const routerRel = "src/router/modules/asset-hub/registry.ts";
    expect(existsSync(path.join(root, routerRel))).toBe(true);
    const routerSrc = read(routerRel);
    expect(routerSrc).toContain('layoutId: "city"');
    expect(routerSrc).toContain('moduleId: "asset-hub"');
    expect(routerSrc).toContain("hub");
    const pageSrc = read("src/pages/asset-hub/AssetHubPage.lazy.tsx");
    expect(pageSrc).toContain("AiCoach");
  });
});
