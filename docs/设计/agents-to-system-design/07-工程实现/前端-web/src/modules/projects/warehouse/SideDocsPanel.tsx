/**
 * 资料仓库 · 规则文档 / 补充资料观察面板。
 *
 * 作用：结构列表（文件+文件夹）→ 点文件夹下钻 → 点文件只读预览。
 * 上游：PriorHubPanel。
 * 下游：warehouseApi；禁止 priorApi。
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Box,
  Breadcrumbs,
  Button,
  Chip,
  CircularProgress,
  Link,
  List,
  ListItemButton,
  ListItemText,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { PriorContentImages } from "../prior/PriorContentImages";
import {
  fetchWarehouseRuleDocContent,
  fetchWarehouseRuleDocs,
  fetchWarehouseSupplementDocContent,
  fetchWarehouseSupplementDocs,
  type WarehouseSideDocItem,
} from "./warehouseApi";

export type SideDocsKind = "rules" | "supplement";

function itemKey(it: WarehouseSideDocItem): string {
  return it.rel || it.name;
}

function isDir(it: WarehouseSideDocItem): boolean {
  return it.kind === "dir";
}

export default function SideDocsPanel(props: {
  projectId: string;
  kind: SideDocsKind;
}) {
  const { projectId, kind } = props;
  const title = kind === "rules" ? "规则文档" : "补充资料";
  const ceiling =
    kind === "rules"
      ? "人工规范材料 · 非系统运行时元数据 · 只读"
      : "人工旁路材料 · 不进 library · 只读";

  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [items, setItems] = useState<WarehouseSideDocItem[]>([]);
  const [count, setCount] = useState(0);
  const [dir, setDir] = useState("");
  /** 当前所在相对路径（空=旁路根） */
  const [cwd, setCwd] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [body, setBody] = useState("");
  const [bodyHint, setBodyHint] = useState("");
  const [bodyLoading, setBodyLoading] = useState(false);

  const loadCatalog = useCallback(
    async (rel: string = "") => {
      if (!projectId) return;
      setLoading(true);
      setErr("");
      try {
        const r =
          kind === "rules"
            ? await fetchWarehouseRuleDocs(projectId, rel || undefined)
            : await fetchWarehouseSupplementDocs(projectId, rel || undefined);
        if (r.code !== "ARW_OK" || !r.data) {
          setErr(`${r.code}: ${r.message}`);
          setItems([]);
          setCount(0);
          return;
        }
        setItems(r.data.items || []);
        setCount(r.data.item_count ?? (r.data.items || []).length);
        setDir(r.data.dir || "");
        setCwd(r.data.rel || rel || "");
        setSelected(null);
        setBody("");
        setBodyHint("");
      } catch (e) {
        setErr(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [projectId, kind],
  );

  useEffect(() => {
    setCwd("");
    void loadCatalog("");
  }, [loadCatalog]);

  const openItem = async (it: WarehouseSideDocItem) => {
    if (isDir(it)) {
      void loadCatalog(it.rel || it.name);
      return;
    }
    const path = it.rel || it.name;
    setSelected(path);
    setBodyLoading(true);
    setErr("");
    setBodyHint("");
    setBody("");
    try {
      const r =
        kind === "rules"
          ? await fetchWarehouseRuleDocContent(projectId, path)
          : await fetchWarehouseSupplementDocContent(projectId, path);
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

  const crumbs = useMemo(() => {
    if (!cwd) return [] as string[];
    return cwd.split("/").filter(Boolean);
  }, [cwd]);

  const goCrumb = (index: number) => {
    // index=-1 → 根；否则到 crumbs[0..index]
    if (index < 0) {
      void loadCatalog("");
      return;
    }
    void loadCatalog(crumbs.slice(0, index + 1).join("/"));
  };

  const showPreview = Boolean(selected);
  const folderCount = items.filter(isDir).length;
  const fileCount = items.length - folderCount;

  return (
    <Box>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5, flexWrap: "wrap" }}>
        <Typography variant="subtitle1" fontWeight={800}>
          {title}
        </Typography>
        <Chip size="small" color="info" label="只读 · 结构→点击→预览" />
        <Chip
          size="small"
          label={
            folderCount > 0
              ? `${count} 项（文件 ${fileCount} · 文件夹 ${folderCount}）`
              : `${count} 份`
          }
        />
        {dir ? <Chip size="small" variant="outlined" label={dir} /> : null}
        <Button size="small" variant="outlined" onClick={() => void loadCatalog(cwd)} disabled={loading}>
          刷新
        </Button>
        {loading ? <CircularProgress size={18} /> : null}
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        上限：{ceiling}
      </Typography>

      <Breadcrumbs sx={{ mb: 1.5 }} aria-label="旁路路径">
        <Link
          component="button"
          type="button"
          underline="hover"
          color={cwd ? "inherit" : "text.primary"}
          onClick={() => goCrumb(-1)}
          sx={{ border: 0, background: "none", cursor: "pointer", font: "inherit" }}
        >
          {title}
        </Link>
        {crumbs.map((seg, i) => {
          const last = i === crumbs.length - 1;
          return last ? (
            <Typography key={`${seg}-${i}`} color="text.primary" fontWeight={700}>
              {seg}
            </Typography>
          ) : (
            <Link
              key={`${seg}-${i}`}
              component="button"
              type="button"
              underline="hover"
              color="inherit"
              onClick={() => goCrumb(i)}
              sx={{ border: 0, background: "none", cursor: "pointer", font: "inherit" }}
            >
              {seg}
            </Link>
          );
        })}
      </Breadcrumbs>

      {err ? (
        <Alert severity="error" sx={{ mb: 1.5 }}>
          {err}
        </Alert>
      ) : null}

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
            {cwd ? (
              <ListItemButton
                onClick={() => {
                  const parts = cwd.split("/").filter(Boolean);
                  parts.pop();
                  void loadCatalog(parts.join("/"));
                }}
                divider={items.length > 0}
                sx={{ py: 1.25, px: 2 }}
              >
                <ListItemText
                  primary=".. 返回上级"
                  primaryTypographyProps={{ fontWeight: 600, color: "text.secondary" }}
                />
              </ListItemButton>
            ) : null}
            {items.map((it, i) => {
              const key = itemKey(it);
              const dirItem = isDir(it);
              return (
                <ListItemButton
                  key={key}
                  selected={!dirItem && selected === key}
                  onClick={() => void openItem(it)}
                  divider={i < items.length - 1}
                  sx={{ py: 1.5, px: 2 }}
                >
                  <ListItemText
                    primary={it.name}
                    secondary={
                      dirItem
                        ? `文件夹 · ${it.child_count ?? 0} 项`
                        : it.bytes != null
                          ? `${it.bytes} bytes`
                          : undefined
                    }
                    primaryTypographyProps={{ fontWeight: 700, noWrap: true }}
                  />
                </ListItemButton>
              );
            })}
          </List>
          {!loading && items.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ p: 3 }}>
              暂无文件或文件夹。请在先验资料台对应入口上传；本仓只观察。
            </Typography>
          ) : null}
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
              <Box sx={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex", flexDirection: "column" }}>
                <Box sx={{ flexShrink: 0, maxHeight: "30%", overflowY: "auto" }}>
                  <PriorContentImages text={body} />
                </Box>
                <TextField
                  multiline
                  fullWidth
                  value={body}
                  InputProps={{ readOnly: true }}
                  minRows={12}
                  sx={{
                    flex: 1,
                    minHeight: 0,
                    "& .MuiInputBase-root": {
                      fontFamily: "ui-monospace, Menlo, monospace",
                      fontSize: "0.9rem",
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
              </Box>
            )}
          </Paper>
        ) : null}
      </Box>
    </Box>
  );
}
