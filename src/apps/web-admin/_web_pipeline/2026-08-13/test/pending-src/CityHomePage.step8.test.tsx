/**
 * 模块：src/apps/web-admin/src/pages/city-home/CityHomePage.step8.test.tsx
 * 作用：Step8 · 城市首页四象限可连点 RTL
 * 怎么用：pnpm vitest run src/pages/city-home/CityHomePage.step8.test.tsx
 * 解决：M-02 主故事从首页点进脉搏/资产/接入
 * 上游：plan Step8 · CityHomePage（Dev 补 Link）
 * 下游：Step8 验收
 * 关联：M-02 · §8.1
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/city-home/CityHomePage.step8.test.tsx
 */
import { screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { renderWithProviders } from "@/test/render";
import CityHomePage from "./CityHomePage.lazy";

describe("CityHomePage · Step8 连点", () => {
  beforeEach(() => {
    useMvpSessionStore.getState().reset();
  });

  it("T8-03 · 接入健康/运行脉搏/资产象限含主路径 Link", async () => {
    renderWithProviders(<CityHomePage />);

    const health = await screen.findByRole("region", { name: /接入健康/ });
    expect(within(health).getByRole("link")).toHaveAttribute("href", "/studio/connect");

    const pulse = screen.getByRole("region", { name: /运行脉搏/ });
    expect(within(pulse).getByRole("link")).toHaveAttribute("href", "/city/pulse");

    const assets = screen.getByRole("region", { name: /资产/ });
    expect(within(assets).getByRole("link")).toHaveAttribute("href", "/city/hub");
  });
});
