/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city.step4.test.ts
 * 作用：Step4 · AI 脚本覆盖 Studio 六步 nodeId
 * 怎么用：pnpm vitest run src/mocks/mvp-city.step4.test.ts
 * 解决：M-07 接入路径全节点有脚本
 * 上游：plan Step4 · ai-scripts.ts（Dev 补齐）
 * 下游：Step4 验收
 * 关联：M-07
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/mocks/mvp-city.step4.test.ts（勿覆盖既有 mvp-city.test.ts）
 */
import { describe, expect, it } from "vitest";
import { listAiScripts } from "@/mocks/mvp-city";

describe("mvp-city · Step4 AI 脚本", () => {
  it("T4-00 · AI 脚本覆盖 Studio 六步 nodeId", () => {
    const nodes = listAiScripts().map((s) => s.nodeId);
    expect(nodes).toEqual(
      expect.arrayContaining(["connect", "discover", "map", "prove", "freeze", "export"]),
    );
  });
});
