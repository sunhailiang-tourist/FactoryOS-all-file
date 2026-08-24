/**
 * 模块：e2e/city-shell.spec.ts
 * 作用：Playwright 城市场景冒烟 — 默认路由 · 主路径 · 故事线连点
 * 怎么用：pnpm e2e（page.route mock catalog · 不依赖 MSW worker）
 * 解决：W-06 覆盖新城主路由；M-02 故事线可点
 * 上游：plan Step8 · router/browser-router · CityShellLayout
 * 下游：activate.sh · pnpm check
 * 关联：W-06 · M-01 · M-02
 */
import { expect, test } from "@playwright/test";

const CITY_CATALOG = {
  tenants: [
    {
      id: "tenant-duo-dingtalk-kingdee",
      name: "灯塔鞋业（钉钉+金蝶）",
      systemCount: 2,
      shadowMode: true,
      writeApproved: false,
      pathLabel: "Overlay",
    },
  ],
  systems: [
    {
      id: "sys-dingtalk",
      tenantId: "tenant-duo-dingtalk-kingdee",
      vendor: "dingtalk",
      displayName: "钉钉",
      status: "online",
    },
  ],
  ops: { blockers: [], notifications: [], outbound: [], alerts: [] },
  assets: [
    {
      id: "pack-demo",
      name: "演示包",
      version: "1.0.0",
      systems: ["钉钉"],
      sourceTenantId: "tenant-duo-dingtalk-kingdee",
    },
  ],
  aiScripts: [
    { id: "ai-city-home", nodeId: "city-home", narration: "旁白", suggestion: "建议" },
    { id: "ai-ops-pulse", nodeId: "ops-pulse", narration: "旁白", suggestion: "建议" },
    { id: "ai-asset-hub", nodeId: "asset-hub", narration: "旁白", suggestion: "建议" },
    { id: "ai-workbench", nodeId: "workbench", narration: "旁白", suggestion: "建议" },
  ],
  roles: [{ id: "integrator", label: "实施顾问", surface: "tenant" }],
  chains: [
    {
      id: "chain-demo",
      roleId: "integrator",
      title: "演示链",
      steps: ["一步", "二步"],
      primaryAction: "执行",
    },
  ],
};

const CITY_ROUTES = [
  { path: "/city", heading: "制造全景" },
  { path: "/city/home", heading: "制造全景" },
  { path: "/city/pulse", heading: "运营脉搏" },
  { path: "/city/hub", heading: "资产中枢" },
  { path: "/city/workbench", heading: "职能工作台" },
] as const;

test.describe("city shell · W-06", () => {
  test.beforeEach(async ({ page }) => {
    await page.route("**/v1/mvp-city/catalog", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(CITY_CATALOG),
      });
    });
    await page.route("**/v1/studio/flows", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ version: "1.0.0", title: "Integration Studio 六步向导", steps: [] }),
      });
    });
  });

  test("T8-04 · /city shows 制造全景", async ({ page }) => {
    await page.goto("/city");
    await expect(page).toHaveURL(/\/city(\/home)?\/?$/, { timeout: 10_000 });
    await expect(page.getByRole("heading", { name: /制造全景/ })).toBeVisible({ timeout: 15_000 });
  });

  for (const { path, heading } of CITY_ROUTES) {
    test(`T8-04 · lazy route ${path} renders ${heading}`, async ({ page }) => {
      await page.goto(path);
      await expect(page.getByRole("heading", { name: heading })).toBeVisible({ timeout: 15_000 });
    });
  }

  test("T8-01 · 五域导航可进运营与合规", async ({ page }) => {
    await page.goto("/city/home");
    await expect(page.getByRole("navigation", { name: "五域导航" })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("navigation", { name: "五域导航" }).getByRole("link", { name: "运营与合规" }).click();
    await expect(page).toHaveURL(/\/city\/pulse/);
    await expect(page.getByRole("heading", { name: /运营脉搏/ })).toBeVisible();
  });

  test("T8-02 · 平台治理进入租户列表", async ({ page }) => {
    await page.goto("/city/home");
    await expect(page.getByRole("navigation", { name: "五域导航" })).toBeVisible({ timeout: 15_000 });
    await page.getByRole("navigation", { name: "五域导航" }).getByRole("link", { name: "平台治理" }).click();
    await expect(page).toHaveURL(/\/platform\/tenants/);
    await expect(page.getByRole("heading", { name: /平台租户/ })).toBeVisible();
  });

  test("T8-03 · 运行脉搏象限连到 /city/pulse", async ({ page }) => {
    await page.goto("/city/home");
    const pulse = page.getByRole("region", { name: /运行脉搏/ });
    await expect(pulse).toBeVisible({ timeout: 15_000 });
    await pulse.getByRole("link").click();
    await expect(page).toHaveURL(/\/city\/pulse/);
  });
});
