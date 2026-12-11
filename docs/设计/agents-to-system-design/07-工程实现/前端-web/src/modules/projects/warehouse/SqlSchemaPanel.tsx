/**
 * 资料仓库 · 完整sql结构面板（独立导出能力）。
 *
 * 作用：空则「导出全库表结构」；有则结构→点击→预览。全屏 loading 仅本面板。
 * 上游：SqlHubPanel。
 * 下游：warehouseApi sql-schema*；禁止 discover / L1 / prior。
 */
import { useCallback, useEffect, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  List,
  ListItemButton,
  ListItemText,
  Modal,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import {
  exportWarehouseSqlSchema,
  fetchWarehouseSqlSchema,
  fetchWarehouseSqlSchemaFile,
} from "./warehouseApi";

type SchemaItem = { name: string; bytes?: number; previewable?: boolean };

export default function SqlSchemaPanel(props: { projectId: string }) {
  const { projectId } = props;
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [err, setErr] = useState("");
  const [info, setInfo] = useState("");
  const [empty, setEmpty] = useState(true);
  const [ceiling, setCeiling] = useState("");
  const [dirLabel, setDirLabel] = useState("完整sql库表结构");
  const [items, setItems] = useState<SchemaItem[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [body, setBody] = useState("");
  const [bodyHint, setBodyHint] = useState("");
  const [bodyLoading, setBodyLoading] = useState(false);

  const loadCatalog = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setErr("");
    try {
      const r = await fetchWarehouseSqlSchema(projectId);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        setItems([]);
        setEmpty(true);
        return;
      }
      setEmpty(Boolean(r.data.empty));
      setItems(r.data.items || []);
      setCeiling(r.data.ceiling || "");
      setDirLabel(r.data.dir || "完整sql库表结构");
      setSelected(null);
      setBody("");
      setBodyHint("");
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  const runExport = async () => {
    if (!projectId || exporting) return;
    setExporting(true);
    setErr("");
    setInfo("");
    try {
      const r = await exportWarehouseSqlSchema(projectId);
      if (r.code !== "ARW_OK" || !r.data?.ok) {
        setErr(`${r.code}: ${r.message}`);
        return;
      }
      const d = r.data;
      setInfo(
        `导出完成：表 ${d.table_count ?? "?"} · 列 ${d.column_count ?? "?"} · 约束行 ${d.constraint_row_count ?? 0}`,
      );
      await loadCatalog();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setExporting(false);
    }
  };

  const openFile = async (name: string) => {
    setSelected(name);
    setBodyLoading(true);
    setErr("");
    setBody("");
    setBodyHint("");
    try {
      const r = await fetchWarehouseSqlSchemaFile(projectId, name);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        return;
      }
      if (!r.data.previewable) {
        setBodyHint(r.data.detail || "不可预览");
        return;
      }
      setBody(r.data.body || "");
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBodyLoading(false);
    }
  };

  const closePreview = () => {
    setSelected(null);
    setBody("");
    setBodyHint("");
  };

  const showPreview = Boolean(selected);

  return (
    <Box>
      <Modal open={exporting} disableEscapeKeyDown>
        <Box
          sx={{
            position: "fixed",
            inset: 0,
            bgcolor: "rgba(18, 24, 38, 0.72)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            pointerEvents: "all",
            userSelect: "none",
          }}
          onClick={(e) => e.stopPropagation()}
        >
          <Paper sx={{ p: 4, maxWidth: 420, textAlign: "center", borderRadius: 3 }}>
            <CircularProgress sx={{ mb: 2 }} />
            <Typography variant="h6" fontWeight={800} gutterBottom>
              正在导出全库表结构
            </Typography>
            <Typography variant="body2" color="text.secondary">
              只读 INFORMATION_SCHEMA，不导出行数据。全屏已锁定，完成后自动解开。
            </Typography>
          </Paper>
        </Box>
      </Modal>

      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5, flexWrap: "wrap" }}>
        <Typography variant="subtitle1" fontWeight={800}>
          完整sql结构
        </Typography>
        <Chip size="small" color="info" label="独立导出 · 无行数据" />
        <Chip size="small" variant="outlined" label={dirLabel} />
        <Chip size="small" label={empty ? "空" : `${items.length} 文件`} />
        <Button size="small" variant="outlined" onClick={() => void loadCatalog()} disabled={loading || exporting}>
          刷新
        </Button>
        {!empty ? (
          <Button
            size="small"
            variant="contained"
            onClick={() => void runExport()}
            disabled={exporting || loading}
          >
            重新导出
          </Button>
        ) : null}
        {loading ? <CircularProgress size={18} /> : null}
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        {ceiling || "上限：仅整库结构元数据 · 无业务行数据 · 与菜单抓取分槽"}
      </Typography>

      {err ? (
        <Alert severity="error" sx={{ mb: 1.5 }}>
          {err}
        </Alert>
      ) : null}
      {info ? (
        <Alert severity="success" sx={{ mb: 1.5 }} onClose={() => setInfo("")}>
          {info}
        </Alert>
      ) : null}

      {empty && !loading ? (
        <Paper variant="outlined" sx={{ p: 4, textAlign: "center" }}>
          <Typography variant="body1" sx={{ mb: 2 }}>
            尚未导出完整库表结构。将写入项目目录「{dirLabel}/」（仅结构、无行数据）。
          </Typography>
          <Button variant="contained" size="large" onClick={() => void runExport()} disabled={exporting}>
            导出全库表结构
          </Button>
        </Paper>
      ) : (
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: showPreview
              ? { xs: "1fr", md: "minmax(240px, 36%) minmax(0, 1fr)" }
              : "1fr",
            gap: 2,
            minHeight: 320,
          }}
        >
          <Paper variant="outlined" sx={{ maxHeight: 480, overflow: "auto" }}>
            <List disablePadding>
              {items.map((it, i) => (
                <ListItemButton
                  key={it.name}
                  selected={selected === it.name}
                  onClick={() => void openFile(it.name)}
                  divider={i < items.length - 1}
                  sx={{ py: 1.5, px: 2 }}
                >
                  <ListItemText
                    primary={it.name}
                    secondary={it.bytes != null ? `${it.bytes} bytes` : undefined}
                    primaryTypographyProps={{ fontWeight: 700, noWrap: true }}
                  />
                </ListItemButton>
              ))}
            </List>
          </Paper>

          {showPreview && selected ? (
            <Paper
              variant="outlined"
              sx={{
                p: 2,
                display: "flex",
                flexDirection: "column",
                minHeight: 320,
                maxHeight: 480,
                overflow: "hidden",
              }}
            >
              <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
                <Typography variant="subtitle1" fontWeight={800} noWrap>
                  {selected}
                </Typography>
                <Button size="small" onClick={closePreview}>
                  关闭预览
                </Button>
              </Stack>
              {bodyLoading ? (
                <Stack direction="row" spacing={1} alignItems="center">
                  <CircularProgress size={18} />
                  <Typography variant="body2">读取中…</Typography>
                </Stack>
              ) : bodyHint ? (
                <Alert severity="warning">{bodyHint}</Alert>
              ) : (
                <TextField
                  multiline
                  fullWidth
                  value={body}
                  InputProps={{ readOnly: true }}
                  minRows={14}
                  sx={{
                    flex: 1,
                    minHeight: 0,
                    "& .MuiInputBase-root": {
                      fontFamily: "ui-monospace, Menlo, monospace",
                      fontSize: "0.85rem",
                      bgcolor: "#F7F9FC",
                      alignItems: "stretch",
                      maxHeight: "100%",
                      overflow: "hidden",
                    },
                    "& .MuiInputBase-input": {
                      overflow: "auto !important",
                      maxHeight: "100%",
                    },
                  }}
                />
              )}
            </Paper>
          ) : null}
        </Box>
      )}
    </Box>
  );
}
