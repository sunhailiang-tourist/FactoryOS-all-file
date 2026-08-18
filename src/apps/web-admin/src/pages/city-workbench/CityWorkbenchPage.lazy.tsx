/**
 * 模块：src/apps/web-admin/src/pages/city-workbench/CityWorkbenchPage.lazy.tsx
 * 作用：职能工作台 — 按钮 / 聊天 / 多模态三模式 + AiCoach
 * 怎么用：router city.workbench · layoutId=city · /city/workbench
 * 解决：M-03/M-04/M-05 同链三入口；聊天为规则回复非真 LLM
 * 上游：useMvpCityCatalog · mvp-session · AiCoach
 * 下游：本地执行记录
 * 关联：plan Step7 · pages/city-workbench/contracts/README.md
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Tab from "@mui/material/Tab";
import Tabs from "@mui/material/Tabs";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMemo, useState } from "react";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { AiCoach } from "@/components/ai-coach";
import type { MvpBusinessChain } from "@/mocks/mvp-city";
import { useMvpSessionStore } from "@/store/modules/mvp-session/mvp-session.store";

type Mode = "button" | "chat" | "multi";

/**
 * 功能：职能工作台页。
 * 业务含义：按当前角色展示主链；三模式均可确认执行并写本地记录。
 * 上游：router city.workbench。
 * 下游：AiCoach（演示态）。
 */
export default function CityWorkbenchPage() {
  // 业务：链标题/步骤仅来自 catalog.chains；按 session.role 切片
  const role = useMvpSessionStore((s) => s.role);
  const { data: catalog, isLoading, isError } = useMvpCityCatalog();
  const [mode, setMode] = useState<Mode>("button");
  const [executedTitle, setExecutedTitle] = useState<string | null>(null);
  const [chatInput, setChatInput] = useState("");
  const [chatBubble, setChatBubble] = useState<string | null>(null);
  const [pendingChain, setPendingChain] = useState<MvpBusinessChain | null>(null);
  const [voiceResult, setVoiceResult] = useState<MvpBusinessChain | null>(null);

  const chains = useMemo(() => {
    if (!catalog) return [];
    return catalog.chains.filter((c) => c.roleId === role);
  }, [catalog, role]);

  const primary = chains[0];

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress aria-label="加载工作台" />
      </Box>
    );
  }

  if (isError || !catalog) {
    return (
      <Typography color="error" role="alert">
        工作台目录加载失败
      </Typography>
    );
  }

  const script = catalog.aiScripts.find((s) => s.nodeId === "workbench");

  const markExecuted = (chain: MvpBusinessChain) => {
    setExecutedTitle(chain.title);
    setPendingChain(null);
    setVoiceResult(null);
  };

  const onSendChat = () => {
    if (!primary) return;
    const matched =
      chains.find((c) => chatInput.includes(c.title)) ??
      (chatInput.trim() ? primary : null);
    if (!matched) return;
    setChatBubble(matched.title);
    setPendingChain(matched);
  };

  return (
    <Stack spacing={2}>
      <Typography variant="h5">职能工作台</Typography>

      {script ? (
        <AiCoach
          nodeId="workbench"
          narration={script.narration}
          suggestion={script.suggestion}
        />
      ) : null}

      <Tabs
        value={mode}
        onChange={(_, v: Mode) => setMode(v)}
        aria-label="工作台模式"
      >
        <Tab label="按钮" value="button" />
        <Tab label="聊天" value="chat" />
        <Tab label="多模态" value="multi" />
      </Tabs>

      {mode === "button" && primary ? (
        <Stack spacing={1.5}>
          <Typography variant="subtitle1">{primary.title}</Typography>
          <Box component="ol" role="list" aria-label="步骤" sx={{ m: 0, pl: 3 }}>
            {primary.steps.map((step) => (
              <Typography key={step} component="li" variant="body2">
                {step}
              </Typography>
            ))}
          </Box>
          <Button
            variant="contained"
            onClick={() => markExecuted(primary)}
          >
            {primary.primaryAction}
          </Button>
        </Stack>
      ) : null}

      {mode === "chat" ? (
        <Stack spacing={1.5}>
          <TextField
            label="输入意图"
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            fullWidth
            size="small"
            inputProps={{ "aria-label": "输入" }}
          />
          <Button variant="contained" onClick={onSendChat}>
            发送
          </Button>
          {chatBubble ? (
            <Typography variant="body2" data-testid="chat-bubble">
              {chatBubble}
            </Typography>
          ) : null}
          {pendingChain ? (
            <Box
              component="section"
              role="region"
              aria-label="确认卡"
              p={2}
              border={1}
              borderColor="divider"
              borderRadius={1}
            >
              <Typography variant="body2">确认执行：{pendingChain.title}</Typography>
              <Button
                size="small"
                variant="contained"
                sx={{ mt: 1 }}
                onClick={() => markExecuted(pendingChain)}
              >
                执行
              </Button>
            </Box>
          ) : null}
        </Stack>
      ) : null}

      {mode === "multi" && primary ? (
        <Stack spacing={1.5}>
          <Box display="flex" gap={1} flexWrap="wrap">
            <Button
              variant="outlined"
              onClick={() => setVoiceResult(primary)}
            >
              语音
            </Button>
            <Button variant="outlined">扫码</Button>
            <Button variant="outlined">拍照</Button>
          </Box>
          {voiceResult ? (
            <Box
              component="section"
              role="region"
              aria-label="识别结果"
              p={2}
              border={1}
              borderColor="divider"
              borderRadius={1}
            >
              <Typography variant="body2">识别结果：{voiceResult.title}</Typography>
              <Button
                size="small"
                variant="contained"
                sx={{ mt: 1 }}
                onClick={() => markExecuted(voiceResult)}
              >
                确认
              </Button>
            </Box>
          ) : null}
        </Stack>
      ) : null}

      {executedTitle ? (
        <Typography variant="body2" color="success.main">
          已执行
        </Typography>
      ) : null}
    </Stack>
  );
}
