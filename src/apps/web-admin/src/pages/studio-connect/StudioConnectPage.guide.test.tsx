/**
 * 模块：src/apps/web-admin/src/pages/studio-connect/StudioConnectPage.guide.test.tsx
 * 作用：Step4 · Connect 钉钉+金蝶一键 / 五系统模板 RTL
 * 怎么用：pnpm vitest run src/pages/studio-connect/StudioConnectPage.guide.test.tsx
 * 解决：M-02 接入主故事可选模板
 * 上游：plan Step4 · StudioConnectPage
 * 下游：Step4 验收
 * 关联：M-02 · M-08
 */
import { cleanup, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { getSystemsForTenant } from "@/mocks/mvp-city";
import { renderWithProviders } from "@/test/render";
import StudioConnectPage from "./StudioConnectPage.lazy";

describe("StudioConnectPage · 模板 · M-02", () => {
  afterEach(() => {
    cleanup();
  });

  it("T4-02 · 一键填充双系统示例展示钉钉与金蝶", async () => {
    const user = userEvent.setup();
    const duo = getSystemsForTenant("tenant-duo-dingtalk-kingdee");
    renderWithProviders(<StudioConnectPage />);

    await user.click(await screen.findByRole("button", { name: /一键填充双系统示例/ }));
    expect(duo.map((s) => s.vendor)).toEqual(expect.arrayContaining(["dingtalk", "kingdee"]));
    for (const sys of duo) {
      expect(await screen.findByText(sys.displayName)).toBeInTheDocument();
    }
  });

  it("T4-03 · 五系统客户模板列出不少于 5 个系统", async () => {
    const user = userEvent.setup();
    const multi = getSystemsForTenant("tenant-multi-five");
    renderWithProviders(<StudioConnectPage />);

    await user.click(await screen.findByRole("button", { name: /五系统客户/ }));
    expect(multi.length).toBeGreaterThanOrEqual(5);
    for (const sys of multi) {
      expect(await screen.findByText(sys.displayName)).toBeInTheDocument();
    }
  });
});
