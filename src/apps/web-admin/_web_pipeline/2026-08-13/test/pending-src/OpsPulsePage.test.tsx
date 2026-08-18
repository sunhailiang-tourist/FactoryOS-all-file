/**
 * 模块：src/apps/web-admin/src/pages/ops-pulse/OpsPulsePage.test.tsx
 * 作用：Step5 · 运营脉搏四卡 + 处理态 + AiCoach RTL（先红）
 * 怎么用：pnpm vitest run src/pages/ops-pulse/OpsPulsePage.test.tsx
 * 解决：M-02 / M-07 / §8.4 卡点协同可测
 * 上游：plan Step5 · OpsPulsePage（Dev 实现）
 * 下游：Step5 验收
 * 关联：M-02 · M-07 · M-08 · §8.4
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/ops-pulse/OpsPulsePage.test.tsx
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import { listAiScripts, listRoles, mvpCityCatalog } from "@/mocks/mvp-city";
import { renderWithProviders } from "@/test/render";
import OpsPulsePage from "./OpsPulsePage.lazy";

describe("OpsPulsePage · §8.4 · M-02", () => {
  afterEach(() => {
    cleanup();
  });

  it("T5-01 · 四卡展示卡点/通知/外呼/警告且字段来自 catalog", async () => {
    const { blockers, notifications, outbound, alerts } = mvpCityCatalog.ops;
    const blk = blockers[0];
    const ntf = notifications[0];
    const out = outbound[0];
    const alt = alerts[0];
    const ownerLabel = listRoles().find((r) => r.id === blk.ownerRole)?.label;
    expect(ownerLabel).toBeDefined();

    renderWithProviders(<OpsPulsePage />);

    const blockerRegion = await screen.findByRole("region", { name: /卡点/ });
    const notifyRegion = screen.getByRole("region", { name: /通知/ });
    const outboundRegion = screen.getByRole("region", { name: /外呼/ });
    const alertRegion = screen.getByRole("region", { name: /警告/ });

    const blkCard = within(blockerRegion).getByRole("article", { name: blk.node });
    expect(blkCard).toHaveTextContent(blk.reason);
    expect(blkCard).toHaveTextContent(ownerLabel!);

    expect(notifyRegion).toHaveTextContent(ntf.channel);
    expect(notifyRegion).toHaveTextContent(ntf.summary);

    const outCard = within(outboundRegion).getByRole("article", { name: out.target });
    expect(outCard).toHaveTextContent(out.reason);
    expect(outCard).toHaveTextContent(/待呼/);

    expect(alertRegion).toHaveTextContent(alt.source);
    expect(alertRegion).toHaveTextContent(alt.summary);
  });

  it("T5-02 · 点处理后卡点变为已处理", async () => {
    const user = userEvent.setup();
    const blk = mvpCityCatalog.ops.blockers[0];
    renderWithProviders(<OpsPulsePage />);

    const card = await screen.findByRole("article", { name: blk.node });
    await user.click(within(card).getByRole("button", { name: /处理/ }));
    expect(screen.getByRole("article", { name: blk.node })).toHaveTextContent(/已处理/);
  });

  it("T5-03 · 外呼记录后状态为已呼", async () => {
    const user = userEvent.setup();
    const out = mvpCityCatalog.ops.outbound[0];
    renderWithProviders(<OpsPulsePage />);

    const card = await screen.findByRole("article", { name: out.target });
    expect(card).toHaveTextContent(/待呼/);
    await user.click(within(card).getByRole("button", { name: /记录/ }));
    expect(screen.getByRole("article", { name: out.target })).toHaveTextContent(/已呼/);
  });

  it("T5-04 · AiCoach 使用 ops-pulse 脚本（先打给谁）", async () => {
    const script = listAiScripts().find((s) => s.nodeId === "ops-pulse");
    expect(script).toBeDefined();
    expect(script!.suggestion).toMatch(/先打给/);

    renderWithProviders(<OpsPulsePage />);

    const coach = await screen.findByTestId("ai-coach");
    expect(coach).toHaveAttribute("data-node-id", "ops-pulse");
    expect(coach).toHaveTextContent(script!.narration);
    expect(coach).toHaveTextContent(script!.suggestion);
    expect(screen.getByRole("button", { name: /采纳/ })).toBeInTheDocument();
  });
});
