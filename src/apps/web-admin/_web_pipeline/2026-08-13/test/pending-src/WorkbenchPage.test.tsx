/**
 * 模块：src/apps/web-admin/src/pages/city-workbench/WorkbenchPage.test.tsx
 * 作用：Step7 · 职能工作台三模式 RTL（先红）
 * 怎么用：pnpm vitest run src/pages/city-workbench/WorkbenchPage.test.tsx
 * 解决：M-03/M-04/M-05 按钮/聊天/多模态可测
 * 上游：plan Step7 · WorkbenchPage（Dev 实现）
 * 下游：Step7 验收
 * 关联：M-03 · M-04 · M-05 · M-07 · §8.6
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/city-workbench/WorkbenchPage.test.tsx
 */
import { cleanup, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { listAiScripts, listBusinessChains } from "@/mocks/mvp-city";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithProviders } from "@/test/render";
import WorkbenchPage from "./WorkbenchPage.lazy";

function chainFor(roleId: string) {
  return listBusinessChains().find((c) => c.roleId === roleId);
}

describe("WorkbenchPage · §8.6 · M-03/M-04/M-05", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  afterEach(() => {
    cleanup();
  });

  it("T7-01 · 默认实施顾问展示其主业务链标题与步骤", async () => {
    const chain = chainFor("integrator");
    expect(chain).toBeDefined();
    expect(chain!.steps.length).toBeGreaterThanOrEqual(1);

    renderWithProviders(<WorkbenchPage />);

    expect(await screen.findByText(chain!.title)).toBeInTheDocument();
    for (const step of chain!.steps) {
      expect(screen.getByText(step)).toBeInTheDocument();
    }
  });

  it("T7-02 · 向导模式走完步骤后出现确认结果", async () => {
    const user = userEvent.setup();
    const chain = chainFor("integrator")!;
    renderWithProviders(<WorkbenchPage />);

    await user.click(await screen.findByRole("button", { name: /向导/ }));
    const wizard = screen.getByRole("region", { name: /向导/ });
    for (let i = 0; i < chain.steps.length - 1; i += 1) {
      await user.click(within(wizard).getByRole("button", { name: /下一步/ }));
    }
    await user.click(within(wizard).getByRole("button", { name: /确认/ }));
    const result = screen.getByRole("region", { name: /确认结果/ });
    expect(result).toHaveTextContent(chain.title);
    expect(screen.getByText(/执行记录/)).toBeInTheDocument();
  });

  it("T7-03 · 聊天发送后出确认卡并可执行", async () => {
    const user = userEvent.setup();
    const chain = chainFor("integrator")!;
    renderWithProviders(<WorkbenchPage />);

    await user.click(await screen.findByRole("button", { name: /聊天/ }));
    const input = screen.getByRole("textbox", { name: /消息|输入/ });
    await user.type(input, chain.title);
    await user.click(screen.getByRole("button", { name: /发送/ }));

    const card = screen.getByRole("region", { name: /确认卡/ });
    expect(card).toHaveTextContent(chain.title);
    await user.click(within(card).getByRole("button", { name: /执行/ }));
    expect(screen.getByText(/执行记录/)).toBeInTheDocument();
  });

  it("T7-04 · 多模态语音入口给出识别结果并可确认", async () => {
    const user = userEvent.setup();
    renderWithProviders(<WorkbenchPage />);

    await user.click(await screen.findByRole("button", { name: /多模态/ }));
    expect(screen.getByRole("button", { name: /语音/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /扫码/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /拍照/ })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /语音/ }));
    const recognized = screen.getByRole("region", { name: /识别结果/ });
    expect(recognized).toBeInTheDocument();
    await user.click(within(recognized).getByRole("button", { name: /确认/ }));
    expect(screen.getByText(/执行记录/)).toBeInTheDocument();
  });

  it("T7-05 · AiCoach 使用 workbench 脚本", async () => {
    const script = listAiScripts().find((s) => s.nodeId === "workbench");
    expect(script).toBeDefined();

    renderWithProviders(<WorkbenchPage />);

    const coach = await screen.findByTestId("ai-coach");
    expect(coach).toHaveAttribute("data-node-id", "workbench");
    expect(coach).toHaveTextContent(script!.narration);
    expect(screen.getByRole("button", { name: /采纳/ })).toBeInTheDocument();
  });
});
