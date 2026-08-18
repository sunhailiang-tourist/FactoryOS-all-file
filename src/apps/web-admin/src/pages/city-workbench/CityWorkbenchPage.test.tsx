/**
 * 模块：src/apps/web-admin/src/pages/city-workbench/CityWorkbenchPage.test.tsx
 * 作用：Step7 · 职能工作台三模式 RTL（先红）
 * 怎么用：pnpm vitest run src/pages/city-workbench/CityWorkbenchPage.test.tsx
 * 解决：M-03/M-04/M-05 按钮/聊天/多模态可测
 * 上游：plan Step7 · CityWorkbenchPage（Dev 实现）
 * 下游：Step7 验收
 * 关联：M-03 · M-04 · M-05 · M-07 · M-08 · §8.6
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/city-workbench/CityWorkbenchPage.test.tsx
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { listAiScripts, listChainsForRole } from "@/mocks/mvp-city";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithProviders } from "@/test/render";
import CityWorkbenchPage from "./CityWorkbenchPage.lazy";

const DEMO_ROLES = ["integrator", "tenant_admin", "business_owner", "supervisor"] as const;

describe("CityWorkbenchPage · §8.6", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  afterEach(() => {
    cleanup();
  });

  it.each(DEMO_ROLES)("T7-01 · 角色 %s 按钮模式可跑通主链", async (roleId) => {
    const user = userEvent.setup();
    const chain = listChainsForRole(roleId)[0];
    expect(chain).toBeDefined();
    useMvpSessionStore.getState().setRole(roleId);

    renderWithProviders(<CityWorkbenchPage />);

    await user.click(await screen.findByRole("tab", { name: /按钮/ }));
    const stepper = screen.getByRole("list", { name: /步骤/ });
    for (const step of chain.steps) {
      expect(stepper).toHaveTextContent(step);
    }
    await user.click(screen.getByRole("button", { name: chain.primaryAction }));
    expect(screen.getByText(/已执行/)).toBeInTheDocument();
    expect(screen.getByText(chain.title)).toBeInTheDocument();
  });

  it("T7-02 · 聊天发起同等意图并出确认卡后执行", async () => {
    const user = userEvent.setup();
    const chain = listChainsForRole("integrator")[0];
    expect(chain).toBeDefined();
    useMvpSessionStore.getState().setRole("integrator");

    renderWithProviders(<CityWorkbenchPage />);

    await user.click(await screen.findByRole("tab", { name: /聊天/ }));
    const input = screen.getByRole("textbox", { name: /输入/ });
    await user.type(input, chain.title);
    await user.click(screen.getByRole("button", { name: /发送/ }));
    expect(screen.getByText(chain.title)).toBeInTheDocument();
    const card = screen.getByRole("region", { name: /确认卡/ });
    expect(card).toHaveTextContent(chain.title);
    await user.click(within(card).getByRole("button", { name: /执行/ }));
    expect(screen.getByText(/已执行/)).toBeInTheDocument();
  });

  it("T7-03 · 多模态三个入口可见，语音可确认", async () => {
    const user = userEvent.setup();
    const chain = listChainsForRole("integrator")[0];
    expect(chain).toBeDefined();
    useMvpSessionStore.getState().setRole("integrator");

    renderWithProviders(<CityWorkbenchPage />);

    await user.click(await screen.findByRole("tab", { name: /多模态/ }));
    expect(screen.getByRole("button", { name: /语音/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /扫码/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /拍照/ })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /语音/ }));
    const result = screen.getByRole("region", { name: /识别结果/ });
    expect(result).toHaveTextContent(chain.title);
    await user.click(within(result).getByRole("button", { name: /确认/ }));
    expect(screen.getByText(/已执行/)).toBeInTheDocument();
  });

  it("T7-04 · AiCoach 使用 workbench 脚本", async () => {
    const script = listAiScripts().find((s) => s.nodeId === "workbench");
    expect(script).toBeDefined();

    renderWithProviders(<CityWorkbenchPage />);

    const coach = await screen.findByTestId("ai-coach");
    expect(coach).toHaveAttribute("data-node-id", "workbench");
    expect(coach).toHaveTextContent(script!.narration);
    expect(coach).toHaveTextContent(script!.suggestion);
    expect(screen.getByRole("button", { name: /采纳/ })).toBeInTheDocument();
  });
});
