/**
 * 模块：src/apps/web-admin/src/layout/modules/city/CityShellLayout.test.tsx
 * 作用：Step2 · 城市壳接入五域导航 RTL
 * 怎么用：pnpm vitest run src/layout/modules/city/CityShellLayout.test.tsx
 * 解决：城市页走 AxAppShell，不再堆顶栏
 * 上游：plan Step2 · CityShellLayout
 * 下游：Step2 验收
 * 关联：V-03
 */
import { cleanup, screen } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { getLayoutById } from "@/layout/registry";
import { renderWithProviders } from "@/test/render";
import { CityShellLayout } from "./CityShellLayout";

function CityRoute() {
  return (
    <Routes>
      <Route path="/city/*" element={<CityShellLayout />}>
        <Route index element={<div>city-outlet</div>} />
      </Route>
    </Routes>
  );
}

describe("CityShellLayout · V-03", () => {
  afterEach(() => cleanup());

  it("T2-05 · city layout 登记 pathPrefix=/city", () => {
    expect(getLayoutById("city")?.pathPrefix).toBe("/city");
  });

  it("T2-03 · 城市壳展示五域导航而非顶栏堆砌", () => {
    renderWithProviders(<CityRoute />, { route: "/city" });
    expect(screen.getByRole("navigation", { name: "五域导航" })).toBeInTheDocument();
    expect(screen.getByText("city-outlet")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "平台管理" })).not.toBeInTheDocument();
  });
});
