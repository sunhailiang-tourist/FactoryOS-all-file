/**
 * 模块：src/apps/web-admin/src/components/ax-shell/AxAppShell.test.tsx
 * 作用：Step2 · 五域壳 RTL
 * 怎么用：pnpm vitest run src/components/ax-shell/AxAppShell.test.tsx
 * 解决：V-03 侧栏五域可点、当前项可辨
 * 上游：plan Step2 · AxAppShell
 * 下游：Step2 验收
 * 关联：V-03
 */
import { cleanup, screen, within } from "@testing-library/react";
import { Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { renderWithProviders } from "@/test/render";
import { AxAppShell } from "./AxAppShell";
import { AX_NAV } from "./nav";

function ShellRoute() {
  return (
    <Routes>
      <Route path="*" element={<AxAppShell>outlet</AxAppShell>} />
    </Routes>
  );
}

describe("AxAppShell · V-03", () => {
  afterEach(() => cleanup());

  it("V-03 · 五域导航文案与路径", () => {
    renderWithProviders(<ShellRoute />, { route: "/city" });
    const nav = screen.getByRole("navigation", { name: "五域导航" });
    expect(within(nav).getByRole("link", { name: "制造全景" })).toHaveAttribute("href", "/city");
    expect(within(nav).getByRole("link", { name: "产业连接" })).toHaveAttribute("href", "/studio/connect");
    expect(within(nav).getByRole("link", { name: "资产与复制" })).toHaveAttribute("href", "/city/hub");
    expect(within(nav).getByRole("link", { name: "运营与合规" })).toHaveAttribute("href", "/city/pulse");
    expect(within(nav).getByRole("link", { name: "平台治理" })).toHaveAttribute("href", "/platform/tenants");
    expect(AX_NAV).toHaveLength(5);
  });

  it("V-03 · 当前域 aria-current=page", () => {
    renderWithProviders(<ShellRoute />, { route: "/city/pulse" });
    expect(screen.getByRole("link", { name: "运营与合规" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "制造全景" })).not.toHaveAttribute("aria-current");
  });

  it("V-03 · 无旧顶栏堆砌", () => {
    renderWithProviders(<ShellRoute />, { route: "/city" });
    expect(screen.queryByRole("button", { name: "平台管理" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "当前租户" })).not.toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name: /角色/ })).not.toBeInTheDocument();
  });
});
