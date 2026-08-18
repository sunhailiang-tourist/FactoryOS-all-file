/**
 * 模块：src/apps/web-admin/src/pages/asset-hub/AssetHubPage.stories.tsx
 * 作用：Step6 · 资产中枢 Storybook
 * 怎么用：pnpm storybook → Pages/City/AssetHub
 * 解决：资产包列表与复用向导可视化
 * 上游：AssetHubPage.lazy.tsx
 * 下游：W-08
 * 关联：plan Step6
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/asset-hub/AssetHubPage.stories.tsx
 */
import type { Meta, StoryObj } from "@storybook/react";
import { withPadding } from "../../../.storybook/decorators";
import AssetHubPage from "./AssetHubPage.lazy";

const meta: Meta<typeof AssetHubPage> = {
  title: "Pages/City/AssetHub",
  component: AssetHubPage,
  decorators: [(Story) => withPadding(<Story />)],
  tags: ["autodocs"],
};

export default meta;

type Story = StoryObj<typeof AssetHubPage>;

export const Default: Story = {};
