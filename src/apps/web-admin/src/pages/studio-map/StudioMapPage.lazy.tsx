/**
 * 模块：src/apps/web-admin/src/pages/studio-map/StudioMapPage.lazy.tsx
 * 作用：Map 映射 — 降智引导 + AiCoach
 * 怎么用：router/modules/studio-map lazy import
 * 解决：M-06/M-07 本步「你该做什么」
 * 上游：StudioGuideBar
 * 下游：用户继续 Prove
 * 关联：plan Step4 · pages/studio-map/contracts/README.md
 */
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { StudioGuideBar } from "@/components/studio-guide";
// 本步引导 · AiCoach（StudioGuideBar）

/**
 * 功能：Map 映射页。
 * 业务含义：字段映射步；本 Step 只加引导层。
 * 上游：router studio.map。
 * 下游：StudioGuideBar。
 */
export default function StudioMapPage() {
  // 业务：不改六步名序；仅挂引导与模拟 AI
  return (
    <Stack spacing={2}>
      <Typography variant="h5" gutterBottom>
        Map · 映射
      </Typography>
      <StudioGuideBar nodeId="map" stepLabel="映射" />
      <Typography variant="body2" color="text.secondary">
        route studio.map · 按引导核对字段对应
      </Typography>
    </Stack>
  );
}
