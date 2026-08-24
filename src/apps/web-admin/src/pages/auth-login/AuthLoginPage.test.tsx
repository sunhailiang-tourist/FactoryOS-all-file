/**
 * 模块：src/apps/web-admin/src/pages/auth-login/AuthLoginPage.test.tsx
 * 作用：Step1 · 登录页 1:1 RTL（V-01/V-02）
 * 怎么用：pnpm vitest run src/pages/auth-login/AuthLoginPage.test.tsx
 * 解决：品牌/三字段/HubDiagram 可见；admin 进平台、其余进城市
 * 上游：plan Step1 · AuthLoginPage
 * 下游：Step1 验收
 * 关联：V-01 · V-02
 */
import { cleanup, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithMemoryRouter, renderWithProviders } from "@/test/render";
import AuthLoginPage from "./AuthLoginPage.lazy";
import { resolveLoginDestination } from "./resolveLoginDestination";

function LocationProbe() {
  const loc = useLocation();
  return <div data-testid="loc">{loc.pathname}</div>;
}

function renderLogin() {
  return renderWithMemoryRouter({
    initialEntries: ["/login"],
    routes: [
      {
        path: "/login",
        element: (
          <>
            <LocationProbe />
            <AuthLoginPage />
          </>
        ),
      },
      { path: "/city", element: <LocationProbe /> },
      { path: "/platform/tenants", element: <LocationProbe /> },
    ],
  });
}

describe("AuthLoginPage · V-01 · V-02", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  it("V-01 · 品牌、三字段与登录钮可见", () => {
    renderWithProviders(<AuthLoginPage />);
    expect(screen.getByRole("main", { name: "Ax OS 登录" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "智能中枢系统" })).toBeInTheDocument();
    expect(screen.getAllByText("Ax OS").length).toBeGreaterThan(0);
    expect(screen.getByPlaceholderText("企业账号")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("密码")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("租户 ID")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /登\s*录/ })).toBeInTheDocument();
  });

  it("V-01 · 桌面右侧渲染 HubDiagram", () => {
    renderWithProviders(<AuthLoginPage />);
    expect(screen.getByTestId("ax-hub-diagram")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /intelligence hub/i })).toBeInTheDocument();
  });

  it("V-02 · admin 写入 platform_admin 并跳 /platform/tenants", async () => {
    const user = userEvent.setup();
    renderLogin();
    await user.type(screen.getByPlaceholderText("企业账号"), "admin");
    await user.click(screen.getByRole("button", { name: /登\s*录/ }));
    expect(useMvpSessionStore.getState().role).toBe("platform_admin");
    expect(useMvpSessionStore.getState().surface).toBe("platform");
    expect(screen.getByTestId("loc")).toHaveTextContent("/platform/tenants");
  });

  it("V-02 · 其它账号写入 integrator 并跳 /city", async () => {
    const user = userEvent.setup();
    renderLogin();
    await user.type(screen.getByPlaceholderText("企业账号"), "advisor");
    await user.click(screen.getByRole("button", { name: /登\s*录/ }));
    expect(useMvpSessionStore.getState().role).toBe("integrator");
    expect(useMvpSessionStore.getState().surface).toBe("tenant");
    expect(screen.getByTestId("loc")).toHaveTextContent("/city");
  });

  it("V-02 · resolveLoginDestination 映射稳定", () => {
    expect(resolveLoginDestination("Admin").path).toBe("/platform/tenants");
    expect(resolveLoginDestination("x").role).toBe("integrator");
  });
});
