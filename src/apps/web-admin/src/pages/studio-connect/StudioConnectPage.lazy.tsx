/**
 * 模块：src/apps/web-admin/src/pages/studio-connect/StudioConnectPage.lazy.tsx
 * 作用：Connect 连通 — 降智引导 + 钉钉/金蝶一键 / 五系统模板
 * 怎么用：router/modules/studio-connect lazy import
 * 解决：M-02 接入主故事可选模板；M-06/M-07 引导
 * 上游：useMvpCityCatalog · StudioGuideBar
 * 下游：用户选模板后继续 Discover
 * 关联：plan Step4 · pages/studio-connect/contracts/README.md
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { StudioGuideBar } from "@/components/studio-guide";
// 本步引导 · AiCoach（StudioGuideBar）
import type { MvpSystem } from "@/mocks/mvp-city";

const DUO_TENANT = "tenant-duo-dingtalk-kingdee";
const FIVE_TENANT = "tenant-multi-five";

/**
 * 功能：Connect 连通页。
 * 业务含义：一键填充双系统或五系统客户模板，数据来自 catalog。
 * 上游：router studio.connect。
 * 下游：StudioGuideBar onAdopt 等同双系统填充。
 */
export default function StudioConnectPage() {
  // 业务：选中系统列表仅来自 catalog，禁止内联租户名
  const { data: catalog } = useMvpCityCatalog();
  const [selected, setSelected] = useState<MvpSystem[]>([]);

  const fillByTenant = (tenantId: string) => {
    if (!catalog) return;
    setSelected(catalog.systems.filter((s) => s.tenantId === tenantId));
  };

  const fillDuo = () => fillByTenant(DUO_TENANT);
  const fillFive = () => fillByTenant(FIVE_TENANT);

  return (
    <Stack spacing={2}>
      <Typography variant="h5" gutterBottom>
        Connect · 连通
      </Typography>
      <StudioGuideBar nodeId="connect" stepLabel="连通" onAdopt={fillDuo} />
      <Box display="flex" gap={1} flexWrap="wrap">
        <Button variant="contained" onClick={fillDuo}>
          一键填充双系统示例
        </Button>
        <Button variant="outlined" onClick={fillFive}>
          五系统客户
        </Button>
      </Box>
      {selected.length > 0 ? (
        <Box component="ul" sx={{ m: 0, pl: 2 }}>
          {selected.map((sys) => (
            <Typography key={sys.id} component="li" variant="body2">
              {sys.displayName}
            </Typography>
          ))}
        </Box>
      ) : (
        <Typography variant="body2" color="text.secondary">
          route studio.connect · 选择上方模板开始
        </Typography>
      )}
    </Stack>
  );
}
