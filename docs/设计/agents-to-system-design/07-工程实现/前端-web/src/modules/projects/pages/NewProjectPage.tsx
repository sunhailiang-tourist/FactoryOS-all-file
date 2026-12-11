/**
 * 新建项目：Web + SQL 双凭证与探测。
 * 默认值从 API `/api/v1/meta/connection-defaults`（资料根 .env）拉取。
 */
import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  CircularProgress,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson } from "../../../platform/apiClient";

type Probe = {
  reachable?: boolean;
  credentials_present?: boolean;
  http_status?: number;
  latency_ms?: number;
  error?: string;
  detail?: string;
  mode?: string;
};

type Defaults = {
  name?: string;
  system_label?: string;
  web_url?: string;
  web_user?: string;
  web_password?: string;
  sql_host?: string;
  sql_port?: number;
  sql_user?: string;
  sql_password?: string;
  sql_database?: string;
};

function explainWeb(p?: Probe): string {
  if (!p) return "Web：无结果";
  if (p.reachable && p.credentials_present) {
    const hint =
      p.http_status && p.http_status >= 400
        ? `（HTTP ${p.http_status}：主机可达，会话登录留给后续）`
        : "";
    return `Web：绿 ${hint}`.trim();
  }
  if (!p.reachable) return `Web：红 — ${p.error || "不可达"}`;
  return "Web：红 — 请填写用户/密码";
}

function explainSql(p?: Probe): string {
  if (!p) return "SQL：无结果";
  if (p.reachable) return `SQL：绿（${p.mode || "live"} · ${p.latency_ms ?? "?"}ms）`;
  const detail = (p.detail || p.error || "").slice(0, 180);
  if (/Operation not permitted|20009|unavailable/i.test(detail)) {
    return `SQL：红 — 连不上库（网络/端口/防火墙）。确认 Host:Port 与本机可出网后重试。细节：${detail}`;
  }
  return `SQL：红 — ${detail || "未知错误"}`;
}

