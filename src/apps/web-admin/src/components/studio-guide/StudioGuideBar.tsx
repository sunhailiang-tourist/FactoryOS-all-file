/**
 * 模块：src/apps/web-admin/src/components/studio-guide/StudioGuideBar.tsx
 * 作用：Studio 六步共用降智引导条（白话 + AiCoach + 下一步）
 * 怎么用：<StudioGuideBar nodeId="connect" onAdopt={...} />
 * 解决：M-06/M-07 避免六页复制引导层
 * 上游：listAiScripts · AiCoach
 * 下游：pages/studio-*
 * 关联：plan Step4 · §8.3
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { AiCoach } from "@/components/ai-coach";
import { listAiScripts } from "@/mocks/mvp-city";

export type StudioGuideBarProps = {
  /** 业务：与 mvp-city ai-scripts.nodeId 对齐 */
  nodeId: string;
  /** 业务：白话步骤短标题（如「连通」） */
  stepLabel: string;
  /** 业务：采纳 AI 建议（Connect 上等同模板填充） */
  onAdopt?: () => void;
  /** 业务：主 CTA「下一步」 */
  onNext?: () => void;
};

/**
 * 功能：渲染本步引导 region。
 * 业务含义：告诉用户「你该做什么」并挂模拟 AI。
 * 上游：studio 各步 lazy 页。
 * 下游：AiCoach · 下一步按钮。
 */
export function StudioGuideBar({ nodeId, stepLabel, onAdopt, onNext }: StudioGuideBarProps) {
  // 业务：脚本唯一真源 mvp-city；缺脚本时仍出壳避免整页空白
  const script = listAiScripts().find((s) => s.nodeId === nodeId);
  const narration = script?.narration ?? `完成本步：${stepLabel}`;
  const suggestion = script?.suggestion ?? "按提示继续";

  return (
    <Box
      component="section"
      role="region"
      aria-label="本步引导"
      sx={{
        p: 2,
        mb: 2,
        border: 1,
        borderColor: "divider",
        borderRadius: 1,
        bgcolor: "background.paper",
      }}
    >
      <Stack spacing={1.5}>
        <Typography variant="subtitle1">本步引导 · {stepLabel}</Typography>
        <Typography variant="body2" color="text.secondary">
          你该做什么
        </Typography>
        <Typography variant="body1">{narration}</Typography>
        <AiCoach
          nodeId={nodeId}
          narration={narration}
          suggestion={suggestion}
          onAdopt={onAdopt}
        />
        <Box>
          <Button variant="outlined" onClick={() => onNext?.()}>
            下一步
          </Button>
        </Box>
      </Stack>
    </Box>
  );
}
