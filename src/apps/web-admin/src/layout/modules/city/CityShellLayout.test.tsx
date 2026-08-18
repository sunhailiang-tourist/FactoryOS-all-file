/**
 * 模块：src/apps/web-admin/src/layout/modules/city/CityShellLayout.test.tsx
 * 作用：Step2 · 城市壳顶栏 RTL（先红）
 * 怎么用：pnpm vitest run src/layout/modules/city/CityShellLayout.test.tsx
 * 解决：M-01 端/角色入口可区分
 * 上游：plan Step2 · CityShellLayout（Dev 实现）
 * 下游：Step2 验收
 * 关联：M-01 · §8.1 顶栏
 *
 * 落盘说明：复制到 src/layout/modules/city/CityShellLayout.test.tsx（须 code.ok）
 */
import { cleanup, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { getLayoutById } from "@/layout/registry";
import { getDemoTenants } from "@/mocks/mvp-city";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithProviders } from "@/test/render";
import { CityShellLayout } from "./CityShellLayout";

function CityRoute() {
  return (
    <Routes>
      <Route path="/city/*" element={<CityShellLayout />}>
        <Route index element={<div>city-outlet</div>} />
      </Route>
      {/* Step8：平台管理会 navigate 到此，避免壳卸载后断言空白 */}
      <Route path="/platform/tenants" element={<div>platform-tenants</div>} />
    </Routes>
  );
}

describe("CityShellLayout · M-01", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  it("T2-05 · city layout 登记 pathPrefix=/city", () => {
    expect(getLayoutById("city")?.pathPrefix).toBe("/city");
  });

  it("T2-03 · 顶栏端切换可区分平台管理与当前租户", async () => {
    const user = userEvent.setup();
    const tenant = getDemoTenants().find((t) => t.id === "tenant-duo-dingtalk-kingdee");
    renderWithProviders(<CityRoute />, { route: "/city" });

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "当前租户" })).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: "平台管理" })).toBeInTheDocument();
    expect(tenant).toBeDefined();
    // 业务：租户名含「+」，禁止 new RegExp(name)（+ 为量词）
    expect(screen.getByText(tenant!.name)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /AI/ })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "平台管理" }));
    expect(useMvpSessionStore.getState().surface).toBe("platform");
    expect(await screen.findByText("platform-tenants")).toBeInTheDocument();

    cleanup();
    renderWithProviders(<CityRoute />, { route: "/city" });
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "当前租户" })).toBeInTheDocument();
    });
    await user.click(screen.getByRole("button", { name: "当前租户" }));
    expect(useMvpSessionStore.getState().surface).toBe("tenant");
    expect(screen.getByRole("button", { name: "当前租户" })).toHaveAttribute("aria-pressed", "true");
  });

  it("T2-04 · 顶栏可切换角色", async () => {
    const user = userEvent.setup();
    renderWithProviders(<CityRoute />, { route: "/city" });

    const roleBox = await screen.findByRole("combobox", { name: /角色/ });
    await user.click(roleBox);
    await user.click(await screen.findByRole("option", { name: /业务负责人/ }));
    expect(useMvpSessionStore.getState().role).toBe("business_owner");
  });
});
