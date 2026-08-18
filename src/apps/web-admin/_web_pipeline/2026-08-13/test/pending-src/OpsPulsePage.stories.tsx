/**
 * 模块：src/apps/web-admin/src/pages/ops-pulse/OpsPulsePage.stories.tsx
 * 作用：Step5 · 运营脉搏 Storybook
 * 怎么用：pnpm storybook → Pages/City/OpsPulse
 * 解决：卡点/通知/外呼/警告可视化
 * 上游：OpsPulsePage.lazy.tsx
 * 下游：W-08
 * 关联：plan Step5
 *
 * 落盘说明：无 code.ok 不可写 src；「可以开始」后复制到
 * src/pages/ops-pulse/OpsPulsePage.stories.tsx
 */
import type { Meta, StoryObj } from "@storybook/react";
import { withPadding } from "../../../.storybook/decorators";
import OpsPulsePage from "./OpsPulsePage.lazy";

const meta: Meta<typeof OpsPulsePage> = {
  title: "Pages/City/OpsPulse",
  component: OpsPulsePage,
  decorators: [(Story) => withPadding(<Story />)],
  tags: ["autodocs"],
};

export default meta;

type Story = StoryObj<typeof OpsPulsePage>;

export const Default: Story = {};
