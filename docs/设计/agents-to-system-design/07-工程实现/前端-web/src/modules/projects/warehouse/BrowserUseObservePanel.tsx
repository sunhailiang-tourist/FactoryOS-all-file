/**
 * 资料仓库 · Browser-use 只读观察面板。
 *
 * 作用：仅展示已摸路落盘的叶；结构 模块 → 功能；禁止用地图全量叶冒充。
 * 上游：PriorHubPanel 子 Tab「Browser-use」。
 * 下游：browser-explore leaves/summary API。
 */
import { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Chip,
  CircularProgress,
  List,
  ListItemButton,
  ListItemText,
  Stack,
  Typography,
} from "@mui/material";
import { getJson } from "../../../platform/apiClient";

type LeafRow = {
  node_id: string;
  name: string;
  module_name: string;
  function_name: string;
  qualified: boolean;
  reasons?: string[];
  prior_compare_ref?: string | null;
  explore_trace_ref?: string | null;
};

type ModuleGroup = {
  module_name: string;
  leaf_count: number;
  qualified_count: number;
  leaves: LeafRow[];
};

type LeavesIndex = {
  count: number;
  qualified_count: number;
  modules?: ModuleGroup[];
  leaves: LeafRow[];
};

type Summary = {
  gate?: { qualified?: boolean; reasons?: string[]; q_bits?: Record<string, boolean> };
  trace_summary?: {
    status?: string;
    success?: boolean;
    ok_intents?: string[];
    controls_count?: number;
  } | null;
  prior_compare_summary?: {
    status?: string;
    skipped_reason?: string | null;
    conflicts_count?: number;
    conflicts?: { expect?: string; detail?: string }[];
  } | null;
};

export default function BrowserUseObservePanel(props: { projectId: string }) {
  const { projectId } = props;
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [modules, setModules] = useState<ModuleGroup[]>([]);
  const [count, setCount] = useState(0);
  const [qualifiedCount, setQualifiedCount] = useState(0);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);

  const loadLeaves = async () => {
    setLoading(true);
    setErr("");
    setSummary(null);
    setActiveId(null);
    try {
      const r = await getJson<LeavesIndex>(
        `/api/v1/projects/${projectId}/browser-explore/leaves`,
      );
      if (r.code !== "ARW_OK") {
        setErr(`${r.code}: ${r.message}`);
        setModules([]);
        setCount(0);
        setQualifiedCount(0);
        return;
      }
      setModules(r.data?.modules || []);
      setCount(r.data?.count || 0);
      setQualifiedCount(r.data?.qualified_count || 0);
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadLeaves();
  }, [projectId]);

  const openLeaf = async (leaf: LeafRow) => {
    setActiveId(leaf.node_id);
    setSummary(null);
    const r = await getJson<Summary>(
      `/api/v1/projects/${projectId}/nodes/${leaf.node_id}/browser-explore/summary`,
    );
    if (r.code !== "ARW_OK") {
      setErr(`${r.code}: ${r.message}`);
      return;
    }
    setSummary(r.data);
  };

  return (
    <Box>
      <Alert severity="info" sx={{ mb: 2 }}>
        只读观察已执行摸路结果（模块 → 功能）。未跑过 Browser-use 的叶不出现；启动摸路请走功能地图「逆向」→ 工作台。
      </Alert>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
        <Typography variant="subtitle1">模块 → 功能</Typography>
        <Chip size="small" label={`已执行 ${count}`} />
        <Chip size="small" color="success" label={`合格 ${qualifiedCount}`} />
        {loading ? <CircularProgress size={18} /> : null}
      </Stack>
      {err ? (
        <Alert severity="warning" sx={{ mb: 2 }}>
          {err}
        </Alert>
      ) : null}
      {!loading && count === 0 ? (
        <Alert severity="success" sx={{ mb: 2 }}>
          暂无摸路执行结果。跑过 Browser-use 后，这里才会按「模块 → 功能」出现数据。
        </Alert>
      ) : null}
      <Stack direction={{ xs: "column", md: "row" }} spacing={2} alignItems="stretch">
        <Box sx={{ flex: 1, minWidth: 260, maxHeight: 480, overflow: "auto" }}>
          {modules.map((mod) => (
            <Box key={mod.module_name} sx={{ mb: 1.5 }}>
              <Typography variant="subtitle2" sx={{ px: 1, py: 0.5, fontWeight: 800 }}>
                {mod.module_name}
                <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: 1 }}>
                  {mod.leaf_count} 功能 · 合格 {mod.qualified_count}
                </Typography>
              </Typography>
              <List dense disablePadding>
                {mod.leaves.map((leaf) => (
                  <ListItemButton
                    key={leaf.node_id}
                    selected={activeId === leaf.node_id}
                    onClick={() => void openLeaf(leaf)}
                    sx={{ pl: 3 }}
                  >
                    <ListItemText
                      primary={leaf.function_name || leaf.name}
                      secondary={leaf.qualified ? "合格 L1" : (leaf.reasons || []).slice(0, 2).join(" · ") || "未合格"}
                    />
                    <Chip
                      size="small"
                      color={leaf.qualified ? "success" : "default"}
                      label={leaf.qualified ? "合格" : "未合格"}
                    />
                  </ListItemButton>
                ))}
              </List>
            </Box>
          ))}
        </Box>
        <Box sx={{ flex: 1.2, minWidth: 280 }}>
          {!summary ? (
            <Typography color="text.secondary">
              {count === 0 ? "无数据可看。" : "选择功能叶查看摘要。"}
            </Typography>
          ) : (
            <Stack spacing={1.5}>
              <Typography variant="subtitle1">门禁</Typography>
              <Chip
                label={summary.gate?.qualified ? "qualified=true" : "qualified=false"}
                color={summary.gate?.qualified ? "success" : "warning"}
              />
              {(summary.gate?.reasons || []).length ? (
                <Typography variant="body2" color="text.secondary">
                  {(summary.gate?.reasons || []).join(" · ")}
                </Typography>
              ) : null}
              <Typography variant="subtitle1">轨迹摘要</Typography>
              {summary.trace_summary ? (
                <Typography variant="body2">
                  status={String(summary.trace_summary.status)} · success=
                  {String(summary.trace_summary.success)} · intents=
                  {(summary.trace_summary.ok_intents || []).join(",") || "—"} · controls=
                  {summary.trace_summary.controls_count ?? 0}
                </Typography>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  无 explore_trace
                </Typography>
              )}
              <Typography variant="subtitle1">先验对比</Typography>
              {summary.prior_compare_summary ? (
                <>
                  <Typography variant="body2">
                    status={String(summary.prior_compare_summary.status)}
                    {summary.prior_compare_summary.skipped_reason
                      ? ` · skipped=${summary.prior_compare_summary.skipped_reason}`
                      : ""}
                    · conflicts={summary.prior_compare_summary.conflicts_count ?? 0}
                  </Typography>
                  {(summary.prior_compare_summary.conflicts || []).slice(0, 6).map((c, i) => (
                    <Alert key={i} severity="warning">
                      expect={c.expect || "—"} · {c.detail || ""}
                    </Alert>
                  ))}
                </>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  无 prior_compare
                </Typography>
              )}
            </Stack>
          )}
        </Box>
      </Stack>
    </Box>
  );
}
