/**
 * 模块：src/apps/web-admin/src/components/theme.ts
 * 作用：MUI appTheme 定义（Ax OS 暗色中枢）
 * 怎么用：AppThemeProvider import appTheme
 * 解决：Design token 单点；登录后壳与首页同一套暗色
 * 上游：Make theme.css · #020617 / #3b82f6
 * 下游：AppThemeProvider
 * 关联：components/README.md · plan Step2
 */
import { createTheme } from "@mui/material/styles";

export const appTheme = createTheme({
  palette: {
    mode: "dark",
    primary: { main: "#3b82f6", light: "#60a5fa" },
    success: { main: "#34d399" },
    warning: { main: "#f59e0b" },
    error: { main: "#f43f5e" },
    background: { default: "#020617", paper: "#0f172a" },
    text: {
      primary: "#e2e8f0",
      secondary: "#94a3b8",
    },
    divider: "rgba(51, 65, 85, 0.6)",
  },
  typography: {
    fontFamily:
      '"Noto Sans SC", "Exo 2", "Roboto", "Helvetica", "Arial", "PingFang SC", "Microsoft YaHei", sans-serif',
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: { backgroundColor: "#020617" },
      },
    },
  },
});
