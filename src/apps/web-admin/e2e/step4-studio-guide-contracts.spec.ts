/**
 * 模块：e2e/step4-studio-guide-contracts.spec.ts
 * 作用：Step4 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm exec playwright test e2e/step4-studio-guide-contracts.spec.ts
 * 解决：确认六步脚本、Connect 模板、引导层已落盘且不改步名
 * 上游：plan Step4
 * 下游：activate.sh e2e
 * 关联：M-02 · M-06 · M-07 · M-08
 */
import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function read(rel: string): string {
  return readFileSync(path.join(root, rel), "utf8");
}

test.describe("Step4 studio guide · source contracts", () => {
  test("T4-00 · ai-scripts 含六步 nodeId", () => {
    const src = read("src/mocks/mvp-city/ai-scripts.ts");
    for (const node of ["connect", "discover", "map", "prove", "freeze", "export"]) {
      expect(src).toContain(`nodeId: "${node}"`);
    }
  });

  test("T4-01 · Connect 含引导与双系统/五系统模板且不内联租户名", () => {
    const pageSrc = read("src/pages/studio-connect/StudioConnectPage.lazy.tsx");
    expect(pageSrc).toContain("Connect · 连通");
    expect(pageSrc).toContain("本步引导");
    expect(pageSrc).toContain("一键填充双系统示例");
    expect(pageSrc).toContain("五系统客户");
    expect(pageSrc).not.toContain("灯塔鞋业");
    expect(pageSrc).not.toMatch(/from ["']@\/api\/functions/);
    expect(pageSrc).not.toMatch(/from ["']@tanstack\/react-query/);
  });

  test("T4-01b · 其余五步保留原标题并含本步引导", () => {
    const steps = [
      ["src/pages/studio-discover/StudioDiscoverPage.lazy.tsx", "Discover · 发现"],
      ["src/pages/studio-map/StudioMapPage.lazy.tsx", "Map · 映射"],
      ["src/pages/studio-prove/StudioProvePage.lazy.tsx", "Prove · 验证"],
      ["src/pages/studio-freeze/StudioFreezePage.lazy.tsx", "Freeze · 冻结"],
      ["src/pages/studio-export/StudioExportPage.lazy.tsx", "Export · 导出"],
    ] as const;
    for (const [rel, title] of steps) {
      const src = read(rel);
      expect(src).toContain(title);
      expect(src).toContain("本步引导");
      expect(src).toContain("AiCoach");
    }
  });
});
