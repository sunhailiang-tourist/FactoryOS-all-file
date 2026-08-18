/**
 * 模块：src/apps/web-admin/src/pages/platform-tenants/PlatformTenantsPage.test.tsx
 * 作用：Step3 · 平台租户卡片 RTL
 * 怎么用：pnpm vitest run src/pages/platform-tenants/PlatformTenantsPage.test.tsx
 * 解决：M-01 / §8.2 超管看租户并进入 city 壳
 * 上游：plan Step3 · PlatformTenantsPage
 * 下游：Step3 验收
 * 关联：M-01 · M-08 · §8.2
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { getDemoTenants } from "@/mocks/mvp-city";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithMemoryRouter } from "@/test/render";
import PlatformTenantsPage from "./PlatformTenantsPage.lazy";

function LocationProbe() {
  const loc = useLocation();
  return <div data-testid="loc">{loc.pathname}</div>;
}

function renderTenantsPage(options?: { withLocation?: boolean }) {
  const withLocation = options?.withLocation ?? false;
  return renderWithMemoryRouter({
    initialEntries: ["/platform/tenants"],
    routes: [
      {
        path: "/platform/tenants",
        element: withLocation ? (
          <>
            <LocationProbe />
            <PlatformTenantsPage />
          </>
        ) : (
          <PlatformTenantsPage />
        ),
      },
      {
        path: "/city/home",
        element: <LocationProbe />,
      },
    ],
  });
}

describe("PlatformTenantsPage · M-01 · §8.2", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
    useMvpSessionStore.getState().setSurface("platform");
    useMvpSessionStore.getState().setRole("platform_admin");
  });

  afterEach(() => {
    cleanup();
  });

  it("T3-01 · 列出双系统与五系统租户卡片", async () => {
    const tenants = getDemoTenants();
    const duo = tenants.find((t) => t.id === "tenant-duo-dingtalk-kingdee");
    const multi = tenants.find((t) => t.id === "tenant-multi-five");
    expect(duo).toBeDefined();
    expect(multi).toBeDefined();

    renderTenantsPage();

    const duoCard = await screen.findByRole("article", { name: duo!.name });
    const multiCard = screen.getByRole("article", { name: multi!.name });
    expect(duoCard).toHaveTextContent(String(duo!.systemCount));
    expect(multiCard).toHaveTextContent(String(multi!.systemCount));
  });

  it("T3-02 · 卡片含 Overlay 路径标签与影子/开写", async () => {
    const tenants = getDemoTenants();
    const duo = tenants.find((t) => t.id === "tenant-duo-dingtalk-kingdee")!;
    const multi = tenants.find((t) => t.id === "tenant-multi-five")!;

    renderTenantsPage();

    const duoCard = await screen.findByRole("article", { name: duo.name });
    const multiCard = screen.getByRole("article", { name: multi.name });
    expect(duoCard).toHaveTextContent(duo.pathLabel);
    expect(duoCard).toHaveTextContent(/影子/);
    expect(multiCard).toHaveTextContent(multi.pathLabel);
    expect(multiCard).toHaveTextContent(/开写/);
  });

  it("T3-03 · 进入租户写入会话并切到 /city/home", async () => {
    const user = userEvent.setup();
    const duo = getDemoTenants().find((t) => t.id === "tenant-duo-dingtalk-kingdee")!;

    renderTenantsPage({ withLocation: true });

    const duoCard = await screen.findByRole("article", { name: duo.name });
    await user.click(within(duoCard).getByRole("button", { name: /进入/ }));

    expect(useMvpSessionStore.getState().tenantId).toBe(duo.id);
    expect(useMvpSessionStore.getState().surface).toBe("tenant");
    expect(screen.getByTestId("loc")).toHaveTextContent("/city/home");
  });
});
