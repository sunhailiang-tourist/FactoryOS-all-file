/**
 * 模块：src/apps/web-admin/src/pages/studio-discover/StudioDiscoverPage.lazy.tsx
 * 作用：Discover 发现 — 降智引导 + AiCoach
 * 怎么用：router/modules/studio-discover lazy import
 * 解决：M-06/M-07 本步「你该做什么」
 * 上游：StudioGuideBar
 * 下游：用户继续 Map
 * 关联：plan Step4 · pages/studio-discover/contracts/README.md
 */
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { StudioGuideBar } from "@/components/studio-guide";
// 本步引导 · AiCoach（StudioGuideBar）

/**
 * 功能：Discover 发现页。
 * 业务含义：资产/字段发现步；本 Step 只加引导层。
 * 上游：router studio.discover。
 * 下游：StudioGuideBar。
 */
export default function StudioDiscoverPage() {
  // 业务：不改六步名序；仅挂引导与模拟 AI
  return (
    <Stack spacing={2}>
      <Typography variant="h5" gutterBottom>
        Discover · 发现
      </Typography>
      <StudioGuideBar nodeId="discover" stepLabel="发现" />
      <Typography variant="body2" color="text.secondary">
        route studio.discover · 按引导确认资产清单
      </Typography>
    </Stack>
  );
}
