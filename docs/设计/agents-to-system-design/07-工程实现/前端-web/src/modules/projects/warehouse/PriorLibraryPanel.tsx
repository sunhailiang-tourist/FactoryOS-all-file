/**
 * 资料仓库 · 网络材料观察面板。
 *
 * 作用：对齐资料台「夹结构 → 点条目 → 预览」（GitHub 为树点文件）；只读。
 * 上游：PriorHubPanel。
 * 下游：warehouseApi · WarehouseGithubTreePreview；禁止 priorApi / 写操作。
 */
import { useCallback, useEffect, useMemo, useState } from "react";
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
  Tab,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import {
  LIBRARY_CHIP_ORDER,
  RULES_FOLDER_LABEL,
  SUPPLEMENT_FOLDER_LABEL,
} from "../prior/fixtureData";
import { PriorContentImages } from "../prior/PriorContentImages";
import {
  fetchWarehousePriorDoc,
  fetchWarehousePriorLibrary,
  type WarehousePriorDocMeta,
} from "./warehouseApi";
import WarehouseGithubTreePreview, {
  type WarehouseGithubBundle,
} from "./WarehouseGithubTreePreview";

/** 与 PriorDesk 资料库「全部」Tab 同文案 */
const ALL_TAB = "全部";

function isGithubDoc(d: WarehousePriorDocMeta | null | undefined): boolean {
  if (!d) return false;
  return (
    d.kind === "github_repo" ||
    d.fetch_mode === "github_bundle" ||
    d.preview_kind === "github_repo" ||
    Boolean(d.github) ||
    (d.folder || "") === "GitHub"
  );
}

function parseGithubBundle(
  body: string,
  doc: WarehousePriorDocMeta,
): WarehouseGithubBundle | null {
  try {
    const meta = JSON.parse(body) as WarehouseGithubBundle;
    if (!meta || typeof meta !== "object") return null;
    if (!meta.tree && !meta.owner && !meta.repo) return null;
    return {
      ...meta,
      ok: meta.ok !== false,
      owner: meta.owner || doc.github?.owner,
      repo: meta.repo || doc.github?.repo,
    };
  } catch {
    return null;
  }
}

