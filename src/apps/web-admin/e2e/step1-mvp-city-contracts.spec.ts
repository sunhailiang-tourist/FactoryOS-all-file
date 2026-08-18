/**
 * 模块：e2e/step1-mvp-city-contracts.spec.ts
 * 作用：Step1 源码契约哨兵（Vitest 为行为真源）
 * 怎么用：pnpm e2e
 * 解决：确认 mvp-city / AiCoach / session 已落盘
 * 上游：plan Step1
 * 下游：activate.sh e2e
 * 关联：M-07 · M-08
 */
import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test.describe("Step1 mvp-city + AiCoach · source contracts", () => {
  test("T1-01 · mvp-city 源码与测试已落盘", () => {
    const indexSrc = readFileSync(path.join(root, "src/mocks/mvp-city/index.ts"), "utf8");
    const tenantsSrc = readFileSync(path.join(root, "src/mocks/mvp-city/tenants.ts"), "utf8");
    const testSrc = readFileSync(path.join(root, "src/mocks/mvp-city.test.ts"), "utf8");
    expect(indexSrc).toContain("mvpCityCatalog");
    expect(tenantsSrc).toContain("tenant-duo-dingtalk-kingdee");
    expect(testSrc).toContain("T1-01");
  });

  test("T1-03 · AiCoach 源码与测试已落盘", () => {
    const comp = readFileSync(path.join(root, "src/components/ai-coach/AiCoach.tsx"), "utf8");
    const testSrc = readFileSync(path.join(root, "src/components/ai-coach/AiCoach.test.tsx"), "utf8");
    expect(comp).toContain("采纳");
    expect(testSrc).toContain("T1-03");
  });

  test("T1-04 · mvp-session 源码与测试已落盘", () => {
    const store = readFileSync(
      path.join(root, "src/store/modules/mvp-session/mvp-session.store.ts"),
      "utf8",
    );
    const testSrc = readFileSync(
      path.join(root, "src/store/modules/mvp-session/mvp-session.test.ts"),
      "utf8",
    );
    expect(store).toContain("useMvpSessionStore");
    expect(testSrc).toContain("T1-04");
  });
});
