/**
 * 模块：src/apps/web-admin/src/pages/city-home/CityHomePage.lazy.tsx
 * 作用：城市首页四象限（接入健康 · 运行脉搏 · 资产 · AI 今日）· 象限可连点
 * 怎么用：router/modules/city-home lazy · layoutId=city · index + /home
 * 解决：§8.1 演示首页；M-02 故事线从象限进入脉搏/资产/接入；数据仅经 useMvpCityCatalog（M-08）
 * 上游：useMvpCityCatalog · AiCoach · mvp-session
 * 下游：/studio/connect · /city/pulse · /city/hub
 * 关联：plan Step2/Step8 · M-01 · M-02 · M-08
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

/**
 * 功能：城市首页四象限页面。
 * 业务含义：一眼看接入健康、脉搏、资产与今日 AI；象限 Link 串主故事。
 * 上游：router city.home。
 * 下游：AiCoach onAdopt（演示态）；象限跳转脉搏/资产/接入。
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
  const pendingOutbound = outbound.filter((o) => o.status === "pending").length;
  const pack = catalog.assets[0];
  const script = catalog.aiScripts.find((s) => s.nodeId === "city-home");

  return (
    <Stack spacing={2}>
      <Typography variant="h5">城市首页</Typography>
      <Box
        display="grid"
        gap={2}
        gridTemplateColumns={{ xs: "1fr", md: "1fr 1fr" }}
      >
        <Box component="section" role="region" aria-label="接入健康" p={2} border={1} borderColor="divider" borderRadius={1}>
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

        <Box component="section" role="region" aria-label="运行脉搏" p={2} border={1} borderColor="divider" borderRadius={1}>
          <Typography variant="subtitle1" gutterBottom>
            运行脉搏
          </Typography>
          <Typography variant="body2">开放卡点 {blockers.length}</Typography>
          <Typography variant="body2">待外呼 {pendingOutbound}</Typography>
          <Typography variant="body2">警告 {alerts.length}</Typography>
          <Link component={RouterLink} to="/city/pulse" underline="hover" variant="body2" sx={{ mt: 1, display: "inline-block" }}>
            进入脉搏
          </Link>
        </Box>

        <Box component="section" role="region" aria-label="资产" p={2} border={1} borderColor="divider" borderRadius={1}>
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

        <Box component="section" role="region" aria-label="AI 今日" p={2} border={1} borderColor="divider" borderRadius={1}>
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
      </Box>
    </Stack>
  );
}
