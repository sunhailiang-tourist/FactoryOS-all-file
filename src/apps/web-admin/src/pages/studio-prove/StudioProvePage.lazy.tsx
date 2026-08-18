/**
 * 模块：src/apps/web-admin/src/pages/studio-prove/StudioProvePage.lazy.tsx
 * 作用：Prove 验证 — 降智引导 + AiCoach
 * 怎么用：router/modules/studio-prove lazy import
 * 解决：M-06/M-07 本步「你该做什么」
 * 上游：StudioGuideBar
 * 下游：用户继续 Freeze
 * 关联：plan Step4 · pages/studio-prove/contracts/README.md
 */
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { StudioGuideBar } from "@/components/studio-guide";
// 本步引导 · AiCoach（StudioGuideBar）

/**
 * 功能：Prove 验证页。
 * 业务含义：证明/双签步；本 Step 只加引导层。
 * 上游：router studio.prove。
 * 下游：StudioGuideBar。
 */
export default function StudioProvePage() {
  // 业务：不改六步名序；仅挂引导与模拟 AI
  return (
    <Stack spacing={2}>
      <Typography variant="h5" gutterBottom>
        Prove · 验证
      </Typography>
      <StudioGuideBar nodeId="prove" stepLabel="验证" />
      <Typography variant="body2" color="text.secondary">
        route studio.prove · 按引导解读证明并双签
      </Typography>
    </Stack>
  );
}
