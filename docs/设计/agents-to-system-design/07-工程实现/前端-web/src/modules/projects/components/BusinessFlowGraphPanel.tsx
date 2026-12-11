/**
 * 业务链路图谱（Browser-use 能力图投影）。
 *
 * 作用：按主链 / 旁路 / 其它分栏展示能力节点；补跑验证通过标「补跑新增」。
 * 上游：summary.cfm.flow_graph。下游：摸路工作台展示。
 * 关联文档：PLAT-BU-CFM v1.2 · 工作台业务链路图谱。
 */
import { Box, Chip, Stack, Typography } from "@mui/material";

export type FlowGraphNode = {
  capability_id?: string;
  display?: string;
  role_in_flow?: string;
  priority?: string;
  status?: string;
  from_gap_run?: boolean;
  badge_zh?: string;
  evidence?: string;
};

export type FlowGraphEdge = {
  from?: string;
  to?: string;
  kind?: string;
};

export type FlowGraph = {
  nodes?: FlowGraphNode[];
  edges?: FlowGraphEdge[];
  lanes?: {
    main_chain?: FlowGraphNode[];
    side_op?: FlowGraphNode[];
    other?: FlowGraphNode[];
  };
  stats?: {
    total?: number;
    verified?: number;
    from_gap_run?: number;
    open_gap?: number;
  };
};

function nodeTone(n: FlowGraphNode): {
  bg: string;
  border: string;
  color: string;
} {
  if (n.from_gap_run || n.status === "verified_gap_run") {
    return { bg: "#ecfdf5", border: "#059669", color: "#065f46" };
  }
  if (n.status === "verified") {
    return { bg: "#eff6ff", border: "#2563eb", color: "#1e3a8a" };
  }
  if (n.status === "open_gap") {
    return { bg: "#fff7ed", border: "#ea580c", color: "#9a3412" };
  }
  if (n.status === "observed_only") {
    return { bg: "#f5f3ff", border: "#7c3aed", color: "#5b21b6" };
  }
  return { bg: "#f8fafc", border: "#cbd5e1", color: "#334155" };
}

function FlowNodeCard({ node }: { node: FlowGraphNode }) {
  const tone = nodeTone(node);
  return (
    <Box
      sx={{
        px: 1.5,
        py: 1.1,
        minWidth: 104,
        maxWidth: 160,
        borderRadius: 1.5,
        border: "2px solid",
        borderColor: tone.border,
        bgcolor: tone.bg,
        color: tone.color,
        position: "relative",
        boxShadow: node.from_gap_run ? "0 0 0 3px rgba(5,150,105,0.18)" : "none",
      }}
    >
      {node.badge_zh ? (
        <Chip
          size="small"
          label={node.badge_zh}
          sx={{
            position: "absolute",
            top: -10,
            right: -6,
            height: 20,
            fontSize: 11,
            fontWeight: 700,
            bgcolor: node.from_gap_run ? "#059669" : tone.border,
            color: "#fff",
          }}
        />
      ) : null}
      <Typography variant="body2" fontWeight={700} noWrap title={node.display}>
        {node.display || node.capability_id}
      </Typography>
      <Typography variant="caption" sx={{ opacity: 0.8 }} display="block" noWrap>
        {node.capability_id}
        {node.priority === "required" ? " · 必达" : ""}
      </Typography>
    </Box>
  );
}

function ChainRow({
  title,
  nodes,
  showArrows,
}: {
  title: string;
  nodes: FlowGraphNode[];
  showArrows?: boolean;
}) {
  if (!nodes.length) return null;
  return (
    <Box sx={{ mb: 2 }}>
      <Typography variant="caption" color="text.secondary" fontWeight={700} sx={{ mb: 1, display: "block" }}>
        {title}
      </Typography>
      <Stack
        direction="row"
        spacing={1}
        alignItems="center"
        flexWrap="wrap"
        useFlexGap
        sx={{ rowGap: 2 }}
      >
        {nodes.map((n, idx) => (
          <Stack key={String(n.capability_id)} direction="row" alignItems="center" spacing={1}>
            <FlowNodeCard node={n} />
            {showArrows && idx < nodes.length - 1 ? (
              <Typography sx={{ color: "text.disabled", fontWeight: 700, px: 0.5 }}>→</Typography>
            ) : null}
          </Stack>
        ))}
      </Stack>
    </Box>
  );
}

