/**
 * 模块：src/apps/web-admin/src/pages/studio-steps.guide.test.tsx
 * 作用：Step4 · Studio 六步降智引导 + AiCoach RTL
 * 怎么用：pnpm vitest run src/pages/studio-steps.guide.test.tsx
 * 解决：M-06 / M-07 每步白话条与模拟 AI 可测
 * 上游：plan Step4 · studio-* lazy
 * 下游：Step4 验收
 * 关联：M-06 · M-07 · §8.3
 */
import { cleanup, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { listAiScripts } from "@/mocks/mvp-city";
import { renderWithProviders } from "@/test/render";

const GUIDE_STEPS = [
  { moduleId: "studio-connect", importPath: "./studio-connect/StudioConnectPage.lazy", nodeId: "connect" },
  { moduleId: "studio-discover", importPath: "./studio-discover/StudioDiscoverPage.lazy", nodeId: "discover" },
  { moduleId: "studio-map", importPath: "./studio-map/StudioMapPage.lazy", nodeId: "map" },
  { moduleId: "studio-prove", importPath: "./studio-prove/StudioProvePage.lazy", nodeId: "prove" },
  { moduleId: "studio-freeze", importPath: "./studio-freeze/StudioFreezePage.lazy", nodeId: "freeze" },
  { moduleId: "studio-export", importPath: "./studio-export/StudioExportPage.lazy", nodeId: "export" },
] as const;

describe("studio step guide · M-06 · M-07", () => {
  afterEach(() => {
    cleanup();
  });

  it.each(GUIDE_STEPS)("T4-01 · $moduleId 展示本步引导与 AiCoach", async ({ importPath, nodeId }) => {
    const script = listAiScripts().find((s) => s.nodeId === nodeId);
    expect(script).toBeDefined();

    const mod = await import(importPath);
    const Page = mod.default;
    renderWithProviders(<Page />);

    const guide = await screen.findByRole("region", { name: /本步引导/ });
    expect(guide).toHaveTextContent(/你该做什么/);
    expect(guide).toHaveTextContent(script!.narration);
    const coach = screen.getByTestId("ai-coach");
    expect(coach).toHaveAttribute("data-node-id", nodeId);
    expect(coach).toHaveTextContent(script!.suggestion);
    expect(screen.getByRole("button", { name: /采纳/ })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /下一步/ })).toBeInTheDocument();
  });
});
