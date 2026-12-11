/**
 * 功能业务流程图（UML 活动图形态）。
 * 作用：按核查/元数据结果渲染线性流程图；点选节点叠加编辑；可增删。
 * 上游：MapDetailWizard。下游：PUT/POST flow · suggest · verify。
 * 关联：架构落地-优化步骤-业务流A方案-描述输入与AI建议映射.md
 */
import { useEffect, useMemo, useRef, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import { postJson, putJson } from "../../../platform/apiClient";

type ConfirmDlg =
  | { kind: "delete"; nid: string; label: string }
  | { kind: "deleteSide"; sid: string; label: string }
  | { kind: "regenerate" }
  | { kind: "verify" };

type FlowSuggestCandidate = {
  op_id?: string;
  op_name?: string;
  score?: number;
  reason?: string;
};

type FlowNode = {
  id?: string;
  title?: string;
  description?: string;
  origin?: string;
  evidence_refs?: string[];
  user_description?: string;
  mapped_op_id?: string;
  ai_suggestion?: {
    candidates?: FlowSuggestCandidate[];
    engine?: string;
    suggested_at?: string;
  };
};

type FlowEdge = {
  from?: string;
  to?: string;
  kind?: string;
  origin?: string;
  evidence_refs?: string[];
};

export type BusinessFlow = {
  schema?: string;
  shape?: string;
  coverage?: string;
  status?: string;
  nodes?: FlowNode[];
  edges?: FlowEdge[];
  side_ops?: { id?: string; name?: string }[];
  classify_kind?: string;
  verify?: {
    last_result?: string;
    reasons?: string[];
    engine?: string;
    confirmed_by?: string;
  };
  sources_absent?: string[];
};

const OP_TITLE_ZH: Record<string, string> = {
  edit: "编辑",
  save: "保存",
  submit: "提交",
  audit: "审核",
  unaudit: "反审核",
  delete: "删除",
  remove: "删除",
  new: "新建",
  view: "查看",
  draft: "草稿",
  copy: "复制",
  close: "关闭",
  enable: "启用",
  disable: "禁用",
};

function flowStatusZh(status?: string): string {
  switch (status) {
    case "verified":
      return "已核查";
    case "rejected":
      return "已驳回";
    case "human_edited":
      return "已人工编辑";
    case "draft":
      return "草稿";
    case "not_applicable":
      return "无单据主链";
    default:
      return status || "未知";
  }
}

function stepTitleZh(n: FlowNode): string {
  if (n.user_description?.trim()) return n.user_description.trim();
  const raw = (n.title || "").trim();
  const idPart = (n.id || "").replace(/^op:/i, "").trim();
  const key = (raw || idPart).toLowerCase();
  if (OP_TITLE_ZH[key]) return OP_TITLE_ZH[key];
  if (n.mapped_op_id && OP_TITLE_ZH[n.mapped_op_id.toLowerCase()]) {
    return OP_TITLE_ZH[n.mapped_op_id.toLowerCase()];
  }
  return raw || idPart || "未命名";
}

function Terminal({ label }: { label: string }) {
  return (
    <Stack alignItems="center" spacing={0.5}>
      <Box
        sx={{
          width: 18,
          height: 18,
          borderRadius: "50%",
          bgcolor: "text.primary",
          border: "2px solid",
          borderColor: "background.paper",
          boxShadow: "0 0 0 2px",
          color: "text.primary",
        }}
      />
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
    </Stack>
  );
}

/** 脑图分支：竖脊连到这一支，箭头指向节点 */
function ChainStep({
  node,
  nid,
  active,
  linked,
  hasNext,
  nodeText,
  busy,
  onSelect,
  onDraft,
  onSave,
  onCancel,
  onRemove,
  onInsert,
}: {
  node: FlowNode;
  nid: string;
  active: boolean;
  linked: boolean;
  hasNext: boolean;
  nodeText: string;
  busy?: boolean;
  onSelect: () => void;
  onDraft: (text: string) => void;
  onSave: () => void;
  onCancel: () => void;
  onRemove: () => void;
  onInsert?: () => void;
}) {
  const human = node.origin === "human";
  return (
    <Box sx={{ width: "100%", maxWidth: 320 }}>
      <Box sx={{ position: "relative", mx: "auto", width: "fit-content", minWidth: 168 }}>
        <Box
          onClick={() => {
            if (!active) onSelect();
          }}
          sx={{
            minWidth: active ? 220 : 168,
            maxWidth: 280,
            px: active ? 1.25 : 2,
            py: active ? 1 : 1.25,
            borderRadius: 2,
            border: "2px solid",
            borderColor: active ? "primary.main" : human ? "warning.main" : "grey.700",
            bgcolor: active ? "primary.50" : human ? "warning.50" : "background.paper",
            cursor: active ? "default" : "pointer",
            textAlign: "center",
            boxShadow: active ? 2 : 0,
          }}
        >
          {active ? (
            <Stack spacing={0.75} onClick={(e) => e.stopPropagation()}>
              <TextField
                size="small"
                fullWidth
                autoFocus
                multiline
                maxRows={3}
                placeholder="这一步在办什么"
                value={nodeText}
                disabled={busy}
                onChange={(e) => onDraft(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Escape") onCancel();
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    onSave();
                  }
                }}
                sx={{ "& .MuiInputBase-root": { bgcolor: "background.paper", fontWeight: 600 } }}
              />
              <Button size="small" variant="contained" disabled={busy} onClick={onSave}>
                保存
              </Button>
            </Stack>
          ) : (
            <>
              <Typography fontWeight={700}>{human ? nodeText || "你加的动作" : stepTitleZh(node)}</Typography>
              {human ? (
                <Typography variant="caption" color="text.secondary" display="block">
                  {node.mapped_op_id ? "已对上元数据里的动作" : "你加的，核查时再对上"}
                </Typography>
              ) : null}
            </>
          )}
        </Box>
        <Tooltip title="去掉">
          <span>
            <IconButton
              size="small"
              aria-label="去掉"
              disabled={busy}
              onClick={(e) => {
                e.stopPropagation();
                onRemove();
              }}
              sx={{
                position: "absolute",
                top: -10,
                right: -10,
                width: 22,
                height: 22,
                bgcolor: "background.paper",
                border: "1px solid",
                borderColor: "divider",
              }}
            >
              ×
            </IconButton>
          </span>
        </Tooltip>
      </Box>
      {onInsert ? <InsertOnEdge disabled={busy} onClick={onInsert} /> : null}
      {hasNext ? <FlowArrow evidenced={linked} /> : null}
    </Box>
  );
}

