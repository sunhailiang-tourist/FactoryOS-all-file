/**
 * GitHub 配置页。
 * 作用：引导获取 PAT、保存工作区 Token；先验查找/爬取共用。
 * 上游：菜单「GitHub 配置」。下游：GET/PUT/DELETE/POST /api/v1/settings/github。
 */
import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Link,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { deleteJson, getJson, postJson, putJson } from "../../../platform/apiClient";

type GithubPublic = {
  configured?: boolean;
  token_masked?: string;
  note?: string;
  updated_at?: string;
  guide?: {
    steps?: string[];
    why?: string;
    override?: string;
  };
};

type ProbeResult = {
  ok?: boolean;
  configured?: boolean;
  token_masked?: string;
  core_remaining?: number;
  core_limit?: number;
  detail?: string;
  error?: string;
};

export default function GithubConfigPage() {
  const [info, setInfo] = useState<GithubPublic | null>(null);
  const [token, setToken] = useState("");
  const [note, setNote] = useState("");
  const [msg, setMsg] = useState("");
  const [probe, setProbe] = useState<ProbeResult | null>(null);
  const [busy, setBusy] = useState(false);

  const reload = async () => {
    const e = await getJson<GithubPublic>("/api/v1/settings/github");
    if (e.code === "ARW_OK" && e.data) {
      setInfo(e.data);
      setNote(e.data.note || "");
    }
  };

  useEffect(() => {
    void reload();
  }, []);

  const save = async () => {
    setBusy(true);
    setMsg("");
    const body: { token?: string; note?: string } = { note };
    if (token.trim()) body.token = token.trim();
    const r = await putJson<GithubPublic>("/api/v1/settings/github", body);
    setBusy(false);
    if (r.code === "ARW_OK" && r.data) {
      setInfo(r.data);
      setToken("");
      setMsg(r.data.configured ? "已保存 GitHub Token" : "已保存（未写入新 Token）");
    } else {
      setMsg(r.message || r.code);
    }
  };

  const clear = async () => {
    if (!window.confirm("确认清空工作区 GitHub Token？")) return;
    setBusy(true);
    setMsg("");
    const r = await deleteJson<GithubPublic>("/api/v1/settings/github");
    setBusy(false);
    if (r.code === "ARW_OK" && r.data) {
      setInfo(r.data);
      setToken("");
      setMsg("已清空 Token");
      setProbe(null);
    } else {
      setMsg(r.message || r.code);
    }
  };

  const runProbe = async () => {
    setBusy(true);
    setMsg("");
    const r = await postJson<ProbeResult>("/api/v1/settings/github/probe", {});
    setBusy(false);
    if (r.code === "ARW_OK" && r.data) {
      setProbe(r.data);
      setMsg(r.data.ok ? r.data.detail || "探测成功" : r.data.detail || r.data.error || "探测失败");
    } else {
      setMsg(r.message || r.code);
    }
  };

  const steps = info?.guide?.steps || [
    "打开 GitHub Token 设置页",
    "生成 Personal access token",
    "粘贴到下方并保存",
    "回先验台重新查找/爬取",
  ];

  return (
    <PageFrame
      title="GitHub 配置"
      subtitle="配置一次，先验资料台「查找资料 / 爬取 GitHub」共用，避免 403 rate limit。"
    >
      <Stack spacing={2} sx={{ maxWidth: 720 }}>
        <Alert severity="info">{info?.guide?.why || "未配置 Token 时匿名额度约 60 次/小时，容易限流。"}</Alert>

        <Typography variant="subtitle1" fontWeight={800}>
          怎么获取 Token
        </Typography>
        <Stack component="ol" sx={{ pl: 2.5, m: 0, gap: 0.75 }}>
          {steps.map((s) => (
            <Typography component="li" key={s} variant="body2">
              {s}
            </Typography>
          ))}
        </Stack>
        <Typography variant="body2">
          直达：
          <Link href="https://github.com/settings/tokens" target="_blank" rel="noreferrer" sx={{ ml: 0.5 }}>
            github.com/settings/tokens
          </Link>
          （classic 勾选 <code>public_repo</code> 即可读公开仓）
        </Typography>

        <Alert severity="warning" variant="outlined">
          {info?.guide?.override ||
            "项目 connect.env 里的 GITHUB_TOKEN 优先于本页；本页是全局默认。"}
        </Alert>

        <Alert severity={info?.configured ? "success" : "warning"}>
          {info?.configured
            ? `已配置 · ${info.token_masked || "****"}${info.updated_at ? ` · 更新于 ${info.updated_at}` : ""}`
            : "尚未配置 Token · 查找/爬取易触发限流"}
        </Alert>

        <TextField
          label="GitHub Personal Access Token"
          type="password"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          fullWidth
          size="small"
          placeholder={info?.configured ? "留空=保留现有 Token；填写=覆盖" : "粘贴 ghp_… 或 github_pat_…"}
          autoComplete="off"
          helperText="不会在界面回显完整 Token；仅存工作区 meta/github_local.json（权限 600）"
        />
        <TextField
          label="备注（可选）"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          fullWidth
          size="small"
          placeholder="例如：个人只读公开仓 Token"
        />

        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
          <Button variant="contained" onClick={() => void save()} disabled={busy}>
            保存
          </Button>
          <Button variant="outlined" onClick={() => void runProbe()} disabled={busy}>
            检测额度
          </Button>
          <Button color="error" variant="outlined" onClick={() => void clear()} disabled={busy || !info?.configured}>
            清空 Token
          </Button>
        </Stack>

        {msg ? (
          <Alert severity={/失败|error|403|限流/i.test(msg) && !/成功|已保存|剩余/.test(msg) ? "error" : "info"}>
            {msg}
          </Alert>
        ) : null}

        {probe?.ok ? (
          <Typography variant="body2" color="text.secondary">
            探测结果：剩余 {probe.core_remaining}/{probe.core_limit}
            {probe.configured ? "（已带 Token）" : "（匿名）"}
          </Typography>
        ) : null}
      </Stack>
    </PageFrame>
  );
}
