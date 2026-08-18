/**
 * 模块：src/apps/web-admin/src/components/ai-coach/AiCoach.test.tsx
 * 作用：Step1 · AiCoach 浮层 RTL（先红）
 * 怎么用：pnpm vitest run src/components/ai-coach/AiCoach.test.tsx
 * 解决：M-07 全节点模拟 AI 壳可测
 * 上游：plan Step1 · AiCoach（Dev 实现）
 * 下游：Step1 验收
 * 关联：M-07 · W-04
 *
 * 落盘说明：复制到 src/components/ai-coach/AiCoach.test.tsx（须 code.ok）
 */
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "@/test/render";
import { AiCoach } from "./AiCoach";

describe("AiCoach · M-07", () => {
  it("T1-03 · 展示旁白、建议与采纳按钮", async () => {
    const onAdopt = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(
      <AiCoach
        nodeId="connect"
        narration="你现在该做：连接钉钉和金蝶"
        suggestion="一键填充双系统示例"
        onAdopt={onAdopt}
      />,
    );
    expect(screen.getByText(/你现在该做：连接钉钉和金蝶/)).toBeInTheDocument();
    expect(screen.getByText(/一键填充双系统示例/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /采纳/ }));
    expect(onAdopt).toHaveBeenCalledTimes(1);
  });
});
