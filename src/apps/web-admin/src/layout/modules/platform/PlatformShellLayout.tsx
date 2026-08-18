/**
 * 模块：src/apps/web-admin/src/layout/modules/platform/PlatformShellLayout.tsx
 * 作用：平台管理端壳 — 标题 + Outlet（无城市四象限）
 * 怎么用：layout/modules/platform/registry 登记；layoutId=platform
 * 解决：M-01 平台入口与租户壳可区分
 * 上游：mvp-session surface=platform
 * 下游：platform-tenants（Step 3）
 * 关联：plan Step2 · M-01
 */
import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import { Outlet } from "react-router-dom";

/**
 * 功能：平台端壳布局。
 * 业务含义：平台超管入口；本 Step 仅可区分，租户列表属 Step 3。
 * 上游：router layoutId=platform。
 * 下游：Outlet 子路由。
 */
export function PlatformShellLayout() {
  // 业务：平台壳不渲染城市四象限，仅标题 + 子路由出口
  return (
    <Box minHeight="100vh" display="flex" flexDirection="column">
      <AppBar position="static" color="default" elevation={0}>
        <Toolbar>
          <Typography variant="h6">平台管理</Typography>
        </Toolbar>
      </AppBar>
      <Box component="main" flex={1} p={2}>
        <Outlet />
      </Box>
    </Box>
  );
}
