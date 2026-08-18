/**
 * 模块：src/apps/web-admin/src/pages/ops-pulse/OpsPulsePage.lazy.tsx
 * 作用：运营脉搏 — 卡点/通知/外呼/警告四卡 + 处理态 + AiCoach
 * 怎么用：router ops.pulse · layoutId=city · /city/pulse
 * 解决：M-02 卡点协同；M-07 建议「先打给谁」；外呼无真网关
 * 上游：useMvpCityCatalog · AiCoach
 * 下游：本地处理态（不污染共享 catalog）
 * 关联：plan Step5 · pages/ops-pulse/contracts/README.md
 */
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import CircularProgress from "@mui/material/CircularProgress";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";
import { useMvpCityCatalog } from "@/api/query/hooks/useMvpCityCatalog";
import { AiCoach } from "@/components/ai-coach";
import type { MvpOpsBucket } from "@/mocks/mvp-city";

type LocalOps = MvpOpsBucket & {
  /** 卡点本地已处理 id（catalog 无 resolved 字段） */
  resolvedBlockerIds: string[];
  /** 警告本地已处置 id */
  disposedAlertIds: string[];
};

/**
 * 功能：从 catalog.ops 深拷贝出可改本地态。
 * 业务含义：处理按钮只改页面副本，避免 MSW 真源串味。
 * 上游：useMvpCityCatalog。
 * 下游：四卡渲染。
 */
function cloneOps(ops: MvpOpsBucket): LocalOps {
  return {
    blockers: ops.blockers.map((b) => ({ ...b })),
    notifications: ops.notifications.map((n) => ({ ...n })),
    outbound: ops.outbound.map((o) => ({ ...o })),
    alerts: ops.alerts.map((a) => ({ ...a })),
    resolvedBlockerIds: [],
    disposedAlertIds: [],
  };
}

/**
 * 功能：运营脉搏页。
 * 业务含义：四卡展示卡点协同；AI 建议先打给谁；处理仅 Mock。
 * 上游：router ops.pulse。
 * 下游：AiCoach onAdopt（演示态无跳转）。
 */
