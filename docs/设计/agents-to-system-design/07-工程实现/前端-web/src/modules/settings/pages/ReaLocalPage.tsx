/**
 * 本地 REA 配置页。
 * 作用：打开即自动发现并回填 rea/Chrome/CDP；没有 rea 则提示安装命令。
 * 业务关联：逆向无录包时受控取证。
 * 上游：菜单「本地 REA」。下游：GET/PUT/POST /api/v1/settings/rea。
 */
import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  FormControlLabel,
  Stack,
  Switch,
  TextField,
  Typography,
} from "@mui/material";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson, putJson } from "../../../platform/apiClient";

type ReaLocal = {
  rea_bin: string;
  chrome_executable: string;
  cdp_endpoint: string;
  scenario_enabled: boolean;
  prefer_connect: boolean;
  user_selector: string;
  password_selector: string;
  login_button_selector: string;
  discover_notes?: string[];
  install_hint?: string;
  cdp_reachable?: boolean;
};

type ProbeResult = {
  ok: boolean;
  rea_bin: string;
  version: string;
  notes: string[];
  config?: ReaLocal;
  install_hint?: string;
};

const empty: ReaLocal = {
  rea_bin: "",
  chrome_executable: "",
  cdp_endpoint: "",
  scenario_enabled: true,
  prefer_connect: true,
  user_selector: "",
  password_selector: "",
  login_button_selector: "",
};

export default function ReaLocalPage() {
  const [cfg, setCfg] = useState<ReaLocal>(empty);
  const [msg, setMsg] = useState("");
  const [probe, setProbe] = useState<ProbeResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [notes, setNotes] = useState<string[]>([]);

  useEffect(() => {
    setBusy(true);
    getJson<ReaLocal>("/api/v1/settings/rea").then((e) => {
      setBusy(false);
      if (e.code === "ARW_OK" && e.data) {
        setCfg({ ...empty, ...e.data });
        setNotes(e.data.discover_notes || []);
        if (e.data.install_hint) {
          setMsg(e.data.install_hint);
        } else if ((e.data.discover_notes || []).length) {
          setMsg("已自动识别并填入本机路径，可直接点「检测」或回去点逆向");
        }
      }
    });
  }, []);

  const save = async () => {
    setBusy(true);
    setMsg("");
    const r = await putJson<ReaLocal>("/api/v1/settings/rea", cfg);
    setBusy(false);
    if (r.code === "ARW_OK" && r.data) {
      setCfg({ ...empty, ...r.data });
      setMsg("已保存");
    } else {
      setMsg(r.message || r.code);
    }
  };

  const runProbe = async () => {
    setBusy(true);
    setMsg("");
    const r = await postJson<ProbeResult>("/api/v1/settings/rea/probe", {});
    setBusy(false);
    if (r.code === "ARW_OK" && r.data) {
      setProbe(r.data);
      if (r.data.config) setCfg({ ...empty, ...r.data.config });
      setNotes(r.data.notes || []);
      if (r.data.ok) {
        setMsg(r.data.version ? `检测通过 · ${r.data.version}` : "检测通过，可回去点逆向");
      } else {
        setMsg(r.data.install_hint || "检测未通过，见下方说明");
      }
    } else {
      setMsg(r.message || r.code);
    }
  };

  return (
    <PageFrame
      title="本地 REA"
      subtitle="打开本页会自动识别本机 rea / Chrome / CDP 并填入。没有 rea 会给出安装命令；配好后直接回去点逆向即可。"
    >
      <Stack spacing={2} sx={{ maxWidth: 720 }}>
        <Alert severity="info">
          不用手抄路径：能识别就自动填。开单优先 CDP（调试 Chrome 9222）；没有常驻 rea 时会用 npx
          拉起 rea-agents。
        </Alert>
        {cfg.install_hint ? <Alert severity="warning">{cfg.install_hint}</Alert> : null}
        <TextField
          label="rea 可执行文件路径（自动填）"
          value={cfg.rea_bin}
          onChange={(e) => setCfg({ ...cfg, rea_bin: e.target.value })}
          fullWidth
          size="small"
          placeholder="自动发现 / npx shim"
        />
        <TextField
          label="Chrome 可执行路径（自动填）"
          value={cfg.chrome_executable}
          onChange={(e) => setCfg({ ...cfg, chrome_executable: e.target.value })}
          fullWidth
          size="small"
        />
        <TextField
          label="CDP 端点（自动填）"
          value={cfg.cdp_endpoint}
          onChange={(e) => setCfg({ ...cfg, cdp_endpoint: e.target.value })}
          fullWidth
          size="small"
          placeholder="http://127.0.0.1:9222"
          helperText={
            cfg.cdp_reachable
              ? "CDP 当前可达"
              : "当前未连上：启动 Chrome 时加 --remote-debugging-port=9222"
          }
        />
        <FormControlLabel
          control={
            <Switch
              checked={cfg.scenario_enabled}
              onChange={(_, v) => setCfg({ ...cfg, scenario_enabled: v })}
            />
          }
          label="允许受控取证"
        />
        <FormControlLabel
          control={
            <Switch
              checked={cfg.prefer_connect}
              onChange={(_, v) => setCfg({ ...cfg, prefer_connect: v })}
            />
          }
          label="优先连接已有 CDP（推荐）"
        />
        <Typography variant="subtitle2">登录选择器（目标系统版本变了可改）</Typography>
        <TextField
          label="用户名"
          value={cfg.user_selector}
          onChange={(e) => setCfg({ ...cfg, user_selector: e.target.value })}
          fullWidth
          size="small"
        />
        <TextField
          label="密码"
          value={cfg.password_selector}
          onChange={(e) => setCfg({ ...cfg, password_selector: e.target.value })}
          fullWidth
          size="small"
        />
        <TextField
          label="登录按钮"
          value={cfg.login_button_selector}
          onChange={(e) => setCfg({ ...cfg, login_button_selector: e.target.value })}
          fullWidth
          size="small"
        />
        <Stack direction="row" spacing={1}>
          <Button variant="contained" onClick={save} disabled={busy}>
            保存
          </Button>
          <Button variant="outlined" onClick={runProbe} disabled={busy}>
            重新识别并检测
          </Button>
        </Stack>
        {msg ? (
          <Alert severity={probe && !probe.ok ? "warning" : "success"}>{msg}</Alert>
        ) : null}
        {notes.length ? (
          <Stack spacing={0.5}>
            {notes.map((n) => (
              <Typography key={n} variant="body2" color="text.secondary">
                · {n}
              </Typography>
            ))}
          </Stack>
        ) : null}
      </Stack>
    </PageFrame>
  );
}
