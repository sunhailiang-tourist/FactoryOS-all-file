/**
 * 模块：src/apps/web-admin/src/pages/studio-export/StudioExportPage.lazy.tsx
 * 作用：Export 导出 — 降智引导 + AiCoach
 * 怎么用：router/modules/studio-export lazy import
 * 解决：M-06/M-07 本步「你该做什么」
 * 上游：StudioGuideBar
 * 下游：资产中枢（后续 Step）
 * 关联：plan Step4 · pages/studio-export/contracts/README.md
 */
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { StudioGuideBar } from "@/components/studio-guide";
// 本步引导 · AiCoach（StudioGuideBar）

/**
 * 功能：Export 导出页。
 * 业务含义：导出可复用资产包；本 Step 只加引导层。
 * 上游：router studio.export。
 * 下游：StudioGuideBar。
 */
export default function StudioExportPage() {
  // 业务：不改六步名序；仅挂引导与模拟 AI
  return (
    <Stack spacing={2}>
      <Typography variant="h5" gutterBottom>
        Export · 导出
      </Typography>
      <StudioGuideBar nodeId="export" stepLabel="导出" />
      <Typography variant="body2" color="text.secondary">
        route studio.export · 按引导导出资产包
      </Typography>
    </Stack>
  );
}
