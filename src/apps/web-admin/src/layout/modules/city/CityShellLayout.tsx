/**
 * 模块：src/apps/web-admin/src/layout/modules/city/CityShellLayout.tsx
 * 作用：租户/城市演示壳 — 顶栏端切换 · 城市导航 · 角色 · AI 入口 + Outlet
 * 怎么用：layout/modules/city/registry 登记；路由 layoutId=city
 * 解决：M-01 平台 vs 租户入口；M-02 故事线壳导航；§8.1 顶栏
 * 上游：mvp-session · useMvpCityCatalog
 * 下游：pages/city-home · pulse · hub · workbench · studio/connect
 * 关联：plan Step2/Step8 · M-01 · M-02 · W-06
 */
import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Link from "@mui/material/Link";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import { Link as RouterLink, Outlet, useNavigate } from "react-router-dom";
import type { MvpRoleId, MvpSurface } from "@/mocks/mvp-city";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";

const CITY_NAV = [
  { to: "/city", label: "首页" },
  { to: "/city/pulse", label: "脉搏" },
  { to: "/city/hub", label: "资产" },
  { to: "/city/workbench", label: "工作台" },
  { to: "/studio/connect", label: "接入" },
] as const;

/**
 * 功能：城市壳布局（顶栏 + 城市导航 + Outlet）。
 * 业务含义：租户侧演示入口；平台管理落到租户列表；导航串联主故事。
 * 上游：router layoutId=city。
 * 下游：city-home 等子路由 · /platform/tenants。
 */
export function CityShellLayout() {
  // 业务：等 catalog 就绪再渲染顶栏，租户名来自 MSW 真源
  const navigate = useNavigate();
  const surface = useMvpSessionStore((s) => s.surface);
  const role = useMvpSessionStore((s) => s.role);
  const tenantId = useMvpSessionStore((s) => s.tenantId);
  const setSurface = useMvpSessionStore((s) => s.setSurface);
  const setRole = useMvpSessionStore((s) => s.setRole);
  const { data: catalog, isLoading } = useMvpCityCatalog();

  const onSurface = (next: MvpSurface) => {
    setSurface(next);
    if (next === "platform") {
      navigate("/platform/tenants");
      return;
    }
    navigate("/city");
  };

  if (isLoading || !catalog) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress aria-label="加载城市壳" />
      </Box>
    );
  }

  const tenant = catalog.tenants.find((t) => t.id === tenantId);
  const roles = catalog.roles;

  return (
    <Box minHeight="100vh" display="flex" flexDirection="column">
      <AppBar position="static" color="default" elevation={0}>
        <Toolbar sx={{ gap: 1, flexWrap: "wrap" }}>
          <Typography variant="h6" sx={{ flexGrow: 1 }}>
            {tenant?.name ?? "城市"}
          </Typography>
          <Button
            variant={surface === "platform" ? "contained" : "outlined"}
            size="small"
            aria-pressed={surface === "platform"}
            onClick={() => onSurface("platform")}
          >
            平台管理
          </Button>
          <Button
            variant={surface === "tenant" ? "contained" : "outlined"}
            size="small"
            aria-pressed={surface === "tenant"}
            onClick={() => onSurface("tenant")}
          >
            当前租户
          </Button>
          <TextField
            select
            size="small"
            label="角色"
            value={role}
            onChange={(e) => setRole(e.target.value as MvpRoleId)}
            sx={{ minWidth: 140 }}
          >
            {roles.map((r) => (
              <MenuItem key={r.id} value={r.id}>
                {r.label}
              </MenuItem>
            ))}
          </TextField>
          <Button size="small" variant="text">
            AI
          </Button>
        </Toolbar>
        <Box
          component="nav"
          aria-label="城市导航"
          px={2}
          pb={1.5}
          borderTop={1}
          borderColor="divider"
        >
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
            {CITY_NAV.map((item) => (
              <Link
                key={item.to}
                component={RouterLink}
                to={item.to}
                underline="hover"
                variant="body2"
              >
                {item.label}
              </Link>
            ))}
          </Stack>
        </Box>
      </AppBar>
      <Box component="main" flex={1} p={2}>
        <Outlet />
      </Box>
    </Box>
  );
}
