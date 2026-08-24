/**
 * 模块：src/apps/web-admin/src/pages/city-home/CityHomePage.lazy.tsx
 * 作用：制造全景 — KPI 条 + 待办 + 主区（接入/脉搏/资产/AI）
 * 怎么用：router/modules/city-home lazy · layoutId=city · index + /home
 * 解决：V-04 有主次的经营驾驶舱，禁止等权四宫格
 * 上游：useMvpCityCatalog · AiCoach · mvp-session
 * 下游：/studio/connect · /city/pulse · /city/hub · /city/workbench
 * 关联：plan Step2/Step3 · V-04 · M-08
 */
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { Link as RouterLink } from "react-router-dom";
import { AiCoach } from "@/components/ai-coach";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";

const kpiSx = {
  p: 2,
  borderRadius: 2,
  border: "1px solid",
  borderColor: "divider",
  background: "linear-gradient(135deg, #1e293b, #0f172a)",
} as const;

/**
 * 功能：制造全景首页。
 * 业务含义：先看指标和待办，再进具体域；数据只来自 catalog。
 * 上游：router city.home。
 * 下游：象限/待办跳转脉搏/资产/接入/工作台。
 */
export default function CityHomePage() {
  // 业务：按当前租户切片 catalog；禁止页面内联租户/系统字面量
  const tenantId = useMvpSessionStore((s) => s.tenantId);
  const { data: catalog, isLoading, isError } = useMvpCityCatalog();

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress aria-label="加载城市目录" />
      </Box>
    );
  }

  if (isError || !catalog) {
    return (
      <Typography color="error" role="alert">
        城市目录加载失败
      </Typography>
    );
  }

  const systems = catalog.systems.filter((s) => s.tenantId === tenantId);
  const { blockers, outbound, alerts } = catalog.ops;
  const pendingOutbound = outbound.filter((o) => o.status === "pending");
  const pack = catalog.assets[0];
  const script = catalog.aiScripts.find((s) => s.nodeId === "city-home");
  const todos = [
    ...blockers.map((b) => ({ id: b.id, label: `${b.node} · ${b.reason}`, href: "/city/pulse", urgent: true })),
    ...pendingOutbound.map((o) => ({ id: o.id, label: `待外呼 · ${o.target}`, href: "/city/pulse", urgent: false })),
  ];

  return (
    <Stack spacing={3}>
      <Typography variant="h5">制造全景</Typography>

      <Box
        role="region"
        aria-label="经营指标"
        display="grid"
        gap={2}
        gridTemplateColumns={{ xs: "1fr 1fr", md: "repeat(4, 1fr)" }}
      >
        <Box sx={kpiSx}>
          <Typography variant="caption" color="text.secondary">
            已连系统
          </Typography>
          <Typography variant="h4" fontWeight={700}>
            {systems.length}
          </Typography>
        </Box>
        <Box sx={kpiSx}>
          <Typography variant="caption" color="text.secondary">
            开放卡点
          </Typography>
          <Typography variant="h4" fontWeight={700}>
            {blockers.length}
          </Typography>
        </Box>
        <Box sx={kpiSx}>
          <Typography variant="caption" color="text.secondary">
            待外呼
          </Typography>
          <Typography variant="h4" fontWeight={700}>
            {pendingOutbound.length}
          </Typography>
        </Box>
        <Box sx={kpiSx}>
          <Typography variant="caption" color="text.secondary">
            警告
          </Typography>
          <Typography variant="h4" fontWeight={700}>
            {alerts.length}
          </Typography>
        </Box>
      </Box>

      <Box display="grid" gap={2} gridTemplateColumns={{ xs: "1fr", md: "1fr 2fr" }}>
        <Box component="section" role="region" aria-label="待办事项" p={2} border={1} borderColor="divider" borderRadius={2}>
          <Typography variant="subtitle1" gutterBottom>
            待办事项
          </Typography>
          {todos.length === 0 ? (
            <Typography variant="body2" color="text.secondary">
              暂无待办
            </Typography>
          ) : (
            <Stack spacing={1}>
              {todos.map((item) => (
                <Link key={item.id} component={RouterLink} to={item.href} underline="hover" variant="body2">
                  {item.label}
                </Link>
              ))}
            </Stack>
          )}
          <Link component={RouterLink} to="/city/workbench" underline="hover" variant="body2" sx={{ mt: 2, display: "inline-block" }}>
            进入工作台
          </Link>
        </Box>

        <Stack spacing={2}>
          <Box component="section" role="region" aria-label="接入健康" p={2} border={1} borderColor="divider" borderRadius={2}>
            <Typography variant="subtitle1" gutterBottom>
              接入健康
            </Typography>
            <Typography variant="body2">已连系统数 {systems.length}</Typography>
            <Typography variant="body2" sx={{ mt: 1 }}>
              {systems.map((s) => s.displayName).join(" · ")}
            </Typography>
            <Link component={RouterLink} to="/studio/connect" underline="hover" variant="body2" sx={{ mt: 1, display: "inline-block" }}>
              进入接入
            </Link>
          </Box>

          <Box component="section" role="region" aria-label="运行脉搏" p={2} border={1} borderColor="divider" borderRadius={2}>
            <Typography variant="subtitle1" gutterBottom>
              运行脉搏
            </Typography>
            <Typography variant="body2">开放卡点 {blockers.length}</Typography>
            <Typography variant="body2">待外呼 {pendingOutbound.length}</Typography>
            <Typography variant="body2">警告 {alerts.length}</Typography>
            <Link component={RouterLink} to="/city/pulse" underline="hover" variant="body2" sx={{ mt: 1, display: "inline-block" }}>
              进入脉搏
            </Link>
          </Box>

          <Box component="section" role="region" aria-label="资产" p={2} border={1} borderColor="divider" borderRadius={2}>
            <Typography variant="subtitle1" gutterBottom>
              资产
            </Typography>
            <Typography variant="body2">已沉淀包数 {catalog.assets.length}</Typography>
            {pack ? (
              <Typography variant="body2" sx={{ mt: 1 }}>
                最近复用 · {pack.name}
              </Typography>
            ) : null}
            <Link component={RouterLink} to="/city/hub" underline="hover" variant="body2" sx={{ mt: 1, display: "inline-block" }}>
              进入资产
            </Link>
          </Box>
        </Stack>
      </Box>

      <Box component="section" role="region" aria-label="AI 今日" p={2} border={1} borderColor="divider" borderRadius={2}>
        <Typography variant="subtitle1" gutterBottom>
          AI 今日
        </Typography>
        {script ? (
          <AiCoach
            nodeId={script.nodeId}
            narration={script.narration}
            suggestion={script.suggestion}
            onAdopt={() => {
              // 业务：演示采纳 — 后续可跳运营脉搏；本页保持可点即可
            }}
          />
        ) : null}
      </Box>
    </Stack>
  );
}
