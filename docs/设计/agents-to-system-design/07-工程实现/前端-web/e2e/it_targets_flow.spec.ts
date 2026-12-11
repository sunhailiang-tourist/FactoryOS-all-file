/**
 * P1 E2E：IT 角色可见「目标系统」→ 向导创建授权/Target → 列表可探测。
 */
import { expect, test } from "@playwright/test";

test.describe("ARW IT 目标系统链路", () => {
  test("IT 菜单含目标系统，并向导可创建 Target", async ({ page }) => {
    await page.goto("/");

    // GWT#3：IT 侧栏含「目标系统」（ListItem 文案可能含 secondary，用包含匹配）
    const targetsNav = page.locator('a[href="/targets"]');
    await expect(targetsNav).toBeVisible();
    await expect(targetsNav).toContainText("目标系统");

    await expect(page.getByText("API up")).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText("ARW_OK")).toBeVisible();

    await page.locator('a[href="/wizard/new-target"]').click();
    await expect(page.getByRole("heading", { name: /新建目标向导/ })).toBeVisible();
    await page.getByRole("button", { name: /提交授权并创建 Target/ }).click();
    await expect(page.getByText(/ARW_OK/)).toBeVisible({ timeout: 20_000 });

    await page.goto("/targets");
    await expect(page.getByRole("heading", { name: /目标系统/ })).toBeVisible();
    await page.getByRole("button", { name: /刷新/ }).click();
    await expect(page.getByRole("button", { name: /探测/ }).first()).toBeVisible({
      timeout: 15_000,
    });
  });
});
