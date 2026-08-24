/**
 * 模块：src/apps/web-admin/src/components/ax-shell/AxAppShell.tsx
 * 作用：登录后统一五域暗色壳（256px 侧栏 + 顶栏 + Outlet 区）
 * 怎么用：city / studio / platform layout 包一层
 * 解决：去掉顶栏堆按钮与三套壳互抢；一眼知道五条业务线
 * 上游：nav.ts · mvp-session
 * 下游：各域 Outlet
 * 关联：plan Step2 · V-03
 */
import DashboardOutlinedIcon from "@mui/icons-material/DashboardOutlined";
import FolderOutlinedIcon from "@mui/icons-material/FolderOutlined";
import HubOutlinedIcon from "@mui/icons-material/HubOutlined";
import SettingsOutlinedIcon from "@mui/icons-material/SettingsOutlined";
import ShieldOutlinedIcon from "@mui/icons-material/ShieldOutlined";
import Box from "@mui/material/Box";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useEffect, useState, type ReactNode } from "react";
import { Link as RouterLink, useLocation } from "react-router-dom";
import axLogo from "./ax-os-logo.png";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";
import { AX_NAV, axShellTitle } from "./nav";

const SIDEBAR_W = 256;

const ICONS: Record<string, typeof DashboardOutlinedIcon> = {
  "/city": DashboardOutlinedIcon,
  "/studio/connect": HubOutlinedIcon,
  "/city/hub": FolderOutlinedIcon,
  "/city/pulse": ShieldOutlinedIcon,
  "/platform/tenants": SettingsOutlinedIcon,
};

type AxAppShellProps = {
  children: ReactNode;
};

/**
 * 功能：渲染五域侧栏 + 顶栏 + 主区。
 * 业务含义：登录后唯一 chrome；工作台不进五域。
 * 上游：CityShellLayout · StudioShellLayout · PlatformShellLayout。
 * 下游：children（Outlet）。
 */
export function AxAppShell({ children }: AxAppShellProps) {
  // 业务：侧栏五域固定；顶栏只留标题与系统状态，不再堆角色/端切换
  const location = useLocation();
  const role = useMvpSessionStore((s) => s.role);
  const [clock, setClock] = useState(() =>
    new Date().toLocaleTimeString("zh-CN", { hour12: false }),
  );

  useEffect(() => {
    const id = window.setInterval(() => {
      setClock(new Date().toLocaleTimeString("zh-CN", { hour12: false }));
    }, 1000);
    return () => window.clearInterval(id);
  }, []);

  const title = axShellTitle(location.pathname);

  return (
    <Box display="flex" minHeight="100vh" bgcolor="#020617" color="#e2e8f0">
      <Box
        component="aside"
        width={SIDEBAR_W}
        flexShrink={0}
        display="flex"
        flexDirection="column"
        sx={{
          bgcolor: "rgba(15, 23, 42, 0.97)",
          borderRight: "1px solid",
          borderColor: "divider",
        }}
      >
        <Box px={2.5} py={2.5} sx={{ borderBottom: "1px solid", borderColor: "divider" }}>
          <Stack direction="row" spacing={1.25} alignItems="center">
            <Box component="img" src={axLogo} alt="" sx={{ height: 28, width: "auto" }} />
            <Box>
              <Typography sx={{ fontFamily: "'Exo 2', sans-serif", fontWeight: 800, fontSize: 16, lineHeight: 1 }}>
                Ax OS
              </Typography>
              <Typography sx={{ fontSize: 9, color: "#60a5fa", letterSpacing: "0.16em", fontWeight: 600, mt: 0.5 }}>
                智能中枢系统
              </Typography>
            </Box>
          </Stack>
        </Box>

        <Box component="nav" aria-label="五域导航" flex={1} py={1.5}>
          {AX_NAV.map((item) => {
            const active = item.match(location.pathname);
            const Icon = ICONS[item.to] ?? DashboardOutlinedIcon;
            return (
              <Link
                key={item.to}
                component={RouterLink}
                to={item.to}
                underline="none"
                aria-current={active ? "page" : undefined}
                sx={{
                  display: "flex",
                  alignItems: "center",
                  gap: 1.5,
                  px: 3,
                  py: 1.5,
                  fontSize: 14,
                  fontWeight: active ? 600 : 400,
                  color: active ? "#3b82f6" : "#94a3b8",
                  bgcolor: active ? "rgba(30, 41, 59, 0.9)" : "transparent",
                  borderLeft: active ? "4px solid #3b82f6" : "4px solid transparent",
                  "&:hover": { color: "#e2e8f0" },
                }}
              >
                <Icon sx={{ fontSize: 16 }} />
                {item.label}
              </Link>
            );
          })}
        </Box>

        <Box px={2} py={2} sx={{ borderTop: "1px solid", borderColor: "divider" }}>
          <Box sx={{ px: 1.5, py: 1.25, borderRadius: 2, bgcolor: "rgba(30, 41, 59, 0.6)" }}>
            <Typography variant="caption" display="block" fontWeight={700} color="#fff" noWrap>
              哈森灯塔项目组
            </Typography>
            <Typography sx={{ fontSize: 10, color: "text.secondary" }}>{role} · v1.0.0</Typography>
          </Box>
        </Box>
      </Box>

      <Box flex={1} display="flex" flexDirection="column" minWidth={0}>
        <Box
          component="header"
          height={56}
          display="flex"
          alignItems="center"
          justifyContent="space-between"
          px={3}
          sx={{ bgcolor: "rgba(15, 23, 42, 0.7)", borderBottom: "1px solid", borderColor: "divider" }}
        >
          <Typography fontWeight={600} fontSize={14}>
            {title}
          </Typography>
          <Stack direction="row" spacing={2} alignItems="center" color="text.secondary">
            <Stack direction="row" spacing={1} alignItems="center">
              <Box width={8} height={8} borderRadius="50%" bgcolor="#34d399" />
              <Typography variant="caption">系统正常运行</Typography>
            </Stack>
            <Typography variant="caption" fontFamily="ui-monospace, monospace" sx={{ fontSize: 10 }}>
              {clock}
            </Typography>
          </Stack>
        </Box>
        <Box component="main" flex={1} p={3} overflow="auto">
          {children}
        </Box>
      </Box>
    </Box>
  );
}
