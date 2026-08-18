/**
 * 模块：src/apps/web-admin/src/layout/modules/city/CityShellLayout.step8.test.tsx
 * 作用：Step8 · 城市壳导航 + 平台管理落地 RTL
 * 怎么用：pnpm vitest run src/layout/modules/city/CityShellLayout.step8.test.tsx
 * 解决：M-01/M-02 故事线从壳层可连点
 * 上游：plan Step8 · CityShellLayout（Dev 补导航）
 * 下游：Step8 验收
 * 关联：W-06 · M-01 · M-02
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/layout/modules/city/CityShellLayout.step8.test.tsx
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { CityShellLayout } from "@/layout/modules/city/CityShellLayout";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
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

describe("CityShellLayout · Step8 故事线", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  it("T8-01 · 城市导航含首页/脉搏/资产/工作台/接入", async () => {
    renderCityShell("/city/home");
    const nav = await screen.findByRole("navigation", { name: /城市导航/ });
    expect(within(nav).getByRole("link", { name: /首页/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /脉搏/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /资产/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /工作台/ })).toBeInTheDocument();
    expect(within(nav).getByRole("link", { name: /接入/ })).toBeInTheDocument();
  });

  it("T8-02 · 平台管理进入 /platform/tenants", async () => {
    const user = userEvent.setup();
    renderCityShell("/city/home");
    await user.click(await screen.findByRole("button", { name: "平台管理" }));
    expect(screen.getByTestId("loc")).toHaveTextContent("/platform/tenants");
    expect(useMvpSessionStore.getState().surface).toBe("platform");
  });
});
