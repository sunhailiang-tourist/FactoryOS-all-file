/**
 * 模块：src/apps/web-admin/src/pages/asset-hub/AssetHubPage.test.tsx
 * 作用：Step6 · 资产包列表 + 摘要 + 复用向导 RTL（先红）
 * 怎么用：pnpm vitest run src/pages/asset-hub/AssetHubPage.test.tsx
 * 解决：M-02 / §8.5 沉淀复用可测
 * 上游：plan Step6 · AssetHubPage（Dev 实现）
 * 下游：Step6 验收
 * 关联：M-02 · M-07 · M-08 · §8.5
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/asset-hub/AssetHubPage.test.tsx
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { getDemoTenants, listAiScripts, mvpCityCatalog } from "@/mocks/mvp-city";
import { renderWithProviders } from "@/test/render";
import AssetHubPage from "./AssetHubPage.lazy";

describe("AssetHubPage · §8.5 · M-02", () => {
  afterEach(() => {
    cleanup();
  });

  it("T6-01 · 列出资产包：包名/版本/系统/来源租户/复用 CTA", async () => {
    const pack = mvpCityCatalog.assets[0];
    const source = getDemoTenants().find((t) => t.id === pack.sourceTenantId);
    expect(pack).toBeDefined();
    expect(source).toBeDefined();

    renderWithProviders(<AssetHubPage />);

    const card = await screen.findByRole("article", { name: pack.name });
    expect(card).toHaveTextContent(pack.version);
    for (const sys of pack.systems) {
      expect(card).toHaveTextContent(sys);
    }
    expect(within(card).getByText(source!.name)).toBeInTheDocument();
    expect(within(card).getByRole("button", { name: /复用到新租户/ })).toBeInTheDocument();
  });

  it("T6-02 · 查看摘要展示包内系统", async () => {
    const user = userEvent.setup();
    const pack = mvpCityCatalog.assets[0];
    renderWithProviders(<AssetHubPage />);

    const card = await screen.findByRole("article", { name: pack.name });
    await user.click(within(card).getByRole("button", { name: /查看摘要/ }));
    const summary = screen.getByRole("region", { name: /内容摘要/ });
    for (const sys of pack.systems) {
      expect(summary).toHaveTextContent(sys);
    }
  });

  it("T6-03 · 复用向导三步：选包 → 差量确认 → 完成", async () => {
    const user = userEvent.setup();
    const pack = mvpCityCatalog.assets[0];
    const target = getDemoTenants().find((t) => t.id === "tenant-multi-five");
    expect(target).toBeDefined();

    renderWithProviders(<AssetHubPage />);

    const card = await screen.findByRole("article", { name: pack.name });
    await user.click(within(card).getByRole("button", { name: /复用到新租户/ }));

    const wizard = screen.getByRole("region", { name: /复用向导/ });
    expect(wizard).toHaveTextContent(/选包/);
    expect(wizard).toHaveTextContent(pack.name);

    await user.click(within(wizard).getByRole("button", { name: /下一步/ }));
    expect(wizard).toHaveTextContent(/差量确认/);
    expect(within(wizard).getByText(target!.name)).toBeInTheDocument();

    await user.click(within(wizard).getByRole("button", { name: /确认/ }));
    expect(wizard).toHaveTextContent(/完成/);
  });

  it("T6-04 · AiCoach 使用 asset-hub 脚本", async () => {
    const script = listAiScripts().find((s) => s.nodeId === "asset-hub");
    expect(script).toBeDefined();

    renderWithProviders(<AssetHubPage />);

    const coach = await screen.findByTestId("ai-coach");
    expect(coach).toHaveAttribute("data-node-id", "asset-hub");
    expect(coach).toHaveTextContent(script!.narration);
    expect(coach).toHaveTextContent(script!.suggestion);
    expect(screen.getByRole("button", { name: /采纳/ })).toBeInTheDocument();
  });
});
