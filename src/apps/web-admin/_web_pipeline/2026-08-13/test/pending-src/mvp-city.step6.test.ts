/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city.step6.test.ts
 * 作用：Step6 · AI 脚本覆盖资产中枢 nodeId
 * 怎么用：pnpm vitest run src/mocks/mvp-city.step6.test.ts
 * 解决：M-07 复用节点有脚本
 * 上游：plan Step6 · ai-scripts.ts（Dev 补齐）
 * 下游：Step6 验收
 * 关联：M-07
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/mocks/mvp-city.step6.test.ts
 */
import { describe, expect, it } from "vitest";
import { listAiScripts } from "@/mocks/mvp-city";

describe("mvp-city · Step6 AI 脚本", () => {
  it("T6-00 · AI 脚本覆盖 asset-hub 且建议含复用", () => {
    const script = listAiScripts().find((s) => s.nodeId === "asset-hub");
    expect(script).toBeDefined();
    expect(script!.suggestion).toMatch(/复用/);
  });
});