function BranchElbow({ first, last }: { first: boolean; last: boolean }) {
  return (
    <Box sx={{ width: 44, alignSelf: "stretch", position: "relative", flexShrink: 0 }}>
      {!first ? (
        <Box sx={{ position: "absolute", left: 0, top: 0, height: "50%", width: 2, bgcolor: "primary.main" }} />
      ) : null}
      {!last ? (
        <Box sx={{ position: "absolute", left: 0, top: "50%", bottom: 0, width: 2, bgcolor: "primary.main" }} />
      ) : null}
      <Box
        sx={{
          position: "absolute",
          left: 0,
          right: 9,
          top: "50%",
          height: 2,
          bgcolor: "primary.main",
          transform: "translateY(-1px)",
        }}
      />
      <Box
        sx={{
          position: "absolute",
          right: 0,
          top: "50%",
          transform: "translateY(-50%)",
          borderTop: "6px solid transparent",
          borderBottom: "6px solid transparent",
          borderLeft: "8px solid",
          borderLeftColor: "primary.main",
        }}
      />
    </Box>
  );
}

function FlowArrow({ evidenced }: { evidenced?: boolean }) {
  return (
    <Stack alignItems="center" sx={{ py: 0.25 }}>
      <Box
        sx={{
          width: 2,
          height: 16,
          bgcolor: evidenced ? "primary.main" : "grey.400",
        }}
      />
      <Box
        sx={{
          width: 0,
          height: 0,
          borderLeft: "6px solid transparent",
          borderRight: "6px solid transparent",
          borderTop: "8px solid",
          borderTopColor: evidenced ? "primary.main" : "grey.400",
        }}
      />
    </Stack>
  );
}

