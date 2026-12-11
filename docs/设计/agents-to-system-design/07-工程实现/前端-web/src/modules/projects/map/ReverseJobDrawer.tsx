/**
 * 逆向工作抽屉壳：点「逆向」从右侧推出；人确区委托 ReverseHitlPanel。
 * 左缘可拖动改宽度。类型从 reverseJobModel 再导出，兼容既有 import。
 */
import { useState, type MouseEvent as ReactMouseEvent } from "react";
import {
  Alert,
  Box,
  Button,
  CircularProgress,
  Stack,
  Typography,
} from "@mui/material";
import ReverseHitlPanel from "./ReverseHitlPanel";
import type { ReverseJobUpdatePatch, ReverseJobView } from "./reverseJobModel";

export type {
  ReverseAdjudication,
  ReverseGoldVerify,
  ReverseJobUpdatePatch,
  ReverseJobView,
  ReverseLiveVerify,
  ReverseProgressStep,
} from "./reverseJobModel";

export default function ReverseJobDrawer(props: {
  open: boolean;
  view: ReverseJobView;
  onClose: () => void;
  onJobUpdated?: (patch: ReverseJobUpdatePatch) => void;
}) {
  const [width, setWidth] = useState(420);
  const [dragging, setDragging] = useState(false);
  const shown = props.open ? width : 0;

  const onResizeStart = (event: ReactMouseEvent) => {
    event.preventDefault();
    const startX = event.clientX;
    const startW = width;
    setDragging(true);
    const move = (ev: globalThis.MouseEvent) => {
      const max = Math.max(360, window.innerWidth - 360);
      const next = startW + (startX - ev.clientX);
      setWidth(Math.min(max, Math.max(320, next)));
    };
    const up = () => {
      setDragging(false);
      window.removeEventListener("mousemove", move);
      window.removeEventListener("mouseup", up);
    };
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", up);
  };

  return (
    <>
      <Box
        sx={{
          width: shown,
          flexShrink: 0,
          transition: dragging ? "none" : "width 220ms ease",
        }}
      />
      <Box
        sx={{
          position: "fixed",
          top: 64,
          right: 0,
          height: "calc(100vh - 64px)",
          width: shown,
          transition: dragging ? "none" : "width 220ms ease",
          overflow: "hidden",
          bgcolor: "background.paper",
          borderLeft: props.open ? "1px solid" : "none",
          borderColor: "divider",
          boxShadow: props.open ? "-8px 0 24px rgba(0,0,0,0.08)" : "none",
          zIndex: (t) => t.zIndex.drawer,
          boxSizing: "border-box",
        }}
      >
        {props.open ? (
          <Box sx={{ height: "100%", display: "flex", minWidth: 320 }}>
            <Box
              onMouseDown={onResizeStart}
              title="拖动调整宽度"
              sx={{
                width: 12,
                cursor: "ew-resize",
                flexShrink: 0,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                bgcolor: dragging ? "action.selected" : "transparent",
                "&:hover": { bgcolor: "action.hover" },
              }}
            >
              <Box sx={{ width: 2, height: 36, borderRadius: 1, bgcolor: "text.disabled" }} />
            </Box>
            <Stack spacing={2} sx={{ flex: 1, minWidth: 0, p: 2.5, overflow: "auto" }}>
              <Stack direction="row" alignItems="center" justifyContent="space-between">
                <Typography variant="h6" fontWeight={800}>
                  逆向
                </Typography>
                <Button size="small" onClick={props.onClose} disabled={props.view.loading}>
                  收起
                </Button>
              </Stack>
              <Typography variant="body2" color="text.secondary">
                {props.view.nodeName}
                {props.view.verb ? ` · ${props.view.verb}` : ""}
              </Typography>
              {props.view.loading || props.view.status === "running" ? (
                <Stack spacing={1.25}>
                  <Stack direction="row" spacing={1.5} alignItems="center">
                    <CircularProgress size={22} />
                    <Typography fontWeight={600}>
                      {props.view.progressMessage || "正在按节点推进逆向…"}
                    </Typography>
                  </Stack>
                  {props.view.progress.length ? (
                    <Stack spacing={0.75} sx={{ pl: 0.5 }}>
                      {props.view.progress.map((s) => {
                        const done = s.status === "done";
                        const run = s.status === "running";
                        const skipped = s.status === "skipped";
                        return (
                          <Stack key={s.id} direction="row" spacing={1} alignItems="center">
                            <Box
                              sx={{
                                width: 8,
                                height: 8,
                                borderRadius: "50%",
                                bgcolor: done
                                  ? "success.main"
                                  : run
                                    ? "primary.main"
                                    : skipped
                                      ? "warning.main"
                                      : "action.disabled",
                                flexShrink: 0,
                              }}
                            />
                            <Typography
                              variant="body2"
                              color={run ? "text.primary" : skipped ? "warning.dark" : "text.secondary"}
                              fontWeight={run ? 700 : 400}
                            >
                              {s.label}
                              {run ? " …" : done ? " ✓" : skipped ? " （未执行）" : ""}
                            </Typography>
                          </Stack>
                        );
                      })}
                    </Stack>
                  ) : null}
                </Stack>
              ) : null}
              {props.view.error ? <Alert severity="error">{props.view.error}</Alert> : null}
              <ReverseHitlPanel view={props.view} onJobUpdated={props.onJobUpdated} />
            </Stack>
          </Box>
        ) : null}
      </Box>
    </>
  );
}
