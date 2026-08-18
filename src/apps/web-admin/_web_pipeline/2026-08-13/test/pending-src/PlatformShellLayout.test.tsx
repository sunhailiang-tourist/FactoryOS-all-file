/**
 * 模块：src/apps/web-admin/src/layout/modules/platform/PlatformShellLayout.test.tsx
 * 作用：Step2 · 平台端壳 RTL（先红）
 * 怎么用：pnpm vitest run src/layout/modules/platform/PlatformShellLayout.test.tsx
 * 解决：M-01 平台管理入口与租户壳可区分
 * 上游：plan Step2 · PlatformShellLayout（Dev 实现）
 * 下游：Step2 验收
 * 关联：M-01
 *
 * 落盘说明：复制到 src/layout/modules/platform/PlatformShellLayout.test.tsx（须 code.ok）
 */
import { screen, waitFor } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it } from "vitest";
import { getLayoutById } from "@/layout/registry";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithProviders } from "@/test/render";
import { PlatformShellLayout } from "./PlatformShellLayout";

function PlatformRoute() {
  return (
    <Routes>
      <Route path="/platform/*" element={<PlatformShellLayout />}>
        <Route index element={<div>platform-outlet</div>} />
      </Route>
    </Routes>
  );
}

describe("PlatformShellLayout · M-01", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
    useMvpSessionStore.getState().setSurface("platform");
    useMvpSessionStore.getState().setRole("platform_admin");
  });

  it("T2-05b · platform layout 登记 pathPrefix=/platform", () => {
    expect(getLayoutById("platform")?.pathPrefix).toBe("/platform");
  });

  it("T2-03b · 平台壳展示平台管理而非城市四象限", async () => {
    renderWithProviders(<PlatformRoute />, { route: "/platform" });
    await waitFor(() => {
      expect(screen.getByText(/平台管理/)).toBeInTheDocument();
    });
    expect(screen.queryByText(/接入健康/)).not.toBeInTheDocument();
    expect(screen.getByText("platform-outlet")).toBeInTheDocument();
  });
});
