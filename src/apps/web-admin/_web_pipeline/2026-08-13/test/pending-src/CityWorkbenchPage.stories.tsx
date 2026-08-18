/**
 * 模块：src/apps/web-admin/src/pages/city-workbench/CityWorkbenchPage.stories.tsx
 * 作用：Step7 · 职能工作台 Storybook
 * 怎么用：pnpm storybook → Pages/City/Workbench
 * 解决：按钮/聊天/多模态可视化
 * 上游：CityWorkbenchPage.lazy.tsx
 * 下游：W-08
 * 关联：plan Step7
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/city-workbench/CityWorkbenchPage.stories.tsx
 */
import type { Meta, StoryObj } from "@storybook/react";
import { withPadding } from "../../../.storybook/decorators";
import CityWorkbenchPage from "./CityWorkbenchPage.lazy";

const meta: Meta<typeof CityWorkbenchPage> = {
  title: "Pages/City/Workbench",
  component: CityWorkbenchPage,
  decorators: [(Story) => withPadding(<Story />)],
  tags: ["autodocs"],
};

export default meta;

type Story = StoryObj<typeof CityWorkbenchPage>;

export const Default: Story = {};
