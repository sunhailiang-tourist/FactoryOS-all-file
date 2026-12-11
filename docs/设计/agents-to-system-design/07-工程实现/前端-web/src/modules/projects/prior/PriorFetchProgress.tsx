/**
 * 先验抓取等待态：中间进度条 + 阶段文案 + 已用时。
 * 作用：GitHub 全量仓等长耗时抓取时避免「白屏干等像卡死」。
 * 上游：PriorDeskPage livePreviewLoading。
 * 下游：无（纯展示；真实进度以后端完成为准，前端为不确定进度动画）。
 */
import { useEffect, useMemo, useState } from "react";
import { Box, LinearProgress, Stack, Typography } from "@mui/material";

const GITHUB_STAGES = [
  "解析仓库地址…",
  "拉取文件树…",
  "下载 zipball（大仓可能需数分钟）…",
  "物化文档并整理预览…",
  "仍在抓取，请稍候（未卡死）…",
];

const DEFAULT_STAGES = [
  "连接目标站点…",
  "抓取正文…",
  "整理预览…",
  "仍在抓取，请稍候…",
];

function formatElapsed(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  if (m <= 0) return `${s} 秒`;
  return `${m} 分 ${s.toString().padStart(2, "0")} 秒`;
}

export function PriorFetchProgress(props: {
  channel?: string | null;
  url?: string | null;
}) {
  const isGithub = String(props.channel || "").toLowerCase() === "github";
  const stages = isGithub ? GITHUB_STAGES : DEFAULT_STAGES;
  const [elapsed, setElapsed] = useState(0);
  const [stageIdx, setStageIdx] = useState(0);
  /** 不确定进度：缓升至 ~92%，完成由父组件卸下本组件。 */
  const softPct = useMemo(() => {
    // 前 30s 升到 55%，之后缓慢逼近 92%
    if (elapsed <= 30) return Math.min(55, 8 + elapsed * 1.5);
    return Math.min(92, 55 + (elapsed - 30) * 0.35);
  }, [elapsed]);

  useEffect(() => {
    setElapsed(0);
    setStageIdx(0);
    const tick = window.setInterval(() => setElapsed((n) => n + 1), 1000);
    const stage = window.setInterval(
      () => setStageIdx((i) => Math.min(i + 1, stages.length - 1)),
      isGithub ? 12000 : 8000,
    );
    return () => {
      window.clearInterval(tick);
      window.clearInterval(stage);
    };
  }, [props.url, props.channel, isGithub, stages.length]);

  return (
    <Box
      sx={{
        flex: 1,
        minHeight: 280,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 1,
        bgcolor: "#fafbfd",
        px: 3,
        py: 4,
      }}
    >
      <Stack spacing={2} alignItems="center" sx={{ width: "100%", maxWidth: 440 }}>
        <Typography variant="subtitle1" fontWeight={700}>
          {isGithub ? "正在抓取 GitHub 仓资产" : "正在抓取正文"}
        </Typography>
        <Typography variant="body2" color="text.secondary" textAlign="center">
          {stages[stageIdx]}
        </Typography>
        <Box sx={{ width: "100%" }}>
          <LinearProgress
            variant="determinate"
            value={softPct}
            sx={{
              height: 8,
              borderRadius: 4,
              bgcolor: "rgba(11,95,255,0.08)",
              "& .MuiLinearProgress-bar": {
                borderRadius: 4,
                transition: "transform 0.8s linear",
              },
            }}
          />
          <Stack direction="row" justifyContent="space-between" sx={{ mt: 0.75 }}>
            <Typography variant="caption" color="text.secondary">
              约 {Math.round(softPct)}%（估算，非精确字节）
            </Typography>
            <Typography variant="caption" color="text.secondary">
              已用时 {formatElapsed(elapsed)}
            </Typography>
          </Stack>
        </Box>
        {props.url ? (
          <Typography
            variant="caption"
            color="text.secondary"
            sx={{
              wordBreak: "break-all",
              textAlign: "center",
              fontFamily: "ui-monospace, Menlo, monospace",
            }}
          >
            {props.url}
          </Typography>
        ) : null}
        {isGithub ? (
          <Typography variant="caption" color="text.secondary" textAlign="center">
            大仓含完整 zip，网络慢时属正常；进度条到约 90% 后会停住直到服务端返回。
          </Typography>
        ) : null}
      </Stack>
    </Box>
  );
}
