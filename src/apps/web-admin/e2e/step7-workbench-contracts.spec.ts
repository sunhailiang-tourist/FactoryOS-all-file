/**
 * 模块：e2e/step7-workbench-contracts.spec.ts
 * 作用：Step7 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step7-workbench-contracts.spec.ts
 * 解决：确认工作台、业务链、AI 脚本已落盘且走 catalog
 * 上游：plan Step7
 * 下游：activate.sh e2e
 * 关联：M-03 · M-04 · M-05 · M-07 · M-08
 */
import { expect, test } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("Step7 workbench · source contracts", () => {
  test("T7-00 · chains 与 workbench 脚本已落盘", () => {
    expect(existsSync(path.join(root, "src/mocks/mvp-city/chains.ts"))).toBe(true);
    const chains = read("src/mocks/mvp-city/chains.ts");
    for (const role of ["integrator", "tenant_admin", "business_owner", "supervisor"]) {
      expect(chains).toContain(role);
    }
    const indexSrc = read("src/mocks/mvp-city/index.ts");
    expect(indexSrc).toContain("listChainsForRole");
    const scripts = read("src/mocks/mvp-city/ai-scripts.ts");
    expect(scripts).toContain('nodeId: "workbench"');
  });

  test("T7-01 · CityWorkbenchPage 走 catalog 且含三模式", () => {
    const pageRel = "src/pages/city-workbench/CityWorkbenchPage.lazy.tsx";
    const testRel = "src/pages/city-workbench/CityWorkbenchPage.test.tsx";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    expect(existsSync(path.join(root, testRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toContain("CityWorkbenchPage");
    expect(pageSrc).toContain("useMvpCityCatalog");
    expect(pageSrc).toContain("按钮");
    expect(pageSrc).toContain("聊天");
    expect(pageSrc).toContain("多模态");
    expect(pageSrc).toContain("语音");
    expect(pageSrc).toContain("扫码");
    expect(pageSrc).toContain("拍照");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(read(testRel)).toContain("T7-01");
  });

  test("T7-01b · 路由挂 city 壳且含 AiCoach", () => {
    const routerRel = "src/router/modules/city-workbench/registry.ts";
    expect(existsSync(path.join(root, routerRel))).toBe(true);
    const routerSrc = read(routerRel);
    expect(routerSrc).toContain('layoutId: "city"');
    expect(routerSrc).toContain('moduleId: "city-workbench"');
    expect(routerSrc).toContain("workbench");
    const pageSrc = read("src/pages/city-workbench/CityWorkbenchPage.lazy.tsx");
    expect(pageSrc).toContain("AiCoach");
  });
});
