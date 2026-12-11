/**
 * 资料仓库 · SQL识库面板。
 *
 * 作用：观察抓取步已有的默认两份素材（菜单树 + 阶段标记）；结构→点击→预览。
 * 上游：WarehousePage「SQL识库」Tab。
 * 下游：warehouseApi；禁止 discover / L1 / 改地图。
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
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import {
  fetchWarehouseSqlMaterial,
  fetchWarehouseSqlRecognition,
  type WarehouseSqlMaterialMeta,
} from "./warehouseApi";

export default function SqlRecognitionPanel(props: { projectId: string }) {
  const { projectId } = props;
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [ceiling, setCeiling] = useState("");
  const [materials, setMaterials] = useState<WarehouseSqlMaterialMeta[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedName, setSelectedName] = useState("");
  const [body, setBody] = useState("");
  const [bodyHint, setBodyHint] = useState("");
  const [bodyLoading, setBodyLoading] = useState(false);

  const loadCatalog = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setErr("");
    try {
      const r = await fetchWarehouseSqlRecognition(projectId);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        setMaterials([]);
        return;
      }
      setCeiling(r.data.ceiling || "");
      setMaterials(r.data.materials || []);
      setSelectedId(null);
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

  const openMaterial = async (m: WarehouseSqlMaterialMeta) => {
    setSelectedId(m.id);
    setSelectedName(m.name);
    setBodyLoading(true);
    setErr("");
    setBody("");
    setBodyHint("");
    try {
      const r = await fetchWarehouseSqlMaterial(projectId, m.id);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        return;
      }
      if (!r.data.present && r.data.detail) {
        setBodyHint(r.data.detail);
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
    setSelectedId(null);
    setSelectedName("");
    setBody("");
    setBodyHint("");
  };

  const showPreview = Boolean(selectedId);

  return (
    <Box>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5, flexWrap: "wrap" }}>
        <Typography variant="subtitle1" fontWeight={800}>
          SQL识库
        </Typography>
        <Chip size="small" color="info" label="只读 · 默认两份素材" />
        <Chip size="small" label={`${materials.length} 份`} />
        <Button size="small" variant="outlined" onClick={() => void loadCatalog()} disabled={loading}>
          刷新
        </Button>
        {loading ? <CircularProgress size={18} /> : null}
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        {ceiling ||
          "上限：仅 SQL 菜单识别常驻素材 · 非独立SOP · 非整库表结构。本仓不触发抓取。"}
      </Typography>

      {err ? (
        <Alert severity="error" sx={{ mb: 1.5 }}>
          {err}
        </Alert>
      ) : null}

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: showPreview
            ? { xs: "1fr", md: "minmax(260px, 36%) minmax(0, 1fr)" }
            : "1fr",
          gap: 2,
          minHeight: 320,
        }}
      >
        <Paper variant="outlined" sx={{ maxHeight: 520, overflow: "auto" }}>
          <List disablePadding>
            {materials.map((m, i) => (
              <ListItemButton
                key={m.id}
                selected={selectedId === m.id}
                onClick={() => void openMaterial(m)}
                divider={i < materials.length - 1}
                sx={{ py: 1.5, px: 2 }}
              >
                <ListItemText
                  primary={
                    <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                      <Typography component="span" fontWeight={800}>
                        {m.name}
                      </Typography>
                      <Chip
                        size="small"
                        color={m.present ? "success" : "default"}
                        label={m.present ? "已有" : "空"}
                      />
                    </Stack>
                  }
                  secondary={
                    m.kind === "sql_menu_tree" && m.stats
                      ? `${m.summary} · 模块 ${m.stats.module ?? 0} · 功能叶 ${m.stats.function ?? 0}`
                      : m.summary
                  }
                  secondaryTypographyProps={{ sx: { mt: 0.5 } }}
                />
              </ListItemButton>
            ))}
          </List>
          {!loading && materials.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ p: 3 }}>
              暂无素材登记。请刷新；若仍空请检查后端 warehouse 路由。
            </Typography>
          ) : null}
        </Paper>

        {showPreview ? (
          <Paper
            variant="outlined"
            sx={{
              p: 2,
              display: "flex",
              flexDirection: "column",
              minHeight: 320,
              maxHeight: 520,
              overflow: "hidden",
            }}
          >
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="subtitle1" fontWeight={800} noWrap>
                {selectedName}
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
    </Box>
  );
}