export default function PriorLibraryPanel(props: { projectId: string }) {
  const { projectId } = props;
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [enabled, setEnabled] = useState(true);
  const [reason, setReason] = useState<string | null>(null);
  const [folders, setFolders] = useState<Array<{ id: string; name: string; system?: boolean }>>([]);
  const [docs, setDocs] = useState<WarehousePriorDocMeta[]>([]);
  const [activeFolder, setActiveFolder] = useState(ALL_TAB);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [body, setBody] = useState("");
  const [bodyLoading, setBodyLoading] = useState(false);
  const [ghBundle, setGhBundle] = useState<WarehouseGithubBundle | null>(null);

  const loadCatalog = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    setErr("");
    try {
      const r = await fetchWarehousePriorLibrary(projectId);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        setDocs([]);
        setFolders([]);
        return;
      }
      setEnabled(Boolean(r.data.enabled));
      setReason(r.data.reason ?? null);
      setDocs(r.data.docs || []);
      setFolders(
        (r.data.folders || []).map((f) => ({
          id: f.id,
          name: f.name,
          system: Boolean(f.system),
        })),
      );
      setActiveId(null);
      setBody("");
      setGhBundle(null);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  /** 与 PriorDesk 资料库夹 Tab 同序同集合（网络材料不含规则/补充虚拟夹） */
  const folderTabs = useMemo(() => {
    const byName = new Map(
      folders.filter((f) => !f.system).map((f) => [f.name, f] as const),
    );
    const ordered: string[] = [ALL_TAB];
    for (const name of LIBRARY_CHIP_ORDER) {
      if (name === RULES_FOLDER_LABEL || name === SUPPLEMENT_FOLDER_LABEL) {
        continue;
      }
      const hit = byName.get(name);
      if (hit) {
        ordered.push(hit.name);
        byName.delete(name);
      }
    }
    for (const f of byName.values()) {
      ordered.push(f.name);
    }
    return ordered;
  }, [folders]);

  const folderCounts = useMemo(() => {
    const c: Record<string, number> = { [ALL_TAB]: docs.length };
    for (const d of docs) {
      const f = d.folder || "";
      if (!f) continue;
      c[f] = (c[f] || 0) + 1;
    }
    return c;
  }, [docs]);

  const folderDocs = useMemo(() => {
    if (activeFolder === ALL_TAB) return docs;
    return docs.filter((d) => d.folder === activeFolder);
  }, [docs, activeFolder]);

  const activeDoc = useMemo(
    () => docs.find((d) => d.id === activeId) || null,
    [docs, activeId],
  );

  const openDoc = async (doc: WarehousePriorDocMeta) => {
    setActiveId(doc.id);
    setBodyLoading(true);
    setErr("");
    setGhBundle(null);
    setBody("");
    try {
      const r = await fetchWarehousePriorDoc(projectId, doc.id);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        return;
      }
      if (!r.data.enabled) {
        setEnabled(false);
        setReason(r.data.reason ?? null);
        return;
      }
      const text = r.data.body || "";
      setBody(text);
      if (isGithubDoc(doc) || isGithubDoc(r.data.doc || doc)) {
        const bundle = parseGithubBundle(text, r.data.doc || doc);
        if (bundle?.ok !== false && (bundle?.tree || bundle?.owner)) {
          setGhBundle(bundle);
        }
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBodyLoading(false);
    }
  };

  const closePreview = () => {
    setActiveId(null);
    setBody("");
    setGhBundle(null);
  };

  const showPreview = Boolean(activeDoc);

  return (
    <Box>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5, flexWrap: "wrap" }}>
        <Typography variant="subtitle1" fontWeight={800}>
          网络材料
        </Typography>
        <Chip size="small" color="info" label="只读 · 结构→点击→预览" />
        <Chip size="small" label={`${docs.length} 份`} />
        <Button size="small" variant="outlined" onClick={() => void loadCatalog()} disabled={loading}>
          刷新
        </Button>
        {loading ? <CircularProgress size={18} /> : null}
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1.5 }}>
        按夹浏览；点条目预览。GitHub 仓为目录树点文件（与资料台同款交互）。不改资料台、不触发入库/爬取。
      </Typography>

      {err ? (
        <Alert severity="error" sx={{ mb: 1.5 }}>
          {err}
        </Alert>
      ) : null}
      {!enabled ? (
        <Alert severity="warning" sx={{ mb: 1.5 }}>
          先验 library API 未开启{reason ? `（${reason}）` : ""}。
        </Alert>
      ) : null}

      <Tabs
        value={folderTabs.includes(activeFolder) ? activeFolder : ALL_TAB}
        onChange={(_, v: string) => {
          setActiveFolder(v);
          closePreview();
        }}
        variant="scrollable"
        scrollButtons="auto"
        sx={{ borderBottom: 1, borderColor: "divider", mb: 2, minHeight: 44 }}
      >
        {folderTabs.map((name) => (
          <Tab key={name} value={name} label={`${name} (${folderCounts[name] || 0})`} />
        ))}
      </Tabs>

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: showPreview
            ? { xs: "1fr", md: "minmax(260px, 38%) minmax(0, 1fr)" }
            : "1fr",
          gap: 2,
          alignItems: "stretch",
          minHeight: 360,
        }}
      >
        <Paper variant="outlined" sx={{ minHeight: 360, maxHeight: 520, overflow: "auto" }}>
          <List disablePadding>
            {folderDocs.map((d, i) => (
              <ListItemButton
                key={d.id}
                selected={activeId === d.id}
                onClick={() => void openDoc(d)}
                divider={i < folderDocs.length - 1}
                sx={{ py: 1.5, px: 2 }}
              >
                <ListItemText
                  primary={d.name}
                  secondary={`${d.folder || "—"}${d.channel ? ` · ${d.channel}` : ""}${
                    d.source_url ? ` · ${d.source_url}` : ""
                  }`}
                  primaryTypographyProps={{ fontWeight: 700, noWrap: true }}
                  secondaryTypographyProps={{ noWrap: true }}
                />
              </ListItemButton>
            ))}
          </List>
          {!loading && folderDocs.length === 0 ? (
            <Typography variant="body2" color="text.secondary" sx={{ p: 3 }}>
              {activeFolder === ALL_TAB
                ? "暂无已入库网络材料。请先在先验资料台入库；本仓只观察。"
                : `「${activeFolder}」暂无文档。`}
            </Typography>
          ) : null}
        </Paper>

        {showPreview && activeDoc ? (
          <Paper
            variant="outlined"
            sx={{
              p: 2,
              display: "flex",
              flexDirection: "column",
              minHeight: 360,
              maxHeight: 520,
              overflow: "hidden",
            }}
          >
            <Stack
              direction="row"
              spacing={1}
              alignItems="center"
              justifyContent="space-between"
              sx={{ mb: 1, flexShrink: 0 }}
              flexWrap="wrap"
              useFlexGap
            >
              <Typography variant="subtitle1" fontWeight={800} noWrap sx={{ flex: 1 }}>
                {activeDoc.name}
              </Typography>
              <Button size="small" onClick={closePreview}>
                关闭预览
              </Button>
            </Stack>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mb: 1, flexShrink: 0 }}>
              <Chip size="small" label={activeDoc.folder || "未分夹"} />
              {activeDoc.channel ? (
                <Chip size="small" variant="outlined" label={`渠道 ${activeDoc.channel}`} />
              ) : null}
              {activeDoc.fetch_mode ? (
                <Chip size="small" color="info" variant="outlined" label={`抓取 ${activeDoc.fetch_mode}`} />
              ) : null}
            </Stack>
            <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1, flexShrink: 0 }}>
              原链：{activeDoc.source_url || "本地手建"}
            </Typography>

            {bodyLoading ? (
              <Stack direction="row" spacing={1} alignItems="center">
                <CircularProgress size={18} />
                <Typography variant="body2">读取中…</Typography>
              </Stack>
            ) : ghBundle?.ok !== false && ghBundle?.tree ? (
              <Box sx={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex" }}>
                <WarehouseGithubTreePreview projectId={projectId} bundle={ghBundle} />
              </Box>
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
                      fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                      fontSize: "0.9rem",
                      lineHeight: 1.55,
                      alignItems: "stretch",
                      bgcolor: "#F7F9FC",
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