function InsertOnEdge({
  disabled,
  onClick,
}: {
  disabled?: boolean;
  onClick: () => void;
}) {
  return (
    <Stack alignItems="center" sx={{ position: "relative", height: 28, justifyContent: "center" }}>
      <Tooltip title="在此插入步骤">
        <span>
          <IconButton
            size="small"
            aria-label="在此插入步骤"
            disabled={disabled}
            onClick={onClick}
            sx={{
              width: 24,
              height: 24,
              bgcolor: "background.paper",
              border: "1px solid",
              borderColor: "primary.light",
              color: "primary.main",
              fontSize: 16,
              zIndex: 1,
              "&:hover": { bgcolor: "primary.50" },
            }}
          >
            +
          </IconButton>
        </span>
      </Tooltip>
    </Stack>
  );
}

type ProfileLite = { business_flow?: BusinessFlow };

export function BusinessFlowDiagram({
  projectId,
  nodeId,
  flow,
  rootTitle,
  ops: _ops,
  busy,
  onRefreshNode,
}: {
  projectId: string;
  nodeId: string;
  flow?: BusinessFlow;
  /** 脑图根节点：当前功能名 */
  rootTitle?: string;
  /** 本叶 FormOperation；匹配在核查确认时由后端使用 */
  ops?: { id?: string; name?: string }[];
  busy?: boolean;
  onRefreshNode: () => Promise<void>;
}) {
  const [local, setLocal] = useState<BusinessFlow | null>(flow || null);
  const [msg, setMsg] = useState("");
  const [working, setWorking] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draftText, setDraftText] = useState<Record<string, string>>({});
  const [confirmDlg, setConfirmDlg] = useState<ConfirmDlg | null>(null);
  const cardRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setLocal(flow || null);
    setSelectedId(null);
  }, [flow, nodeId]);

  const current = local || flow;
  const nodes = current?.nodes || [];
  const edges = current?.edges || [];
  const status = current?.status || "draft";
  const verify = current?.verify;
  const hasEdges = edges.length > 0;
  const humanNodes = nodes.filter((n) => n.origin === "human");
  /** 有惯序边才把节点当主链；无边时系统节点不当流程步骤 */
  const chainNodes = hasEdges ? nodes : humanNodes;
  const sideOps =
    (current?.side_ops && current.side_ops.length > 0
      ? current.side_ops
      : !hasEdges
        ? nodes
            .filter((n) => n.origin !== "human")
            .map((n) => ({
              id: (n.id || "").replace(/^op:/i, ""),
              name: n.title || n.id,
            }))
        : []) || [];
  const hasNodes = nodes.length > 0;
  /** 没有链、没有并列动作、也没有人补的节点 */
  const noBillQuiet = !hasEdges && sideOps.length === 0 && humanNodes.length === 0;
  const edgePair = useMemo(() => {
    const s = new Set<string>();
    for (const e of edges) {
      if (e.from && e.to) s.add(`${e.from}->${e.to}`);
    }
    return s;
  }, [edges]);

  function buildBase(): BusinessFlow {
    const base: BusinessFlow = {
      schema: "arw.business_flow.v1",
      status: "human_edited",
      nodes: [...nodes],
      edges: [...(current?.edges || [])],
      side_ops: [...(current?.side_ops || [])],
      sources_absent: current?.sources_absent || [],
      verify: { last_result: "pending", reasons: [], engine: "deterministic_v1" },
    };
    const shape = (current?.shape || "").trim();
    const coverage = (current?.coverage || "").trim();
    if (shape) base.shape = shape;
    if (coverage) base.coverage = coverage;
    return base;
  }

  async function persist(next: BusinessFlow, note?: string): Promise<boolean> {
    setWorking(true);
    setMsg("");
    try {
      const r = await putJson<{ structure?: { profile?: ProfileLite } }>(
        `/api/v1/projects/${projectId}/nodes/${nodeId}/flow`,
        next,
      );
      if (r.code !== "ARW_OK") throw new Error(`${r.code}: ${r.message}`);
      const refreshed = r.data?.structure?.profile?.business_flow;
      setLocal(refreshed || { ...next, status: "human_edited" });
      setMsg(note || "已保存 · 改完后请「核查确认」");
      await onRefreshNode();
      return true;
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
      return false;
    } finally {
      setWorking(false);
    }
  }

  function insertAfterId(afterId: string | null) {
    const base = buildBase();
    const id = `op:Human${Date.now() % 100000}`;
    const list = base.nodes || [];
    let at = 0;
    if (afterId) {
      const idx = list.findIndex((n) => n.id === afterId);
      at = idx < 0 ? list.length : idx + 1;
    }
    list.splice(at, 0, {
      id,
      title: "",
      user_description: "",
      description: "human",
      origin: "human",
      evidence_refs: [],
    });
    base.nodes = list;
    setSelectedId(id);
    setDraftText((d) => ({ ...d, [id]: "" }));
    void persist(base, "已插入节点 · 在图上填写业务意图");
  }

  function askRemoveSide(sid: string, label: string) {
    setConfirmDlg({ kind: "deleteSide", sid, label });
  }

  function doRemoveSide(sid: string) {
    const base = buildBase();
    const before = base.side_ops?.length || 0;
    base.side_ops = (base.side_ops || []).filter((s) => (s.id || "") !== sid);
    if ((base.side_ops?.length || 0) === before && !hasEdges) {
      base.nodes = (base.nodes || []).filter((n) => {
        const id = n.id || "";
        const bare = id.replace(/^op:/i, "");
        return id !== sid && bare !== sid;
      });
    }
    void persist(base, "已去掉这个动作 · 改完后请核查确认");
  }

  function askRemoveNode(nid: string) {
    const target = nodes.find((n) => n.id === nid);
    if (!target) return;
    setConfirmDlg({ kind: "delete", nid, label: stepTitleZh(target) });
  }

  function doRemoveNode(nid: string) {
    const base = buildBase();
    base.nodes = (base.nodes || []).filter((n) => n.id !== nid);
    base.edges = (base.edges || []).filter((e) => e.from !== nid && e.to !== nid);
    if (selectedId === nid) setSelectedId(null);
    void persist(base, "已删除节点 · 请核查确认");
  }

  async function saveSelectedIntent(): Promise<boolean> {
    if (!selectedId) return false;
    const text = (draftText[selectedId] ?? "").trim();
    if (!text) {
      setMsg("请填写业务意图后再保存");
      return false;
    }
    const base = buildBase();
    base.nodes = (base.nodes || []).map((n) => {
      if (n.id !== selectedId) return n;
      return {
        ...n,
        // 编辑即业务意图：交由「核查确认」再匹配元数据
        origin: "human",
        user_description: text,
        title: text,
        mapped_op_id: undefined,
        ai_suggestion: undefined,
        evidence_refs: [],
      };
    });
    return persist(base, "业务意图已保存 · 全部改完后点「核查确认」匹配并校验");
  }

  async function runEnsure(opts?: { quiet?: boolean }) {
    setWorking(true);
    if (!opts?.quiet) setMsg("");
    try {
      const r = await postJson<{
        business_flow?: BusinessFlow;
        injectable?: boolean;
        ops_refreshed?: boolean;
      }>(`/api/v1/projects/${projectId}/nodes/${nodeId}/flow/ensure`, {});
      if (r.code !== "ARW_OK") throw new Error(`${r.code}: ${r.message}`);
      setLocal(r.data?.business_flow || null);
      setSelectedId(null);
      if (!opts?.quiet) {
        const shape = r.data?.business_flow?.shape;
        setMsg(
          r.data?.injectable
            ? `已从元数据生成并核查通过${r.data?.ops_refreshed ? "（已补抽）" : ""}`
            : shape === "no_bill_flow"
              ? (r.data?.business_flow?.side_ops || []).length
                ? "已列出这个功能下面的动作，它们没有先后顺序"
                : "元数据里没有提交、审核这类过程，也没有可列出的动作"
              : "已生成流程图 · 可点节点编辑后核查",
        );
      }
      await onRefreshNode();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setWorking(false);
    }
  }

  function askEnsureWithConfirm() {
    setConfirmDlg({ kind: "regenerate" });
  }

  function onConfirmOk() {
    const dlg = confirmDlg;
    setConfirmDlg(null);
    if (!dlg) return;
    if (dlg.kind === "delete") doRemoveNode(dlg.nid);
    else if (dlg.kind === "deleteSide") doRemoveSide(dlg.sid);
    else if (dlg.kind === "verify") void runVerify();
    else void runEnsure();
  }

  async function runVerify() {
    if (selectedId) {
      const text = (draftText[selectedId] ?? "").trim();
      if (!text) {
        setMsg("请先填写正在编辑的这一步，或点取消后再核查确认");
        return;
      }
      const saved = await saveSelectedIntent();
      if (!saved) return;
      setSelectedId(null);
    }
    setWorking(true);
    setMsg("");
    try {
      const r = await postJson<{
        business_flow?: BusinessFlow;
        injectable?: boolean;
      }>(`/api/v1/projects/${projectId}/nodes/${nodeId}/flow/verify`, {});
      if (r.code !== "ARW_OK") throw new Error(`${r.code}: ${r.message}`);
      setLocal(r.data?.business_flow || null);
      const reasons = r.data?.business_flow?.verify?.reasons || [];
      const noBill = reasons.length === 1 && reasons[0] === "no_bill_lifecycle";
      setMsg(
        noBill
          ? "已核查：这个功能没有提交、审核这类办事顺序，不能当成可注入的业务流。列出的动作仍保留。"
          : r.data?.injectable
            ? "意图已匹配并核查通过 · 可注入待命/真逆向"
            : `匹配/核查未通过：${reasons.join("；") || "见 reasons"}`,
      );
      await onRefreshNode();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setWorking(false);
    }
  }

  return (
    <Box
      ref={cardRef}
      sx={{
        p: 2,
        border: "1px solid",
        borderColor: "divider",
        borderRadius: 1,
        bgcolor: "background.paper",
        position: "relative",
        overflow: "hidden",
        width: "100%",
        boxSizing: "border-box",
      }}
    >
      <Typography fontWeight={700} gutterBottom>
        功能业务流程图
      </Typography>
      {noBillQuiet ? (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          元数据里没有提交、审核这类办事过程，也没有可列出的动作，所以这里没有图。
        </Typography>
      ) : hasEdges ? (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          有箭头的是办事顺序。没有箭头的是可以单独做的事，和顺序的起点并列。点步骤可改这一步在办什么，改完点保存；全部改完再点核查确认。
        </Typography>
      ) : (
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          下面是这个功能里可以做的事，没有先后顺序。可以加，也可以删。改完后点「核查确认」。
        </Typography>
      )}

      {noBillQuiet ? null : (
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1.5 }} flexWrap="wrap">
        <Chip
          size="small"
          color={
            status === "verified" && hasEdges
              ? "success"
              : status === "rejected"
                ? "error"
                : "default"
          }
          label={
            status === "verified" && hasEdges
              ? "已核查"
              : status === "verified"
                ? "无顺序 · 不能注入"
                : !hasEdges && status === "not_applicable" && verify?.confirmed_by === "human"
                  ? "无单据主链"
                  : !hasEdges &&
                      status !== "human_edited" &&
                      status !== "rejected" &&
                      (status === "draft" ||
                        status === "not_applicable" ||
                        verify?.last_result === "pending")
                    ? "待核查"
                    : flowStatusZh(status)
          }
          sx={{ cursor: "default" }}
        />
        <Typography variant="caption" color="text.secondary">
          {hasEdges
            ? `单据主链 · ${chainNodes.length} 步`
            : "未抽出单据惯序主链"}
        </Typography>
      </Stack>
      )}

      {noBillQuiet ? null : !hasNodes && sideOps.length === 0 ? (
        <Stack spacing={1} sx={{ mb: 1 }}>
          <Typography variant="body2" color="text.secondary">
            尚未生成流程图。
          </Typography>
          <Button
            size="small"
            variant="contained"
            disabled={busy || working}
            onClick={() => void runEnsure()}
          >
            从元数据生成流程图
          </Button>
        </Stack>
      ) : (
        <Box
          sx={{
            py: 3,
            px: 2,
            mb: 1.5,
            borderRadius: 2,
            bgcolor: "grey.50",
            border: "1px solid",
            borderColor: "divider",
            display: "flex",
            flexDirection: "column",
            alignItems: "stretch",
          }}
        >
          <Box sx={{ overflowX: "auto", display: "flex", justifyContent: "center" }}>
          <Box sx={{ display: "flex", alignItems: "center", width: "fit-content", mx: "auto" }}>
            <Box
              sx={{
                flexShrink: 0,
                px: 2.25,
                py: 1.35,
                borderRadius: 2,
                bgcolor: "primary.main",
                color: "primary.contrastText",
                fontWeight: 800,
                fontSize: "1.05rem",
                textAlign: "center",
              }}
            >
              {rootTitle || "本功能"}
            </Box>
            <Box sx={{ width: 28, height: 2, bgcolor: "primary.main", flexShrink: 0 }} />
            <Box sx={{ display: "flex", flexDirection: "column" }}>
              {hasEdges ? (
                <Box sx={{ display: "flex", alignItems: "stretch" }}>
                  <BranchElbow first last={sideOps.length === 0} />
                  <Stack alignItems="center">
                    <Terminal label="开始" />
                    <InsertOnEdge disabled={busy || working} onClick={() => insertAfterId(null)} />
                    <FlowArrow evidenced />
                    {chainNodes.map((n, i) => {
                      const nid = n.id || `idx-${i}`;
                      const next = chainNodes[i + 1];
                      const linked = Boolean(next && edgePair.has(`${n.id}->${next.id}`));
                      return (
                        <ChainStep
                          key={nid}
                          node={n}
                          nid={nid}
                          active={selectedId === nid}
                          linked={linked}
                          hasNext={Boolean(next)}
                          nodeText={
                            draftText[nid] ??
                            n.user_description ??
                            (n.origin === "human" ? "" : stepTitleZh(n))
                          }
                          busy={busy || working}
                          onSelect={() => {
                            setSelectedId(nid);
                            setDraftText((d) => ({
                              ...d,
                              [nid]: d[nid] ?? n.user_description ?? (n.origin === "human" ? "" : stepTitleZh(n)),
                            }));
                          }}
                          onDraft={(text) => setDraftText((d) => ({ ...d, [nid]: text }))}
                          onSave={() => void saveSelectedIntent().then(() => setSelectedId(null))}
                          onCancel={() => setSelectedId(null)}
                          onRemove={() => askRemoveNode(nid)}
                          onInsert={() => insertAfterId(n.id || null)}
                        />
                      );
                    })}
                    <FlowArrow evidenced />
                    <Terminal label="结束" />
                  </Stack>
                </Box>
              ) : null}
              {sideOps.map((s, i) => {
                const label =
                  OP_TITLE_ZH[(s.id || s.name || "").toLowerCase()] || s.name || s.id || "动作";
                const first = !hasEdges && i === 0;
                const last = i === sideOps.length - 1 && (hasEdges || humanNodes.length === 0);
                return (
                  <Box key={s.id || label} sx={{ display: "flex", alignItems: "stretch" }}>
                    <BranchElbow first={first} last={last} />
                    <Stack direction="row" spacing={0.5} alignItems="center" sx={{ py: 0.85 }}>
                    <Box
                      sx={{
                        px: 2,
                        py: 1,
                        borderRadius: 2,
                        border: "2px solid",
                        borderColor: "grey.700",
                        bgcolor: "background.paper",
                        fontWeight: 700,
                      }}
                    >
                      {label}
                    </Box>
                    <Tooltip title="去掉这个动作">
                      <span>
                        <IconButton
                          size="small"
                          aria-label="去掉这个动作"
                          disabled={busy || working}
                          onClick={() => askRemoveSide(s.id || "", label)}
                        >
                          ×
                        </IconButton>
                      </span>
                    </Tooltip>
                    </Stack>
                  </Box>
                );
              })}
              {!hasEdges
                ? humanNodes.map((n, i) => {
                    const nid = n.id || `h-${i}`;
                    const first = sideOps.length === 0 && i === 0;
                    const last = i === humanNodes.length - 1;
                    return (
                      <Box key={nid} sx={{ display: "flex", alignItems: "stretch" }}>
                        <BranchElbow first={first} last={last} />
                        <ChainStep
                          node={n}
                          nid={nid}
                          active={selectedId === nid}
                          linked={false}
                          hasNext={false}
                          nodeText={draftText[nid] ?? n.user_description ?? ""}
                          busy={busy || working}
                          onSelect={() => {
                            setSelectedId(nid);
                            setDraftText((d) => ({ ...d, [nid]: d[nid] ?? n.user_description ?? "" }));
                          }}
                          onDraft={(text) => setDraftText((d) => ({ ...d, [nid]: text }))}
                          onSave={() => void saveSelectedIntent().then(() => setSelectedId(null))}
                          onCancel={() => setSelectedId(null)}
                          onRemove={() => askRemoveNode(nid)}
                        />
                      </Box>
                    );
                  })
                : null}
            </Box>
          </Box>
          </Box>
          <Stack alignItems="center" sx={{ mt: 2, width: "100%" }}>
            <Button
              size="small"
              variant="text"
              disabled={busy || working}
              onClick={() => insertAfterId(null)}
            >
              + 加一个功能
            </Button>
          </Stack>
        </Box>
      )}

      {!noBillQuiet ? (
        <Stack
          direction="row"
          spacing={1.5}
          flexWrap="wrap"
          useFlexGap
          justifyContent="center"
          sx={{ mb: 0.5, width: "100%" }}
        >
          <Button
            variant="contained"
            disabled={busy || working}
            onClick={() => setConfirmDlg({ kind: "verify" })}
          >
            核查确认
          </Button>
          <Button variant="outlined" disabled={busy || working} onClick={() => askEnsureWithConfirm()}>
            从元数据重新生成
          </Button>
        </Stack>
      ) : null}

      {verify?.last_result === "fail" &&
      (verify.reasons || []).some((r) => r !== "no_bill_lifecycle") ? (
        <Alert severity="error" sx={{ mt: 1 }}>
          核查失败：{(verify.reasons || []).join("；")}
        </Alert>
      ) : null}
      {msg ? (
        <Typography variant="body2" color="primary.main" display="block" sx={{ mt: 1 }}>
          {msg}
        </Typography>
      ) : null}

      <Dialog
        open={Boolean(confirmDlg)}
        onClose={() => setConfirmDlg(null)}
        disablePortal
        container={cardRef.current}
        aria-labelledby="flow-confirm-title"
        sx={{
          position: "absolute",
          inset: 0,
          "& .MuiBackdrop-root": { position: "absolute", inset: 0 },
          "& .MuiDialog-container": {
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          },
        }}
        PaperProps={{ sx: { m: 0, maxWidth: 360, width: "calc(100% - 32px)" } }}
      >
        <DialogTitle id="flow-confirm-title" sx={{ pb: 1 }}>
          {confirmDlg?.kind === "regenerate"
            ? "从元数据重新生成"
            : confirmDlg?.kind === "verify"
              ? "核查确认"
              : "去掉这一项"}
        </DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            {confirmDlg?.kind === "regenerate"
              ? "按元数据重新列出来。你在图上改过、加过的内容会被盖掉。确定继续？"
              : confirmDlg?.kind === "verify"
                ? "按这一张图做核查。有办事顺序的会对照元数据校验；没有提交、审核顺序的，会标明不能当成可注入的业务流。确定继续？"
                : `确定去掉「${confirmDlg?.kind === "delete" || confirmDlg?.kind === "deleteSide" ? confirmDlg.label : ""}」？`}
          </Typography>
        </DialogContent>
        <DialogActions sx={{ px: 2, pb: 1.5 }}>
          <Button size="small" onClick={() => setConfirmDlg(null)}>
            取消
          </Button>
          <Button
            size="small"
            variant="contained"
            color={confirmDlg?.kind === "delete" || confirmDlg?.kind === "deleteSide" ? "error" : "primary"}
            onClick={onConfirmOk}
            disabled={busy || working}
          >
            确定
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}