export default function NewProjectPage() {
  const nav = useNavigate();
  const [name, setName] = useState("");
  const [systemLabel, setSystemLabel] = useState("");
  const [webUrl, setWebUrl] = useState("");
  const [webUser, setWebUser] = useState("");
  const [webPassword, setWebPassword] = useState("");
  const [sqlHost, setSqlHost] = useState("");
  const [sqlPort, setSqlPort] = useState("1433");
  const [sqlUser, setSqlUser] = useState("");
  const [sqlPassword, setSqlPassword] = useState("");
  const [sqlDb, setSqlDb] = useState("");
  const [msg, setMsg] = useState("请填写项目与连接信息；若服务端有 connection-defaults 将自动带入。");
  const [severity, setSeverity] = useState<"info" | "success" | "warning" | "error">("info");
  const [skipLive, setSkipLive] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    void getJson<Defaults>("/api/v1/meta/connection-defaults").then((r) => {
      if (r.code !== "ARW_OK" || !r.data) return;
      const d = r.data;
      // 仅当 .env / 服务端有值才带入（平台不内置厂商试金石）
      if (d.name) setName(d.name);
      if (d.system_label) setSystemLabel(d.system_label);
      if (d.web_url) setWebUrl(d.web_url);
      if (d.web_user) setWebUser(d.web_user);
      if (d.web_password) setWebPassword(d.web_password);
      if (d.sql_host) setSqlHost(d.sql_host);
      if (d.sql_port) setSqlPort(String(d.sql_port));
      if (d.sql_user) setSqlUser(d.sql_user);
      if (d.sql_password) setSqlPassword(d.sql_password);
      if (d.sql_database) setSqlDb(d.sql_database);
      const filled = Boolean(
        d.name || d.system_label || d.web_url || d.sql_host || d.sql_database
      );
      if (filled) {
        setSeverity("success");
        setMsg("已从本地 connection-defaults（.env）带入连接信息，可改。");
      }
    });
  }, []);

  return (
    <PageFrame title="新建项目" subtitle="填写 Web 与 SQL 凭证；双通道探测都绿后才可梳理功能地图。">
      <Stack spacing={2} sx={{ maxWidth: 520 }}>
        <TextField
          label="项目名称"
          value={name}
          onChange={(e) => {
            const next = e.target.value;
            setName(next);
            // 未手改过标签时，跟着项目名走，避免空标签直接撞校验
            setSystemLabel((prev) => (prev.trim() === "" || prev === name ? next : prev));
          }}
          fullWidth
          helperText="列表里显示的名字；可与系统标签相同。"
        />
        <TextField
          label="系统标签（工作区目录名）"
          value={systemLabel}
          onChange={(e) => setSystemLabel(e.target.value)}
          fullWidth
          required
          helperText="决定磁盘路径：项目组/{系统标签}/（先验资料、系统规则文档、连接配置都挂这里）。通常填真实产品名，如「金蝶云星空」；改名会影响已有目录对应关系，创建后慎改。"
        />
        <Typography variant="subtitle2">Web 目标</Typography>
        <TextField label="URL" value={webUrl} onChange={(e) => setWebUrl(e.target.value)} fullWidth />
        <TextField label="用户" value={webUser} onChange={(e) => setWebUser(e.target.value)} fullWidth />
        <TextField
          label="密码"
          type="password"
          value={webPassword}
          onChange={(e) => setWebPassword(e.target.value)}
          fullWidth
          autoComplete="off"
        />
        <Typography variant="subtitle2">SQL 只读库</Typography>
        <TextField label="Host" value={sqlHost} onChange={(e) => setSqlHost(e.target.value)} fullWidth />
        <TextField label="Port" value={sqlPort} onChange={(e) => setSqlPort(e.target.value)} fullWidth />
        <TextField label="用户" value={sqlUser} onChange={(e) => setSqlUser(e.target.value)} fullWidth />
        <TextField
          label="密码"
          type="password"
          value={sqlPassword}
          onChange={(e) => setSqlPassword(e.target.value)}
          fullWidth
          autoComplete="off"
        />
        <TextField label="Database" value={sqlDb} onChange={(e) => setSqlDb(e.target.value)} fullWidth />
        <Button variant="outlined" disabled={submitting} onClick={() => setSkipLive((v) => !v)}>
          SQL 离线自检：{skipLive ? "开（不连真库）" : "关（真连）"}
        </Button>
        <Button
          variant="contained"
          disabled={submitting}
          startIcon={submitting ? <CircularProgress size={18} color="inherit" /> : undefined}
          onClick={async () => {
            setSubmitting(true);
            setSeverity("info");
            setMsg(
              skipLive
                ? "正在离线校验并创建…"
                : "正在连接 Web 与 SQL 并双通道探测，请稍候…",
            );
            try {
              const label = (systemLabel || name || "").trim();
              if (!name.trim()) {
                setSeverity("error");
                setMsg("请填写项目名称。");
                return;
              }
              if (!label) {
                setSeverity("error");
                setMsg(
                  "请填写系统标签。它是工作区目录名（项目组/{标签}/），先验资料与规则文档都按它落盘；可与项目名称相同。",
                );
                return;
              }
              if (label !== systemLabel) setSystemLabel(label);
              const r = await postJson<{
                id: string;
                probe_ok: boolean;
                web_probe?: Probe;
                sql_probe?: Probe;
              }>("/api/v1/projects", {
                name: name.trim(),
                system_label: label,
                web_url: webUrl,
                web_user: webUser,
                web_password: webPassword,
                sql_host: sqlHost,
                sql_port: Number(sqlPort) || 1433,
                sql_user: sqlUser,
                sql_password: sqlPassword,
                sql_database: sqlDb,
                skip_live_sql: skipLive,
              });
              if (r.code !== "ARW_OK") {
                const fail = (r.data || {}) as { web_probe?: Probe; sql_probe?: Probe };
                setSeverity("error");
                setMsg(
                  [
                    `创建失败：${r.code}`,
                    r.message || "未知错误",
                    "（未创建项目，不会污染列表）",
                    explainWeb(fail.web_probe),
                    explainSql(fail.sql_probe),
                  ]
                    .filter(Boolean)
                    .join("\n"),
                );
                return;
              }
              setSeverity("success");
              // 探测只证明连通；按锁定流水线先进先验资料台，再进功能地图（可跳过）。
              setMsg("双通道探测通过，正在进入先验资料台…");
              nav(`/projects/${r.data.id}/prior?from=create`);
            } catch (err) {
              const detail = err instanceof Error ? err.message : String(err);
              setSeverity("error");
              setMsg(
                [
                  "创建失败：网络或服务异常",
                  detail,
                  "请确认 API（:8787）已启动，且本机可访问目标 Web/SQL。",
                ].join("\n"),
              );
            } finally {
              setSubmitting(false);
            }
          }}
        >
          {submitting ? "连接探测中…" : "探测并创建"}
        </Button>
        {msg ? (
          <Alert severity={severity} sx={{ whiteSpace: "pre-line" }}>
            {msg}
          </Alert>
        ) : null}
      </Stack>
    </PageFrame>
  );
}
