/**
 * 模块：src/apps/web-admin/src/pages/city-home/CityHomePage.test.tsx
 * 作用：Step2 · 城市首页四象限 RTL（先红）
 * 怎么用：pnpm vitest run src/pages/city-home/CityHomePage.test.tsx
 * 解决：§8.1 + M-08 首页消费 mvp-city 可测
 * 上游：plan Step2 · CityHomePage（Dev 实现）
 * 下游：Step2 验收
 * 关联：M-08 · W-04 · §8.1
 *
 * 落盘说明：复制到 src/pages/city-home/CityHomePage.test.tsx（须 code.ok）
 */
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";
import {
  getDemoTenants,
  getSystemsForTenant,
  listAiScripts,
  mvpCityCatalog,
} from "@/mocks/mvp-city";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithProviders } from "@/test/render";
import CityHomePage from "./CityHomePage.lazy";

const TENANT_ID = "tenant-duo-dingtalk-kingdee";

describe("CityHomePage · §8.1 · M-08", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  it("T2-01 · KPI/待办/主区数据来自 mvp-city", async () => {
    const tenant = getDemoTenants().find((t) => t.id === TENANT_ID);
    const systems = getSystemsForTenant(TENANT_ID);
    const vendors = systems.map((s) => s.displayName);
    const pack = mvpCityCatalog.assets[0];

    renderWithProviders(<CityHomePage />);

    const kpi = await screen.findByRole("region", { name: /经营指标/ });
    expect(kpi).toHaveTextContent(String(systems.length));
    expect(screen.getByRole("region", { name: /待办事项/ })).toBeInTheDocument();

    const health = screen.getByRole("region", { name: /接入健康/ });
    const pulse = screen.getByRole("region", { name: /运行脉搏/ });
    const assets = screen.getByRole("region", { name: /资产/ });

    expect(vendors).toEqual(expect.arrayContaining(["钉钉", "金蝶云星空"]));
    expect(health).toHaveTextContent(String(systems.length));
    expect(health).toHaveTextContent("钉钉");
    expect(health).toHaveTextContent("金蝶");

    expect(pulse).toHaveTextContent(String(mvpCityCatalog.ops.blockers.length));
    expect(pulse).toHaveTextContent(/外呼/);
    expect(pulse).toHaveTextContent(/警告/);

    expect(pack).toBeDefined();
    expect(assets).toHaveTextContent(pack.name);
    expect(tenant).toBeDefined();
  });

  it("T2-02 · AI 今日展示 city-home 脚本并可点采纳", async () => {
    const script = listAiScripts().find((s) => s.nodeId === "city-home");
    expect(script).toBeDefined();
    const user = userEvent.setup();

    renderWithProviders(<CityHomePage />);

    const today = await screen.findByRole("region", { name: /AI 今日/ });
    expect(today).toHaveTextContent(script!.narration);
    expect(today).toHaveTextContent(script!.suggestion);
    expect(screen.getByRole("button", { name: /采纳/ })).toBeEnabled();
    await user.click(screen.getByRole("button", { name: /采纳/ }));
  });
});
