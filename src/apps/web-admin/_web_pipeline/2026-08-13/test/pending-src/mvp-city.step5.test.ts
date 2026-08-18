/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city.step5.test.ts
 * 作用：Step5 · AI 脚本覆盖运营脉搏 nodeId
 * 怎么用：pnpm vitest run src/mocks/mvp-city.step5.test.ts
 * 解决：M-07 运营节点有「先打给谁」脚本
 * 上游：plan Step5 · ai-scripts.ts（Dev 补齐）
 * 下游：Step5 验收
 * 关联：M-07
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/mocks/mvp-city.step5.test.ts
 */
import { describe, expect, it } from "vitest";
import { listAiScripts, mvpCityCatalog } from "@/mocks/mvp-city";

describe("mvp-city · Step5 AI 脚本", () => {
  it("T5-00 · AI 脚本覆盖 ops-pulse 且建议先打给外呼对象", () => {
    const script = listAiScripts().find((s) => s.nodeId === "ops-pulse");
    expect(script).toBeDefined();
    expect(script!.suggestion).toMatch(/先打给/);
    const target = mvpCityCatalog.ops.outbound[0]?.target;
    expect(target).toBeDefined();
    expect(script!.suggestion).toContain(target!.slice(0, 2));
  });
});
