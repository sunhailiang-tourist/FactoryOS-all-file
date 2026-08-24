/**
 * 模块：src/apps/web-admin/src/pages/auth-login/AuthLoginPage.stories.tsx
 * 作用：Step1 · 登录页 Storybook
 * 怎么用：pnpm storybook → Pages/Auth/Login
 * 解决：plan Step1 视觉对照
 * 上游：AuthLoginPage.lazy.tsx
 * 下游：W-08
 * 关联：plan Step1 · V-01
 */
import type { Meta, StoryObj } from "@storybook/react";
import AuthLoginPage from "./AuthLoginPage.lazy";

const meta: Meta<typeof AuthLoginPage> = {
  title: "Pages/Auth/Login",
  component: AuthLoginPage,
  parameters: { layout: "fullscreen" },
  tags: ["autodocs"],
};

export default meta;

type Story = StoryObj<typeof AuthLoginPage>;

export const Default: Story = {};
