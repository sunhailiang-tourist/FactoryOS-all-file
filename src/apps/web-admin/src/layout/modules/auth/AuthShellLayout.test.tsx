/**
 * 模块：src/apps/web-admin/src/layout/modules/auth/AuthShellLayout.test.tsx
 * 作用：Step1 · auth layout 透传壳 RTL
 * 怎么用：pnpm vitest run src/layout/modules/auth/AuthShellLayout.test.tsx
 * 解决：pathPrefix=/login；无城市顶栏
 * 上游：plan Step1 · AuthShellLayout
 * 下游：Step1 验收
 * 关联：V-01
 */
import { screen } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { getLayoutById } from "@/layout/registry";
import { renderWithProviders } from "@/test/render";
import { AuthShellLayout } from "./AuthShellLayout";

function AuthRoute() {
  return (
    <Routes>
      <Route path="/login" element={<AuthShellLayout />}>
        <Route index element={<div>auth-outlet</div>} />
      </Route>
    </Routes>
  );
}

describe("AuthShellLayout · V-01", () => {
  it("T1-layout · auth layout 登记 pathPrefix=/login", () => {
    expect(getLayoutById("auth")?.pathPrefix).toBe("/login");
  });

  it("T1-layout · 透传 Outlet 且无城市导航", () => {
    renderWithProviders(<AuthRoute />, { route: "/login" });
    expect(screen.getByText("auth-outlet")).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: /城市导航/ })).not.toBeInTheDocument();
  });
});
