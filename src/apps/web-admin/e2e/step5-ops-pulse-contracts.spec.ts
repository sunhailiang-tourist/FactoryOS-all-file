/**
 * 模块：e2e/step5-ops-pulse-contracts.spec.ts
 * 作用：Step5 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step5-ops-pulse-contracts.spec.ts
 * 解决：确认 ops-pulse 已落盘、走 catalog、挂 city 壳、有 AI 脚本
 * 上游：plan Step5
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

test.describe("Step5 ops-pulse · source contracts", () => {
  test("T5-00 · ai-scripts 含 ops-pulse", () => {
    const src = read("src/mocks/mvp-city/ai-scripts.ts");
    expect(src).toContain('nodeId: "ops-pulse"');
    expect(src).toContain("先打给");
  });

  test("T5-01 · OpsPulsePage 走 catalog 且四卡/处理入口已落盘", () => {
    const pageRel = "src/pages/ops-pulse/OpsPulsePage.lazy.tsx";
    const testRel = "src/pages/ops-pulse/OpsPulsePage.test.tsx";
    expect(existsSync(path.join(root, pageRel))).toBe(true);
    expect(existsSync(path.join(root, testRel))).toBe(true);
    const pageSrc = read(pageRel);
    expect(pageSrc).toContain("OpsPulsePage");
    expect(pageSrc).toContain("useMvpCityCatalog");
    expect(pageSrc).toContain("卡点");
    expect(pageSrc).toContain("通知");
    expect(pageSrc).toContain("外呼");
    expect(pageSrc).toContain("警告");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
    expect(read(testRel)).toContain("T5-01");
  });

  test("T5-01b · 路由挂 city 壳且含 AiCoach", () => {
    const routerRel = "src/router/modules/ops-pulse/registry.ts";
    expect(existsSync(path.join(root, routerRel))).toBe(true);
    const routerSrc = read(routerRel);
    expect(routerSrc).toContain('layoutId: "city"');
    expect(routerSrc).toContain('moduleId: "ops-pulse"');
    expect(routerSrc).toContain("pulse");
    const pageSrc = read("src/pages/ops-pulse/OpsPulsePage.lazy.tsx");
    expect(pageSrc).toContain("AiCoach");
  });
});
