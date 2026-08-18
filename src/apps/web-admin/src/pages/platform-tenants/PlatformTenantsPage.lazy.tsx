/**
 * 模块：src/apps/web-admin/src/pages/platform-tenants/PlatformTenantsPage.lazy.tsx
 * 作用：平台超管 · 租户卡片列表；进入租户切 city 壳
 * 怎么用：router platform.tenants · layoutId=platform
 * 解决：M-01 / §8.2 平台管租户入口
 * 上游：useMvpCityCatalog · mvp-session
 * 下游：navigate /city/home
 * 关联：plan Step3 · M-01 · M-08
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useNavigate } from "react-router-dom";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";

/**
 * 功能：平台租户列表页。
 * 业务含义：展示 mvp-city 租户卡片（系统数/Overlay/影子/开写）。
 * 上游：router platform.tenants。
 * 下游：mvp-session · /city/home。
 */
export default function PlatformTenantsPage() {
  // 业务：列表数据唯一真源 catalog；禁止页面内联租户字面量
  const navigate = useNavigate();
  const setTenantId = useMvpSessionStore((s) => s.setTenantId);
  const setSurface = useMvpSessionStore((s) => s.setSurface);
  const { data: catalog, isLoading, isError } = useMvpCityCatalog();

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress aria-label="加载租户列表" />
      </Box>
    );
  }

  if (isError || !catalog) {
    return (
      <Typography color="error" role="alert">
        租户目录加载失败
      </Typography>
    );
  }

  return (
    <Stack spacing={2}>
      <Typography variant="h5">平台租户</Typography>
      <Box
        display="grid"
        gap={2}
        gridTemplateColumns={{ xs: "1fr", md: "1fr 1fr" }}
      >
        {catalog.tenants.map((tenant) => (
          <Box
            key={tenant.id}
            component="article"
            role="article"
            aria-label={tenant.name}
            p={2}
            border={1}
            borderColor="divider"
            borderRadius={1}
          >
            <Typography variant="subtitle1" gutterBottom>
              {tenant.name}
            </Typography>
            <Typography variant="body2">系统数 {tenant.systemCount}</Typography>
            <Typography variant="body2">{tenant.pathLabel}</Typography>
            <Typography variant="body2">
              {tenant.shadowMode ? "影子" : "非影子"}
              {" · "}
              {tenant.writeApproved ? "开写" : "未开写"}
            </Typography>
            <Box mt={1.5}>
              <Button
                variant="contained"
                size="small"
                onClick={() => {
                  // 业务：进入租户 — 写会话并切到城市首页
                  setTenantId(tenant.id);
                  setSurface("tenant");
                  navigate("/city/home");
                }}
              >
                进入
              </Button>
            </Box>
          </Box>
        ))}
      </Box>
    </Stack>
  );
}
