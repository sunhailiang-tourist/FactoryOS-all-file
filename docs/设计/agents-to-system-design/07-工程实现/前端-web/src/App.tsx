/**
 * 应用壳：按角色过滤 Registry 菜单 + Outlet。
 * 侧栏只展示 inMenu 且非参数路由的项（产品 V1：工作台 / 项目）。
 */
import {
  AppBar,
  Box,
  CssBaseline,
  Drawer,
  FormControl,
  InputLabel,
  List,
  ListItemButton,
  ListItemText,
  MenuItem,
  Select,
  Toolbar,
  Typography,
} from "@mui/material";
import { Link as RouterLink, Outlet, useLocation } from "react-router-dom";
import { useEffect, useMemo, useState } from "react";
import { FRONTEND_MODULE_REGISTRY, type ModuleRoles } from "./platform/registry";
import { getActorId, getJson, setActorId } from "./platform/apiClient";

const DRAWER = 248;

const ACTOR_ROLE: Record<string, ModuleRoles> = {
  actor_biz: "biz",
  actor_it: "it",
  actor_audit: "audit",
  actor_admin: "admin",
};

export default function App() {
  const loc = useLocation();
  const [actor, setActor] = useState(getActorId());
  const [actors, setActors] = useState<{ actor_id: string; display_name: string }[]>([]);

  useEffect(() => {
    getJson<{ actors: { actor_id: string; display_name: string }[] }>("/api/v1/meta/actors").then(
      (e) => {
        if (e.code === "ARW_OK") setActors(e.data.actors || []);
      },
    );
  }, []);

  const role = ACTOR_ROLE[actor] || "it";
  const items = useMemo(() => {
    return [...FRONTEND_MODULE_REGISTRY]
      .filter((m) => m.inMenu)
      .filter((m) => m.roles.includes(role))
      .filter((m) => !m.routePrefix.includes(":"))
      .sort((a, b) => a.order - b.order);
  }, [role]);

  return (
    <Box sx={{ display: "flex" }}>
      <CssBaseline />
      <AppBar position="fixed" sx={{ zIndex: (t) => t.zIndex.drawer + 1 }}>
        <Toolbar sx={{ gap: 2 }}>
          <Typography variant="h5" noWrap sx={{ flexGrow: 1, fontWeight: 800, letterSpacing: "0.04em" }}>
            ARW
          </Typography>
          <FormControl size="small" sx={{ minWidth: 160, bgcolor: "background.paper", borderRadius: 1 }}>
            <InputLabel>身份</InputLabel>
            <Select
              label="身份"
              value={actor}
              onChange={(e) => {
                const v = e.target.value;
                setActor(v);
                setActorId(v);
              }}
            >
              {(actors.length
                ? actors
                : [
                    { actor_id: "actor_it", display_name: "IT" },
                    { actor_id: "actor_biz", display_name: "业务" },
                    { actor_id: "actor_admin", display_name: "管理员" },
                  ]
              ).map((a) => (
                <MenuItem key={a.actor_id} value={a.actor_id}>
                  {a.display_name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Toolbar>
      </AppBar>
      <Drawer
        variant="permanent"
        sx={{
          width: DRAWER,
          [`& .MuiDrawer-paper`]: { width: DRAWER, boxSizing: "border-box" },
        }}
      >
        <Toolbar />
        <List>
          {items.map((m) => (
            <ListItemButton
              key={m.id}
              component={RouterLink}
              to={m.routePrefix}
              selected={
                m.routePrefix === "/"
                  ? loc.pathname === "/"
                  : loc.pathname === m.routePrefix || loc.pathname.startsWith(`${m.routePrefix}/`)
              }
              sx={{
                "&.Mui-selected": {
                  bgcolor: "rgba(27, 79, 114, 0.12)",
                  "& .MuiListItemText-primary": { fontWeight: 800, color: "primary.main" },
                },
              }}
            >
              <ListItemText primary={m.menuLabel} />
            </ListItemButton>
          ))}
        </List>
      </Drawer>
      <Box component="main" sx={{ flexGrow: 1 }}>
        <Toolbar />
        <Outlet />
      </Box>
    </Box>
  );
}
