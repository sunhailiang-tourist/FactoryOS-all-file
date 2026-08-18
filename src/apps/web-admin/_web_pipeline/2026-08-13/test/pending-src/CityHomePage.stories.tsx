/**
 * 模块：src/apps/web-admin/src/pages/city-home/CityHomePage.stories.tsx
 * 作用：Step2 · 城市首页 Storybook
 * 怎么用：pnpm storybook → Pages/City/Home
 * 解决：plan Step2 验收盘 Storybook
 * 上游：CityHomePage.lazy.tsx
 * 下游：W-08
 * 关联：plan Step2
 *
 * 落盘说明：复制到 src/pages/city-home/CityHomePage.stories.tsx（须 code.ok）
 */
import type { Meta, StoryObj } from "@storybook/react";
import { withPadding } from "../../../.storybook/decorators";
import CityHomePage from "./CityHomePage.lazy";

const meta: Meta<typeof CityHomePage> = {
  title: "Pages/City/Home",
  component: CityHomePage,
  decorators: [(Story) => withPadding(<Story />)],
  tags: ["autodocs"],
};

export default meta;

type Story = StoryObj<typeof CityHomePage>;

export const Default: Story = {};