/** 按 edges 拓扑近似排序主链；无边则保持原序 */
function orderMainChain(nodes: FlowGraphNode[], edges: FlowGraphEdge[]): FlowGraphNode[] {
  if (!nodes.length) return [];
  const ids = new Set(nodes.map((n) => String(n.capability_id)));
  const succ = new Map<string, string[]>();
  const indeg = new Map<string, number>();
  for (const id of ids) indeg.set(id, 0);
  for (const e of edges) {
    const a = String(e.from || "");
    const b = String(e.to || "");
    if (!ids.has(a) || !ids.has(b)) continue;
    succ.set(a, [...(succ.get(a) || []), b]);
    indeg.set(b, (indeg.get(b) || 0) + 1);
  }
  const q = [...ids].filter((id) => (indeg.get(id) || 0) === 0);
  const ordered: string[] = [];
  while (q.length) {
    const id = q.shift()!;
    ordered.push(id);
    for (const n of succ.get(id) || []) {
      indeg.set(n, (indeg.get(n) || 0) - 1);
      if ((indeg.get(n) || 0) === 0) q.push(n);
    }
  }
  for (const id of ids) if (!ordered.includes(id)) ordered.push(id);
  const byId = new Map(nodes.map((n) => [String(n.capability_id), n]));
  return ordered.map((id) => byId.get(id)!).filter(Boolean);
}

export default function BusinessFlowGraphPanel({ graph }: { graph?: FlowGraph | null }) {
  if (!graph || !(graph.nodes || []).length) {
    return (
      <Box
        sx={{
          p: 3,
          borderRadius: 2,
          border: "1px dashed",
          borderColor: "divider",
          bgcolor: "grey.50",
          minHeight: 160,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Typography color="text.secondary">
          尚无业务链路图谱。完成摸路并对齐后，将按真实层能力自动生成。
        </Typography>
      </Box>
    );
  }

  const edges = graph.edges || [];
  const main = orderMainChain(graph.lanes?.main_chain || [], edges);
  const side = graph.lanes?.side_op || [];
  const other = graph.lanes?.other || [];
  const stats = graph.stats || {};

  return (
    <Box
      sx={{
        p: { xs: 2, md: 2.5 },
        borderRadius: 2,
        border: "1px solid",
        borderColor: "divider",
        bgcolor: "#fff",
        width: "100%",
      }}
    >
      <Stack
        direction={{ xs: "column", sm: "row" }}
        spacing={1}
        alignItems={{ sm: "center" }}
        justifyContent="space-between"
        sx={{ mb: 2 }}
      >
        <Box>
          <Typography variant="subtitle1" fontWeight={800}>
            业务链路图谱
          </Typography>
          <Typography variant="caption" color="text.secondary">
            来自能力图对齐结果 · 补跑验证通过的节点会标「补跑新增」并高亮
          </Typography>
        </Box>
        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
          <Chip size="small" label={`节点 ${stats.total ?? 0}`} />
          <Chip size="small" color="primary" label={`已验证 ${stats.verified ?? 0}`} />
          <Chip size="small" color="success" label={`补跑新增 ${stats.from_gap_run ?? 0}`} />
          <Chip size="small" color="warning" label={`缺口 ${stats.open_gap ?? 0}`} />
        </Stack>
      </Stack>

      <Stack direction="row" spacing={1.5} flexWrap="wrap" useFlexGap sx={{ mb: 2 }}>
        {[
          { label: "已验证", border: "#2563eb", bg: "#eff6ff" },
          { label: "补跑新增", border: "#059669", bg: "#ecfdf5" },
          { label: "开放缺口", border: "#ea580c", bg: "#fff7ed" },
          { label: "观察新增", border: "#7c3aed", bg: "#f5f3ff" },
        ].map((leg) => (
          <Stack key={leg.label} direction="row" spacing={0.75} alignItems="center">
            <Box
              sx={{
                width: 14,
                height: 14,
                borderRadius: 0.5,
                border: "2px solid",
                borderColor: leg.border,
                bgcolor: leg.bg,
              }}
            />
            <Typography variant="caption" color="text.secondary">
              {leg.label}
            </Typography>
          </Stack>
        ))}
      </Stack>

      <ChainRow title="主链路（main_chain）" nodes={main} showArrows />
      <ChainRow title="旁路操作（side_op）" nodes={side} />
      <ChainRow title="其它能力 / 提示项" nodes={other} />

      {edges.length ? (
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
          边关系：{edges.map((e) => `${e.from}→${e.to}`).join(" · ")}
        </Typography>
      ) : null}
    </Box>
  );
}
