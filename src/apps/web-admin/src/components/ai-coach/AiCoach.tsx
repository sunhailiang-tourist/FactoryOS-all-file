/**
 * 模块：src/apps/web-admin/src/components/ai-coach/AiCoach.tsx
 * 作用：全节点模拟 AI 旁白 / 建议 / 一键采纳
 * 怎么用：<AiCoach nodeId narration suggestion onAdopt />
 * 解决：M-07 接入与运行降智引导
 * 上游：mvp-city ai-scripts · 各业务页
 * 下游：用户点击采纳
 * 关联：plan Step1 · T1-03
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";

export type AiCoachProps = {
  nodeId: string;
  narration: string;
  suggestion: string;
  onAdopt?: () => void;
};

/**
 * 功能：渲染 AI 教练浮层卡片。
 * 业务含义：告诉用户「现在该做什么」并可采纳建议。
 * 上游：页面传入脚本文案。
 * 下游：onAdopt 回调填表/跳转。
 */
export function AiCoach({ nodeId, narration, suggestion, onAdopt }: AiCoachProps) {
  // 业务：按节点展示 AI 旁白与建议；采纳触发上游填表/跳转回调（Mock 演示无真 LLM）
  return (
    <Paper
      elevation={2}
      data-testid="ai-coach"
      data-node-id={nodeId}
      sx={{
        p: 2,
        borderRadius: 2,
        border: "1px solid",
        borderColor: "primary.light",
        bgcolor: "background.paper",
      }}
    >
      {/* 业务：节点标识，便于全路径挂载时辨认当前教练上下文 */}
      <Typography variant="overline" color="primary">
        AI 助手 · {nodeId}
      </Typography>
      {/* 业务：降智主文案 — 「你现在该做什么」 */}
      <Typography variant="body1" sx={{ mt: 0.5, fontWeight: 600 }}>
        {narration}
      </Typography>
      {/* 业务：可一键采纳的具体建议 */}
      <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
        {suggestion}
      </Typography>
      <Box mt={1.5}>
        {/* 业务：用户确认采纳建议 */}
        <Button variant="contained" size="small" onClick={() => onAdopt?.()}>
          采纳
        </Button>
      </Box>
    </Paper>
  );
}
