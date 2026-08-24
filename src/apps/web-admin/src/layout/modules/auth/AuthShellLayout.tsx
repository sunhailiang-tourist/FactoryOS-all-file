/**
 * 模块：src/apps/web-admin/src/layout/modules/auth/AuthShellLayout.tsx
 * 作用：登录域透传壳（无侧栏/顶栏）
 * 怎么用：layout/modules/auth/registry 登记；layoutId=auth · pathPrefix=/login
 * 解决：登录页与城市/Studio/平台壳隔离，全屏暗色画布
 * 上游：router layoutId=auth
 * 下游：pages/auth-login
 * 关联：plan Step1 · V-01
 */
import Box from "@mui/material/Box";
import { Outlet } from "react-router-dom";

/**
 * 功能：登录域 Outlet 容器。
 * 业务含义：登录不是城市壳的一页，独立全屏；暗色底对齐 Make PageLogin。
 * 上游：router layoutId=auth。
 * 下游：AuthLoginPage。
 */
export function AuthShellLayout() {
  // 业务：无导航 chrome，避免登录页被城市顶栏污染
  return (
    <Box minHeight="100vh" bgcolor="#010510">
      <Outlet />
    </Box>
  );
}
