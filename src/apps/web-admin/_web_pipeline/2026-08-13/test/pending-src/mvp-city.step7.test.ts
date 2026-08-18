/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city.step7.test.ts
 * 作用：Step7 · 四职能业务链 + workbench AI 脚本
 * 怎么用：pnpm vitest run src/mocks/mvp-city.step7.test.ts
 * 解决：M-03/M-07 链与脚本集中在 mvp-city
 * 上游：plan Step7 · chains.ts / ai-scripts.ts（Dev 补齐）
 * 下游：Step7 验收
 * 关联：M-03 · M-07 · M-08
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/mocks/mvp-city.step7.test.ts
 */
import { describe, expect, it } from "vitest";
import { listAiScripts, listChainsForRole, mvpCityCatalog } from "@/mocks/mvp-city";

const DEMO_ROLES = ["integrator", "tenant_admin", "business_owner", "supervisor"] as const;

describe("mvp-city · Step7 业务链", () => {
  it("T7-00 · 四职能各有 ≥1 条链且脚本覆盖 workbench", () => {
    expect(mvpCityCatalog.chains.length).toBeGreaterThanOrEqual(4);
    for (const role of DEMO_ROLES) {
      const chains = listChainsForRole(role);
      expect(chains.length).toBeGreaterThanOrEqual(1);
      expect(chains[0].steps.length).toBeGreaterThanOrEqual(2);
      expect(chains[0].primaryAction.length).toBeGreaterThan(0);
    }
    const script = listAiScripts().find((s) => s.nodeId === "workbench");
    expect(script).toBeDefined();
  });
});