export default function OpsPulsePage() {
  // 业务：列表唯一真源 catalog；处理态仅本地副本
  const { data: catalog, isLoading, isError } = useMvpCityCatalog();
  const [ops, setOps] = useState<LocalOps | null>(null);

  useEffect(() => {
    if (!catalog || ops) return;
    setOps(cloneOps(catalog.ops));
  }, [catalog, ops]);

  if (isLoading || (catalog && !ops)) {
    return (
      <Box display="flex" justifyContent="center" p={4}>
        <CircularProgress aria-label="加载运营脉搏" />
      </Box>
    );
  }

  if (isError || !catalog || !ops) {
    return (
      <Typography color="error" role="alert">
        运营脉搏加载失败
      </Typography>
    );
  }

  const script = catalog.aiScripts.find((s) => s.nodeId === "ops-pulse");
  const roleLabel = (roleId: string) =>
    catalog.roles.find((r) => r.id === roleId)?.label ?? roleId;

  const resolveBlocker = (id: string) => {
    setOps((prev) =>
      prev
        ? {
            ...prev,
            resolvedBlockerIds: [...new Set([...prev.resolvedBlockerIds, id])],
          }
        : prev,
    );
  };

  const handleNotify = (id: string) => {
    setOps((prev) =>
      prev
        ? {
            ...prev,
            notifications: prev.notifications.map((n) =>
              n.id === id ? { ...n, handled: true } : n,
            ),
          }
        : prev,
    );
  };

  const recordOutbound = (id: string) => {
    setOps((prev) =>
      prev
        ? {
            ...prev,
            outbound: prev.outbound.map((o) =>
              o.id === id ? { ...o, status: "done" as const } : o,
            ),
          }
        : prev,
    );
  };

  const disposeAlert = (id: string) => {
    setOps((prev) =>
      prev
        ? {
            ...prev,
            disposedAlertIds: [...new Set([...prev.disposedAlertIds, id])],
          }
        : prev,
    );
  };

  return (
    <Stack spacing={2}>
      <Typography variant="h5">运营脉搏</Typography>

      {script ? (
        <AiCoach
          nodeId="ops-pulse"
          narration={script.narration}
          suggestion={script.suggestion}
        />
      ) : null}

      <Box
        display="grid"
        gap={2}
        gridTemplateColumns={{ xs: "1fr", md: "1fr 1fr" }}
      >
        <Box component="section" role="region" aria-label="卡点" p={2} border={1} borderColor="divider" borderRadius={1}>
          <Typography variant="subtitle1" gutterBottom>
            卡点
          </Typography>
          {ops.blockers.map((blk) => {
            const done = ops.resolvedBlockerIds.includes(blk.id);
            return (
              <Box
                key={blk.id}
                component="article"
                role="article"
                aria-label={blk.node}
                sx={{ mb: 1.5 }}
              >
                <Typography variant="body2" fontWeight={600}>
                  {blk.node}
                </Typography>
                <Typography variant="body2">{blk.reason}</Typography>
                <Typography variant="body2" color="text.secondary">
                  {roleLabel(blk.ownerRole)}
                </Typography>
                {done ? (
                  <Typography variant="body2" color="success.main">
                    已处理
                  </Typography>
                ) : (
                  <Button size="small" onClick={() => resolveBlocker(blk.id)}>
                    处理
                  </Button>
                )}
              </Box>
            );
          })}
        </Box>

        <Box component="section" role="region" aria-label="通知" p={2} border={1} borderColor="divider" borderRadius={1}>
          <Typography variant="subtitle1" gutterBottom>
            通知
          </Typography>
          {ops.notifications.map((ntf) => (
            <Box key={ntf.id} component="article" role="article" aria-label={ntf.channel} sx={{ mb: 1.5 }}>
              <Typography variant="body2" fontWeight={600}>
                {ntf.channel}
              </Typography>
              <Typography variant="body2">{ntf.summary}</Typography>
              {ntf.handled ? (
                <Typography variant="body2" color="success.main">
                  已读
                </Typography>
              ) : (
                <Button size="small" onClick={() => handleNotify(ntf.id)}>
                  处理
                </Button>
              )}
            </Box>
          ))}
        </Box>

        <Box component="section" role="region" aria-label="外呼" p={2} border={1} borderColor="divider" borderRadius={1}>
          <Typography variant="subtitle1" gutterBottom>
            外呼
          </Typography>
          {ops.outbound.map((out) => (
            <Box
              key={out.id}
              component="article"
              role="article"
              aria-label={out.target}
              sx={{ mb: 1.5 }}
            >
              <Typography variant="body2" fontWeight={600}>
                {out.target}
              </Typography>
              <Typography variant="body2">{out.reason}</Typography>
              <Typography variant="body2" color="text.secondary">
                {out.status === "done" ? "已呼" : "待呼"}
              </Typography>
              {out.status !== "done" ? (
                <Button size="small" onClick={() => recordOutbound(out.id)}>
                  记录
                </Button>
              ) : null}
            </Box>
          ))}
        </Box>

        <Box component="section" role="region" aria-label="警告" p={2} border={1} borderColor="divider" borderRadius={1}>
          <Typography variant="subtitle1" gutterBottom>
            警告
          </Typography>
          {ops.alerts.map((alt) => {
            const done = ops.disposedAlertIds.includes(alt.id);
            return (
              <Box
                key={alt.id}
                component="article"
                role="article"
                aria-label={alt.source}
                sx={{ mb: 1.5 }}
              >
                <Typography variant="body2" fontWeight={600}>
                  {alt.source}
                </Typography>
                <Typography variant="body2">{alt.summary}</Typography>
                {done ? (
                  <Typography variant="body2" color="success.main">
                    已处置
                  </Typography>
                ) : (
                  <Button size="small" onClick={() => disposeAlert(alt.id)}>
                    处置
                  </Button>
                )}
              </Box>
            );
          })}
        </Box>
      </Box>
    </Stack>
  );
}
