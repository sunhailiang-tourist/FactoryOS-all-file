/**
 * 资料仓库 · SOP功能预核面板（只读 · 模块=>功能二级 · 分页）。
 *
 * 作用：先模块后功能；点击功能读 structure_json。汇总壳单独可看。
 * 上游：SqlHubPanel。下游：warehouseApi sop-precheck*；禁止改地图/跑 Job。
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
  fetchWarehouseSopPrecheck,
  fetchWarehouseSopPrecheckLeaf,
  fetchWarehouseSopPrecheckLeaves,
  fetchWarehouseSopPrecheckMaterial,
  fetchWarehouseSopPrecheckModules,
  type WarehouseSopPrecheckLeafMeta,
  type WarehouseSopPrecheckModuleMeta,
  type WarehouseSqlMaterialMeta,
} from "./warehouseApi";

type GradeFilter = "prechecked" | "sop_ready" | "blocked" | "rea_reachable";

const PAGE_SIZE = 50;

export default function SopPrecheckPanel(props: { projectId: string }) {
  const { projectId } = props;
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [ceiling, setCeiling] = useState("");
  const [empty, setEmpty] = useState(true);
  const [summaryLine, setSummaryLine] = useState("");
  const [mappingLine, setMappingLine] = useState("");
  const [shells, setShells] = useState<WarehouseSqlMaterialMeta[]>([]);
  const [precheckedTotal, setPrecheckedTotal] = useState(0);

  const [nav, setNav] = useState<"modules" | "functions">("modules");
  const [modules, setModules] = useState<WarehouseSopPrecheckModuleMeta[]>([]);
  const [moduleTotal, setModuleTotal] = useState(0);
  const [moduleOffset, setModuleOffset] = useState(0);
  const [activeModule, setActiveModule] = useState<WarehouseSopPrecheckModuleMeta | null>(null);

  const [leaves, setLeaves] = useState<WarehouseSopPrecheckLeafMeta[]>([]);
  const [leafTotal, setLeafTotal] = useState(0);
  const [leafOffset, setLeafOffset] = useState(0);

  const [grade, setGrade] = useState<GradeFilter>("prechecked");
  const [q, setQ] = useState("");
  const [qDraft, setQDraft] = useState("");

  const [selectedKind, setSelectedKind] = useState<"leaf" | "shell" | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedName, setSelectedName] = useState("");
  const [body, setBody] = useState("");
  const [bodyHint, setBodyHint] = useState("");
  const [bodyLoading, setBodyLoading] = useState(false);

  const gradeParam = grade === "prechecked" ? undefined : grade;

  const loadOverview = useCallback(async () => {
    if (!projectId) return;
    try {
      const r = await fetchWarehouseSopPrecheck(projectId);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        setEmpty(true);
        return;
      }
      setCeiling(r.data.ceiling || "");
      setEmpty(Boolean(r.data.empty));
      setShells(r.data.shells || r.data.materials || []);
      setPrecheckedTotal(Number(r.data.leaf_total || 0));
      const s = r.data.summary || {};
      const parts: string[] = [];
      if (s.functions != null) parts.push(`功能叶 ${String(s.functions)}`);
      if (s.sop_ready_leaves != null) parts.push(`sop_ready ${String(s.sop_ready_leaves)}`);
      if (s.blocked_leaves != null) parts.push(`blocked ${String(s.blocked_leaves)}`);
      if (s.catalog_phase) parts.push(String(s.catalog_phase));
      setSummaryLine(parts.join(" · "));
      setMappingLine("导航：模块 => 功能 · 真源 meta.map_nodes · 汇总壳 catalog/{project_id}/structure_precheck_*.json");
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    }
  }, [projectId]);

  const loadModules = useCallback(
    async (offset = 0) => {
      if (!projectId) return;
      setLoading(true);
      setErr("");
      try {
        const r = await fetchWarehouseSopPrecheckModules(projectId, {
          grade: gradeParam,
          q: q || undefined,
          limit: PAGE_SIZE,
          offset,
        });
        if (r.code !== "ARW_OK" || !r.data) {
          setErr(`${r.code}: ${r.message}`);
          setModules([]);
          setModuleTotal(0);
          return;
        }
        setModules(r.data.modules || []);
        setModuleTotal(r.data.module_total || 0);
        setModuleOffset(offset);
      } catch (e) {
        setErr(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [projectId, gradeParam, q],
  );

  const loadLeaves = useCallback(
    async (moduleId: string, offset = 0) => {
      if (!projectId || !moduleId) return;
      setLoading(true);
      setErr("");
      try {
        const r = await fetchWarehouseSopPrecheckLeaves(projectId, {
          grade: gradeParam,
          q: q || undefined,
          module_id: moduleId,
          limit: PAGE_SIZE,
          offset,
        });
        if (r.code !== "ARW_OK" || !r.data) {
          setErr(`${r.code}: ${r.message}`);
          setLeaves([]);
          setLeafTotal(0);
          return;
        }
        setLeaves(r.data.leaves || []);
        setLeafTotal(r.data.leaf_total || 0);
        setLeafOffset(offset);
      } catch (e) {
        setErr(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    },
    [projectId, gradeParam, q],
  );

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    if (nav === "modules") {
      void loadModules(0);
    } else if (activeModule) {
      void loadLeaves(activeModule.id, 0);
    }
  }, [nav, activeModule, loadModules, loadLeaves, grade, q]);

  const openModule = (m: WarehouseSopPrecheckModuleMeta) => {
    setActiveModule(m);
    setNav("functions");
    setLeafOffset(0);
    setSelectedKind(null);
    setSelectedId(null);
    setBody("");
    setBodyHint("");
  };

  const backToModules = () => {
    setNav("modules");
    setActiveModule(null);
    setLeaves([]);
    setSelectedKind(null);
    setSelectedId(null);
    setBody("");
    setBodyHint("");
  };

  const openLeaf = async (leaf: WarehouseSopPrecheckLeafMeta) => {
    setSelectedKind("leaf");
    setSelectedId(leaf.id);
    setSelectedName(leaf.name);
    setBodyLoading(true);
    setErr("");
    setBody("");
    setBodyHint("");
    try {
      const r = await fetchWarehouseSopPrecheckLeaf(projectId, leaf.id);
      if (r.code !== "ARW_OK" || !r.data) {
        setErr(`${r.code}: ${r.message}`);
        return;
      }
      if (!r.data.present && r.data.detail) {
        setBodyHint(String(r.data.detail));
        return;
      }
      setBody(r.data.body || "");
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setBodyLoading(false);
    }
  };

  const openShell = async (m: WarehouseSqlMaterialMeta) => {
    setSelectedKind("shell");
    setSelectedId(m.id);
    setSelectedName(m.name);
    setBodyLoading(true);
    setErr("");
    setBody("");
    setBodyHint("");
    try {
      const r = await fetchWarehouseSopPrecheckMaterial(projectId, m.id);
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
    setSelectedKind(null);
    setSelectedId(null);
    setSelectedName("");
    setBody("");
    setBodyHint("");
  };

  const showPreview = Boolean(selectedId);
  const gradeColor = (g: string) =>
    g === "sop_ready" ? "success" : g === "blocked" ? "warning" : g === "rea_reachable" ? "info" : "default";

  const pager = (
    total: number,
    offset: number,
    onPrev: () => void,
    onNext: () => void,
  ) => {
    const from = total === 0 ? 0 : offset + 1;
    const to = Math.min(offset + PAGE_SIZE, total);
    return (
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mt: 1 }}>
        <Typography variant="caption" color="text.secondary">
          {from}-{to} / {total}
        </Typography>
        <Button size="small" disabled={offset <= 0 || loading} onClick={onPrev}>
          上一页
        </Button>
        <Button size="small" disabled={offset + PAGE_SIZE >= total || loading} onClick={onNext}>
          下一页
        </Button>
      </Stack>
    );
  };

  return (
    <Box>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5, flexWrap: "wrap" }}>
        <Typography variant="subtitle1" fontWeight={800}>
          SOP功能预核
        </Typography>
        <Chip size="small" color="info" label="只读 · 不跑预核" />
        <Chip size="small" label={empty ? "空" : `已预核叶 ${precheckedTotal}`} />
        <Button
          size="small"
          variant="outlined"
          onClick={() => {
            void loadOverview();
            if (nav === "modules") void loadModules(moduleOffset);
            else if (activeModule) void loadLeaves(activeModule.id, leafOffset);
          }}
          disabled={loading}
        >
          刷新
        </Button>
        {loading ? <CircularProgress size={18} /> : null}
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 0.5 }}>
        {ceiling}
      </Typography>
      {mappingLine ? (
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
          {mappingLine}
        </Typography>
      ) : null}
      {summaryLine ? (
        <Typography variant="body2" sx={{ mb: 1.5 }} fontWeight={700}>
          {summaryLine}
        </Typography>
      ) : null}

      {err ? (
        <Alert severity="error" sx={{ mb: 1.5 }}>
          {err}
        </Alert>
      ) : null}

      {empty && !loading ? (
        <Paper variant="outlined" sx={{ p: 4, textAlign: "center" }}>
          <Typography variant="body1">
            本项目尚无已预核功能叶。请先在功能地图跑 L1「结构预核」。
          </Typography>
        </Paper>
      ) : (
        <Box
          sx={{
            display: "grid",
            gridTemplateColumns: showPreview
              ? { xs: "1fr", md: "minmax(280px, 40%) minmax(0, 1fr)" }
              : "1fr",
            gap: 2,
            minHeight: 320,
          }}
        >
          <Stack spacing={1.5} sx={{ minHeight: 0 }}>
            <Paper variant="outlined" sx={{ p: 1.5 }}>
              <Typography variant="caption" color="text.secondary" fontWeight={700}>
                汇总壳（非逐叶真源）
              </Typography>
              <List dense disablePadding>
                {shells.map((m) => (
                  <ListItemButton
                    key={m.id}
                    selected={selectedKind === "shell" && selectedId === m.id}
                    onClick={() => void openShell(m)}
                    sx={{ borderRadius: 1, py: 0.75 }}
                  >
                    <ListItemText
                      primary={
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Typography component="span" variant="body2" fontWeight={700}>
                            {m.name}
                          </Typography>
                          <Chip size="small" label={m.present ? "已有" : "空"} />
                        </Stack>
                      }
                    />
                  </ListItemButton>
                ))}
              </List>
            </Paper>

            <Paper
              variant="outlined"
              sx={{ p: 1.5, flex: 1, display: "flex", flexDirection: "column", minHeight: 320 }}
            >
              <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1, flexWrap: "wrap" }}>
                {nav === "functions" ? (
                  <Button size="small" onClick={backToModules}>
                    ← 模块
                  </Button>
                ) : null}
                <Typography variant="caption" color="text.secondary" fontWeight={700}>
                  {nav === "modules"
                    ? "① 模块"
                    : `② 功能 · ${activeModule?.name || ""}`}
                </Typography>
                {(
                  [
                    ["prechecked", "已预核"],
                    ["sop_ready", "sop_ready"],
                    ["blocked", "blocked"],
                  ] as const
                ).map(([id, label]) => (
                  <Chip
                    key={id}
                    size="small"
                    label={label}
                    color={grade === id ? "primary" : "default"}
                    variant={grade === id ? "filled" : "outlined"}
                    onClick={() => setGrade(id)}
                  />
                ))}
              </Stack>
              <Stack direction="row" spacing={1} sx={{ mb: 1 }}>
                <TextField
                  size="small"
                  fullWidth
                  placeholder={nav === "modules" ? "搜模块/功能" : "搜功能名 / FormId"}
                  value={qDraft}
                  onChange={(e) => setQDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") setQ(qDraft.trim());
                  }}
                />
                <Button size="small" variant="outlined" onClick={() => setQ(qDraft.trim())}>
                  搜
                </Button>
              </Stack>

              {nav === "modules" ? (
                <>
                  <List dense disablePadding sx={{ overflow: "auto", flex: 1, maxHeight: 420 }}>
                    {modules.map((m, i) => (
                      <ListItemButton
                        key={m.id}
                        onClick={() => openModule(m)}
                        divider={i < modules.length - 1}
                        sx={{ py: 1 }}
                      >
                        <ListItemText
                          primary={
                            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                              <Typography component="span" fontWeight={800} variant="body2">
                                {m.name}
                              </Typography>
                              <Chip size="small" label={`${m.leaf_total} 叶`} />
                              <Chip size="small" color="success" variant="outlined" label={`ready ${m.sop_ready ?? 0}`} />
                              <Chip size="small" color="warning" variant="outlined" label={`blocked ${m.blocked ?? 0}`} />
                            </Stack>
                          }
                          secondary={m.path || m.id}
                          secondaryTypographyProps={{ noWrap: true, title: m.path || m.id }}
                        />
                      </ListItemButton>
                    ))}
                  </List>
                  {modules.length === 0 && !loading ? (
                    <Typography variant="body2" color="text.secondary" sx={{ p: 2 }}>
                      无匹配模块。
                    </Typography>
                  ) : null}
                  {pager(
                    moduleTotal,
                    moduleOffset,
                    () => void loadModules(Math.max(0, moduleOffset - PAGE_SIZE)),
                    () => void loadModules(moduleOffset + PAGE_SIZE),
                  )}
                </>
              ) : (
                <>
                  <List dense disablePadding sx={{ overflow: "auto", flex: 1, maxHeight: 420 }}>
                    {leaves.map((leaf, i) => (
                      <ListItemButton
                        key={leaf.id}
                        selected={selectedKind === "leaf" && selectedId === leaf.id}
                        onClick={() => void openLeaf(leaf)}
                        divider={i < leaves.length - 1}
                        sx={{ py: 1 }}
                      >
                        <ListItemText
                          primary={
                            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                              <Typography component="span" fontWeight={800} variant="body2">
                                {leaf.name}
                              </Typography>
                              <Chip
                                size="small"
                                color={gradeColor(leaf.sop_grade) as "success"}
                                label={leaf.sop_grade}
                              />
                              {leaf.form_id ? (
                                <Chip size="small" variant="outlined" label={leaf.form_id} />
                              ) : null}
                            </Stack>
                          }
                          secondary={leaf.path || leaf.id}
                          secondaryTypographyProps={{ noWrap: true, title: leaf.path || leaf.id }}
                        />
                      </ListItemButton>
                    ))}
                  </List>
                  {leaves.length === 0 && !loading ? (
                    <Typography variant="body2" color="text.secondary" sx={{ p: 2 }}>
                      该模块下无匹配功能。
                    </Typography>
                  ) : null}
                  {pager(
                    leafTotal,
                    leafOffset,
                    () => activeModule && void loadLeaves(activeModule.id, Math.max(0, leafOffset - PAGE_SIZE)),
                    () => activeModule && void loadLeaves(activeModule.id, leafOffset + PAGE_SIZE),
                  )}
                </>
              )}
            </Paper>
          </Stack>

          {showPreview ? (
            <Paper
              variant="outlined"
              sx={{
                p: 2,
                display: "flex",
                flexDirection: "column",
                minHeight: 320,
                maxHeight: 640,
                overflow: "hidden",
              }}
            >
              <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1 }}>
                <Typography variant="subtitle1" fontWeight={800} noWrap>
                  {selectedName}
                  {selectedKind === "shell" ? " · 汇总壳" : " · 叶真源"}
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
                  minRows={16}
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
