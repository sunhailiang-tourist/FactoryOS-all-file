/**
 * 模块：src/apps/web-admin/src/pages/studio-freeze/StudioFreezePage.lazy.tsx
 * 作用：Freeze 冻结 — 降智引导 + AiCoach
 * 怎么用：router/modules/studio-freeze lazy import
 * 解决：M-06/M-07 本步「你该做什么」
 * 上游：StudioGuideBar
 * 下游：用户继续 Export
 * 关联：plan Step4 · pages/studio-freeze/contracts/README.md
 */
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { StudioGuideBar } from "@/components/studio-guide";
// 本步引导 · AiCoach（StudioGuideBar）

/**
 * 功能：Freeze 冻结页。
 * 业务含义：冻结已验证配置；本 Step 只加引导层。
 * 上游：router studio.freeze。
 * 下游：StudioGuideBar。
 */
export default function StudioFreezePage() {
  // 业务：不改六步名序；仅挂引导与模拟 AI
  return (
    <Stack spacing={2}>
      <Typography variant="h5" gutterBottom>
        Freeze · 冻结
      </Typography>
      <StudioGuideBar nodeId="freeze" stepLabel="冻结" />
      <Typography variant="body2" color="text.secondary">
        route studio.freeze · 按引导确认冻结
      </Typography>
    </Stack>
  );
}
