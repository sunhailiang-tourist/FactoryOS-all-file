/**
 * 模块：src/apps/web-admin/src/pages/platform-tenants/PlatformTenantsPage.stories.tsx
 * 作用：Step3 · 平台租户列表 Storybook
 * 怎么用：pnpm storybook → Pages/Platform/Tenants
 * 解决：超管看租户卡片可视化
 * 上游：PlatformTenantsPage.lazy.tsx
 * 下游：W-08
 * 关联：plan Step3
 *
 * 落盘说明：复制到 src/pages/platform-tenants/PlatformTenantsPage.stories.tsx（须 code.ok）
 */
import type { Meta, StoryObj } from "@storybook/react";
import { withPadding } from "../../../.storybook/decorators";
import PlatformTenantsPage from "./PlatformTenantsPage.lazy";

const meta: Meta<typeof PlatformTenantsPage> = {
  title: "Pages/Platform/Tenants",
  component: PlatformTenantsPage,
  decorators: [(Story) => withPadding(<Story />)],
  tags: ["autodocs"],
};

export default meta;

type Story = StoryObj<typeof PlatformTenantsPage>;

export const Default: Story = {};
