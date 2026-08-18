/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city.test.ts
 * 作用：Step1 · mvp-city 集中 Mock 契约（先红）
 * 怎么用：pnpm vitest run src/mocks/mvp-city.test.ts
 * 解决：M-08 假数据唯一真源可测
 * 上游：plan Step1 · mocks/mvp-city（Dev 实现）
 * 下游：Step1 验收
 * 关联：M-08 · W-04
 *
 * 落盘说明：因 Write src 须 code.ok，本文件先存 pipeline；
 * 「可以开始」后由 WebTest/Dev 复制到 src/mocks/mvp-city.test.ts
 */
import { describe, expect, it } from "vitest";
import {
  getDemoTenants,
  getSystemsForTenant,
  listAiScripts,
  listRoles,
  mvpCityCatalog,
} from "@/mocks/mvp-city";

describe("mvp-city · M-08 集中 Mock", () => {
  it("T1-01 · 导出目录含租户/系统/运营/资产/AI 脚本", () => {
    expect(mvpCityCatalog).toEqual(
      expect.objectContaining({
        tenants: expect.any(Array),
        systems: expect.any(Array),
        ops: expect.any(Object),
        assets: expect.any(Array),
        aiScripts: expect.any(Array),
      }),
    );
    expect(mvpCityCatalog.tenants.length).toBeGreaterThanOrEqual(2);
  });

  it("T1-01b · 存在钉钉+金蝶双系统租户与约五系统租户", () => {
    const tenants = getDemoTenants();
    const duo = tenants.find((t) => t.id === "tenant-duo-dingtalk-kingdee");
    const multi = tenants.find((t) => t.id === "tenant-multi-five");
    expect(duo).toBeDefined();
    expect(multi).toBeDefined();
    expect(getSystemsForTenant("tenant-duo-dingtalk-kingdee").map((s) => s.vendor)).toEqual(
      expect.arrayContaining(["dingtalk", "kingdee"]),
    );
    expect(getSystemsForTenant("tenant-multi-five").length).toBeGreaterThanOrEqual(5);
  });

  it("T1-02 · 角色枚举覆盖平台与租户职能", () => {
    const roles = listRoles().map((r) => r.id);
    expect(roles).toEqual(
      expect.arrayContaining([
        "platform_admin",
        "tenant_admin",
        "integrator",
        "business_owner",
        "supervisor",
      ]),
    );
    expect(listAiScripts().length).toBeGreaterThanOrEqual(1);
  });
});
