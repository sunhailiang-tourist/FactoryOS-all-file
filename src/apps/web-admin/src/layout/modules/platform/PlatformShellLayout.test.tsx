/**
 * 模块：src/apps/web-admin/src/layout/modules/platform/PlatformShellLayout.test.tsx
 * 作用：Step2 · 平台壳接入五域 RTL
 * 怎么用：pnpm vitest run src/layout/modules/platform/PlatformShellLayout.test.tsx
 * 解决：平台治理与城市共用 AxAppShell
 * 上游：plan Step2 · PlatformShellLayout
 * 下游：Step2 验收
 * 关联：V-03
 */
import { screen } from "@testing-library/react";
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

describe("PlatformShellLayout · V-03", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
    useMvpSessionStore.getState().setSurface("platform");
    useMvpSessionStore.getState().setRole("platform_admin");
  });

  it("T2-05b · platform layout 登记 pathPrefix=/platform", () => {
    expect(getLayoutById("platform")?.pathPrefix).toBe("/platform");
  });

  it("T2-03b · 平台壳有五域导航且无城市四象限", () => {
    renderWithProviders(<PlatformRoute />, { route: "/platform" });
    expect(screen.getByRole("navigation", { name: "五域导航" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "平台治理" })).toBeInTheDocument();
    expect(screen.queryByText(/接入健康/)).not.toBeInTheDocument();
    expect(screen.getByText("platform-outlet")).toBeInTheDocument();
  });
});
