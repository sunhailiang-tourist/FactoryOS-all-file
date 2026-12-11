/**
 * 资料仓库 ·「下载仓库资料」悬浮钮。
 *
 * 作用：右下固定；空仓置灰；点击拉独立 bundle/download zip。
 * 上游：WarehousePage（仅挂载）。
 * 下游：warehouseApi bundle status/download；禁止 priorApi / resource_map。
 */
import { useCallback, useEffect, useState } from "react";
import { Alert, CircularProgress, Fab, Snackbar, Tooltip } from "@mui/material";
import {
  downloadWarehouseBundle,
  fetchWarehouseBundleStatus,
} from "./warehouseApi";
import { isOk } from "../../../platform/apiClient";

type Props = {
  projectId: string;
};

export default function WarehouseDownloadFab({ projectId }: Props) {
  const [hasContent, setHasContent] = useState(false);
  const [probing, setProbing] = useState(true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setProbing(true);
    fetchWarehouseBundleStatus(projectId)
      .then((env) => {
        if (cancelled) return;
        if (isOk(env.code) && env.data?.has_content) {
          setHasContent(true);
        } else {
          setHasContent(false);
        }
      })
      .catch(() => {
        if (!cancelled) setHasContent(false);
      })
      .finally(() => {
        if (!cancelled) setProbing(false);
      });
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  const onDownload = useCallback(async () => {
    if (!hasContent || busy) return;
    setBusy(true);
    setErr(null);
    try {
      const { blob, filename } = await downloadWarehouseBundle(projectId);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "下载失败");
    } finally {
      setBusy(false);
    }
  }, [projectId, hasContent, busy]);

  const disabled = probing || !hasContent || busy;
  const tip = probing
    ? "探测仓库资料…"
    : !hasContent
      ? "暂无仓库资料"
      : busy
        ? "打包中…"
        : "下载仓库资料";

  return (
    <>
      <Tooltip title={tip} placement="left">
        <span
          style={{
            position: "fixed",
            right: 28,
            bottom: 28,
            zIndex: 1200,
          }}
        >
          <Fab
            color="primary"
            variant="extended"
            disabled={disabled}
            onClick={onDownload}
            aria-label="下载仓库资料"
          >
            {busy ? <CircularProgress size={18} color="inherit" sx={{ mr: 1 }} /> : null}
            下载仓库资料
          </Fab>
        </span>
      </Tooltip>
      <Snackbar
        open={Boolean(err)}
        autoHideDuration={6000}
        onClose={() => setErr(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "center" }}
      >
        <Alert severity="error" variant="filled" onClose={() => setErr(null)}>
          {err}
        </Alert>
      </Snackbar>
    </>
  );
}
