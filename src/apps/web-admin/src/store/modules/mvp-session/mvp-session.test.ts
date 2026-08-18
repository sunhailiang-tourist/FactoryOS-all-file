/**
 * 模块：src/apps/web-admin/src/store/modules/mvp-session/mvp-session.test.ts
 * 作用：Step1 · mvp-session 角色会话契约（先红）
 * 怎么用：pnpm vitest run src/store/modules/mvp-session/mvp-session.test.ts
 * 解决：平台/租户职能切换可测
 * 上游：plan Step1 · mvp-session.store（Dev 实现）
 * 下游：Step1 验收
 * 关联：Step1-role
 *
 * 落盘说明：复制到 src/store/modules/mvp-session/mvp-session.test.ts（须 code.ok）
 */
import { beforeEach, describe, expect, it } from "vitest";
import { useMvpSessionStore } from "./mvp-session.store";

describe("mvp-session", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  it("T1-04 · 可切换端与角色并读回", () => {
    const api = useMvpSessionStore.getState();
    api.setSurface("platform");
    api.setRole("platform_admin");
    api.setTenantId("tenant-duo-dingtalk-kingdee");
    expect(useMvpSessionStore.getState().surface).toBe("platform");
    expect(useMvpSessionStore.getState().role).toBe("platform_admin");
    expect(useMvpSessionStore.getState().tenantId).toBe("tenant-duo-dingtalk-kingdee");

    api.setSurface("tenant");
    api.setRole("integrator");
    expect(useMvpSessionStore.getState().surface).toBe("tenant");
    expect(useMvpSessionStore.getState().role).toBe("integrator");
  });
});
