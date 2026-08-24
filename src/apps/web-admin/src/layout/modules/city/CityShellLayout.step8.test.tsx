/**
 * 模块：src/apps/web-admin/src/layout/modules/city/CityShellLayout.step8.test.tsx
 * 作用：Step2 · 五域导航可连点 RTL
 * 怎么用：pnpm vitest run src/layout/modules/city/CityShellLayout.step8.test.tsx
 * 解决：从制造全景进运营/治理
 * 上游：plan Step2 · CityShellLayout
 * 下游：Step2 验收
 * 关联：V-03 · W-06
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useLocation } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { CityShellLayout } from "@/layout/modules/city/CityShellLayout";
import { renderWithMemoryRouter } from "@/test/render";

function LocationProbe() {
  const loc = useLocation();
  return <div data-testid="loc">{loc.pathname}</div>;
}

function renderCityShell(initial = "/city") {
  return renderWithMemoryRouter({
    initialEntries: [initial],
    routes: [
      {
        path: "/city",
        element: (
          <>
            <LocationProbe />
            <CityShellLayout />
          </>
        ),
        children: [
          { index: true, element: <div>city-index</div> },
          { path: "home", element: <div>city-home</div> },
          { path: "pulse", element: <div>city-pulse</div> },
        ],
      },
      { path: "/platform/tenants", element: <div data-testid="loc">/platform/tenants</div> },
      { path: "/studio/connect", element: <div data-testid="loc">/studio/connect</div> },
    ],
  });
}

describe("CityShellLayout · 五域连点", () => {
  afterEach(() => cleanup());

  it("T8-01 · 五域含全景/连接/资产/运营/治理，不含工作台", async () => {
    renderCityShell("/city/home");
    const nav = await screen.findByRole("navigation", { name: "五域导航" });
    expect(within(nav).getByRole("link", { name: "制造全景" })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: "产业连接" })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: "资产与复制" })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: "运营与合规" })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: "平台治理" })).toBeInTheDocument();
    expect(within(nav).queryByRole("link", { name: /工作台/ })).not.toBeInTheDocument();
  });

  it("T8-02 · 平台治理进入 /platform/tenants", async () => {
    const user = userEvent.setup();
    renderCityShell("/city/home");
    const nav = await screen.findByRole("navigation", { name: "五域导航" });
    await user.click(within(nav).getByRole("link", { name: "平台治理" }));
    expect(screen.getByTestId("loc")).toHaveTextContent("/platform/tenants");
  });
});
