/**
 * Browser-use 摸路工作台（唯一执行面）。
 *
 * 作用：先验核验 → 启动摸路 → 业务链路图谱 → 一键补跑（新增标出）→ 确认 → 继续逆向。
 * 上游：功能地图逆向门禁 redirect；路由 /projects/:id/browser-explore?node=。
 * 下游：browser-explore gate/brief/jobs/summary · projects reverse。
 * 关联文档：FD-BU-UPSTREAM-v1.0.2 §10.2 · PLAT-BU-CFM v1.2。
 * 封存：BROWSER_USE_SEALED=true 时本页仅展示封存说明，不跑摸路（代码保留）。
 */
import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  Alert,
  Backdrop,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  LinearProgress,
  Paper,
  Stack,
  Typography,
} from "@mui/material";
import { Link as RouterLink, useNavigate, useParams, useSearchParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, postJson } from "../../../platform/apiClient";
import { BROWSER_USE_SEALED } from "../browserUseSeal";
import BusinessFlowGraphPanel, {
  type FlowGraph,
} from "../components/BusinessFlowGraphPanel";

type Gate = {
  qualified?: boolean;
  reasons?: string[];
  reasons_zh?: string[];
  q_bits?: Record<string, boolean>;
  q_bits_zh?: Record<string, { ok?: boolean; label?: string }>;
};

type BriefPreview = {
  brief?: {
    gaps?: string[];
    start_url?: string | null;
    expect_intents?: string[];
    expect_controls?: string[];
    hints?: string[];
  };
};

type ExploreJob = {
  job_id?: string;
  status?: string;
  error_code?: string | null;
  phase?: string;
  note?: string | null;
  message_zh?: string | null;
};

type IntentCoverage = {
  intent?: string;
  label?: string;
  ok?: boolean;
};

type Summary = {
  node_name?: string;
  function_name?: string;
  module_name?: string;
  gate?: Gate;
  prior_compare_summary?: {
    status?: string;
    status_zh?: string;
    conflicts?: { expect?: string; detail?: string; kind?: string }[];
    conflicts_zh?: string[];
    matched_zh?: string[];
    skipped_reason?: string | null;
    conflicts_count?: number;
    matched_count?: number;
  } | null;
  trace_summary?: {
    status?: string;
    status_zh?: string;
    success?: boolean;
    success_zh?: string;
    job_id?: string;
    function_name?: string;
    module_name?: string;
    ok_intents?: string[];
    ok_intents_zh?: string[];
    intent_coverage?: IntentCoverage[];
    controls_count?: number;
  } | null;
  /** 能力图分层摘要：与 L1.qualified 三口径分离 */
  cfm?: {
    compile_status?: string;
    coverage_real?: number | null;
    hit_ai?: number | null;
    open_gaps?: number;
    real_count?: number;
    verified_count?: number;
    ai_count?: number;
    l1_qualified?: boolean;
    dir?: string;
    open_gap_items?: {
      gap_id?: string;
      capability_id?: string;
      display?: string;
      priority?: string;
      origin?: string;
      schedule_state?: string;
    }[];
    gap_batch?: {
      batch_id?: string;
      status?: string;
      mode?: string;
      pool_k?: number;
      write_affinity?: boolean;
      truncated?: boolean;
      repair_reason?: string;
      queued?: number;
      pending?: number;
      running?: number;
      done_like?: number;
      active_job_id?: string;
      active_gap_id?: string;
      active_display?: string;
      active_slot_id?: string;
    } | null;
    gap_verdict?: {
      batch_id?: string;
      judged_at?: string;
      stale?: boolean;
      superseded_by?: string;
      needs_repair?: boolean;
      summary?: {
        confirmed_gap?: number;
        cleared?: number;
        inconclusive?: number;
        skipped_no_block?: number;
      };
      list_trustworthiness?: {
        confirmed_rate?: number | null;
        note_zh?: string;
      };
      items?: {
        gap_id?: string;
        display?: string;
        verdict?: string;
        reason_zh?: string;
      }[];
    } | null;
    flow_graph?: FlowGraph | null;
  } | null;
};

function SectionCard(props: {
  title: string;
  step?: string;
  action?: ReactNode;
  children: ReactNode;
  sx?: object;
}) {
  return (
    <Paper
      elevation={0}
      sx={{
        p: { xs: 2, md: 2.5 },
        borderRadius: 2,
        border: "1px solid",
        borderColor: "divider",
        height: "100%",
        ...props.sx,
      }}
    >
      <Stack
        direction="row"
        spacing={1}
        alignItems="center"
        justifyContent="space-between"
        sx={{ mb: 1.5 }}
      >
        <Stack direction="row" spacing={1} alignItems="center">
          {props.step ? (
            <Chip size="small" label={props.step} color="primary" variant="outlined" />
          ) : null}
          <Typography variant="subtitle1" fontWeight={800}>
            {props.title}
          </Typography>
        </Stack>
        {props.action}
      </Stack>
      {props.children}
    </Paper>
  );
}

const INTENT_ZH: Record<string, string> = {
  read: "查询",
  create: "新建",
  update: "修改",
  delete: "删除",
};

function exploreJobErrorZh(job: ExploreJob): string {
  if (job.message_zh) return job.message_zh;
  const note = String(job.note || "");
  const code = String(job.error_code || "");
  if (
    /ModelRateLimitError|status_code:\s*429|使用上限|1308/i.test(note) ||
    /使用上限/.test(note)
  ) {
    const tip = note.includes("已达到")
      ? note.slice(note.indexOf("已达到")).replace(/['"})\]]+$/g, "")
      : note;
    return `大模型限流：${tip || "额度已用尽"}。请等待重置或更换模型/密钥后再启动摸路。`;
  }
  const map: Record<string, string> = {
    explore_agent_failed: "摸路 Agent 执行失败",
    llm_unavailable: "大模型不可用，请检查 .env 模型/地址/密钥",
    infra_cdp_unavailable: "本机调试浏览器（CDP）连不上",
    explore_cdp_busy: "调试浏览器正被占用",
    explore_feature_off: "Browser-use 摸路已关闭",
    explore_cancelled: "摸路已取消",
  };
  const base = map[code] || (code ? `摸路失败（${code}）` : "摸路失败");
  return note ? `${base}。详情：${note.slice(0, 360)}` : base;
}

function phaseZh(phase?: string | null): string {
  const p = String(phase || "").toLowerCase();
  const map: Record<string, string> = {
    queued: "排队中",
    spawning: "拉起执行进程",
    worker_started: "执行进程已启动",
    enter: "进入系统 / 登录",
    enumerate: "枚举控件",
    crud: "增删改查摸路",
    finished: "收尾落盘",
    worker_exception: "执行异常",
  };
  return map[p] || (phase ? String(phase) : "准备中");
}

/** 主摸路阶段近似进度（无批次时的总进度条） */
function mainExploreProgressPct(phase?: string | null, starting?: boolean): number {
  if (starting) return 4;
  const p = String(phase || "").toLowerCase();
  const order = [
    "queued",
    "spawning",
    "worker_started",
    "enter",
    "enumerate",
    "crud",
    "finished",
  ];
  const idx = order.indexOf(p);
  if (idx < 0) return 8;
  return Math.min(96, Math.round(((idx + 1) / order.length) * 100));
}

export default function BrowserExploreWorkbenchPage() {
  const { id } = useParams();
  const [sp] = useSearchParams();
  const nodeId = sp.get("node") || "";
  const navigate = useNavigate();

  const [msg, setMsg] = useState("");
  const [gate, setGate] = useState<Gate | null>(null);
  const [brief, setBrief] = useState<BriefPreview["brief"] | null>(null);
  const [job, setJob] = useState<ExploreJob | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [starting, setStarting] = useState(false);
  const [dataConfirmed, setDataConfirmed] = useState(false);
  const [continuing, setContinuing] = useState(false);
  const [gapBatchRunning, setGapBatchRunning] = useState(false);
  const [submitStuck, setSubmitStuck] = useState(false);
  /** 用户点「取消锁屏」后解除蒙层；新开摸路/补跑时清零 */
  const [overlayDismissed, setOverlayDismissed] = useState(false);
  const [cancellingOverlay, setCancellingOverlay] = useState(false);
  /** 用户主动终止后，禁止自动衔接下一条补跑 Job */
  const [userStoppedExplore, setUserStoppedExplore] = useState(false);
  type ConfirmKind = "reexplore" | "cancelLock" | "gapBatch" | null;
  const [confirmKind, setConfirmKind] = useState<ConfirmKind>(null);

  const functionName = useMemo(() => {
    return (
      summary?.function_name ||
      summary?.trace_summary?.function_name ||
      summary?.node_name ||
      ""
    );
  }, [summary]);

  const exploring = useMemo(() => {
    const st = String(job?.status || "");
    return starting || st === "running" || st === "queued";
  }, [job?.status, starting]);

  const showExploreOverlay = exploring && !overlayDismissed;

  const gapBatch = summary?.cfm?.gap_batch;
  const batchActive =
    gapBatchRunning ||
    String(gapBatch?.status || "") === "running" ||
    Boolean(gapBatch?.active_gap_id);

  const overlayProgress = useMemo(() => {
    const total = Number(gapBatch?.queued || 0);
    const done = Number(gapBatch?.done_like || 0);
    if (batchActive && total > 0) {
      const runningN = Number(gapBatch?.running || 0);
      const pct = Math.min(99, Math.round(((done + (runningN > 0 ? 0.35 : 0)) / total) * 100));
      return {
        mode: "batch" as const,
        pct: Math.max(2, pct),
        label: `总进度 ${done}/${total}${runningN > 0 ? "（含进行中）" : ""}`,
      };
    }
    const pct = mainExploreProgressPct(job?.phase, starting && !job?.job_id);
    return {
      mode: "main" as const,
      pct,
      label: `总进度 ${pct}%`,
    };
  }, [
    batchActive,
    gapBatch?.done_like,
    gapBatch?.queued,
    gapBatch?.running,
    job?.job_id,
    job?.phase,
    starting,
  ]);

  const overlayCurrentGapZh = useMemo(() => {
    if (batchActive) {
      const name =
        gapBatch?.active_display ||
        gapBatch?.active_gap_id ||
        (starting && !job?.job_id ? "正在提交补跑任务…" : null);
      if (name) return `正在摸的缺口：${name}`;
      return "正在摸的缺口：等待下一条…";
    }
    return `当前阶段：${
      starting && !job?.job_id
        ? submitStuck
          ? "提交已超过 8 秒仍无返回——多半是后端卡住"
          : "正在提交摸路任务…"
        : phaseZh(job?.phase)
    }`;
  }, [
    batchActive,
    gapBatch?.active_display,
    gapBatch?.active_gap_id,
    job?.job_id,
    job?.phase,
    starting,
    submitStuck,
  ]);

  /** 摸路已完成并渲染了结果（可人工确认；不强制合格） */
  const hasCompletedResult = Boolean(
    summary?.trace_summary &&
      String(summary.trace_summary.status || "") === "completed" &&
      summary.trace_summary.success === true,
  );

  const hasPriorResult = Boolean(summary?.trace_summary);

  const refreshGate = useCallback(async () => {
    if (!id || !nodeId) return;
    const r = await getJson<Gate & { node_name?: string }>(
      `/api/v1/projects/${id}/nodes/${nodeId}/browser-explore/gate`,
    );
    if (r.code !== "ARW_OK") {
      setMsg(`${r.code}: ${r.message}`);
      return;
    }
    setGate(r.data);
  }, [id, nodeId]);

  const refreshBrief = useCallback(async () => {
    if (!id || !nodeId) return;
    const r = await getJson<BriefPreview>(
      `/api/v1/projects/${id}/nodes/${nodeId}/browser-explore/brief-preview`,
    );
    if (r.code !== "ARW_OK") {
      setMsg(`${r.code}: ${r.message}`);
      return;
    }
    setBrief(r.data?.brief || null);
  }, [id, nodeId]);

  const refreshSummary = useCallback(async () => {
    if (!id || !nodeId) return null;
    const r = await getJson<Summary>(
      `/api/v1/projects/${id}/nodes/${nodeId}/browser-explore/summary`,
    );
    if (r.code !== "ARW_OK") return null;
    setSummary(r.data);
    if (r.data?.gate) setGate(r.data.gate);
    return r.data;
  }, [id, nodeId]);

  useEffect(() => {
    if (BROWSER_USE_SEALED) return;
    if (!nodeId) {
      setMsg("缺少 node 查询参数（须锁定功能叶）");
      return;
    }
    setDataConfirmed(false);
    void (async () => {
      await refreshBrief();
      await refreshGate();
      await refreshSummary();
    })();
  }, [nodeId, refreshBrief, refreshGate, refreshSummary]);

  useEffect(() => {
    if (BROWSER_USE_SEALED) return;
    if (!job?.job_id) return;
    const st = String(job.status || "");
    if (!["running", "queued"].includes(st)) return;
    const t = window.setInterval(() => {
      void (async () => {
        const r = await getJson<ExploreJob>(`/api/v1/browser-explore/jobs/${job.job_id}`);
        if (r.code === "ARW_OK" && r.data) {
          setJob(r.data);
          // 补跑中刷新 summary，供总进度条 / 当前缺口展示
          if (gapBatchRunning) {
            await refreshSummary();
          }
          if (!["running", "queued"].includes(String(r.data.status || ""))) {
            const s = await refreshSummary();
            await refreshGate();
            setDataConfirmed(false);
            setOverlayDismissed(false);
            const batchSt = s?.cfm?.gap_batch?.status;
            const nextJob = s?.cfm?.gap_batch?.active_job_id;
            // 一键批次会在服务端串行启下一条：切换轮询目标（用户主动终止则不跟）
            if (
              !userStoppedExplore &&
              batchSt === "running" &&
              nextJob &&
              nextJob !== job.job_id
            ) {
              setJob({ job_id: nextJob, status: "running" });
              setGapBatchRunning(true);
              setOverlayDismissed(false);
              setMsg(
                `一键补跑继续：${s?.cfm?.gap_batch?.active_display || s?.cfm?.gap_batch?.active_gap_id || nextJob}`,
              );
              return;
            }
            if (userStoppedExplore && batchSt === "running") {
              setGapBatchRunning(false);
              setMsg("已按你的确认停止跟跑后续缺口；若服务端仍启动了下一条，可在摘要中查看。");
            }
            const pending = s?.cfm?.gap_batch?.pending ?? 0;
            const runningN = s?.cfm?.gap_batch?.running ?? 0;
            if (batchSt === "completed" || (pending === 0 && runningN === 0)) {
              setGapBatchRunning(false);
              if (s?.cfm?.gap_verdict?.summary) {
                const vs = s.cfm.gap_verdict.summary;
                setMsg(
                  `缺口清单结案：属实 ${vs.confirmed_gap ?? 0} · 清除 ${vs.cleared ?? 0} · 未决 ${vs.inconclusive ?? 0}`,
                );
              }
            }
          }
        }
      })();
    }, 1200);
    return () => window.clearInterval(t);
  }, [
    gapBatchRunning,
    job?.job_id,
    job?.status,
    refreshGate,
    refreshSummary,
    userStoppedExplore,
  ]);

  const doStartExplore = async () => {
    if (!id || !nodeId || exploring) return;
    setStarting(true);
    setOverlayDismissed(false);
    setUserStoppedExplore(false);
    setSubmitStuck(false);
    setMsg("");
    setDataConfirmed(false);
    const stuckTimer = window.setTimeout(() => {
      setSubmitStuck(true);
    }, 8000);
    try {
      const r = await postJson<ExploreJob>(
        `/api/v1/projects/${id}/nodes/${nodeId}/browser-explore/jobs`,
        {},
        { timeoutMs: 45000 },
      );
      if (r.code !== "ARW_OK" && r.code !== "ARW_ACCEPTED") {
        setMsg(
          r.code === "ARW_UPSTREAM_TIMEOUT"
            ? "提交摸路任务超时：后端无响应。请刷新后重试；若反复出现请重启 API（:8787）。"
            : `${r.code}: ${r.message}`,
        );
        setJob(null);
        return;
      }
      setJob(r.data);
      setSubmitStuck(false);
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
      setJob(null);
    } finally {
      window.clearTimeout(stuckTimer);
      setStarting(false);
      setSubmitStuck(false);
    }
  };

  const startExplore = () => {
    if (!id || !nodeId || exploring) return;
    if (hasPriorResult) {
      setConfirmKind("reexplore");
      return;
    }
    void doStartExplore();
  };

  const dismissOverlay = () => {
    if (starting && !job?.job_id) {
      setStarting(false);
      setSubmitStuck(false);
      setMsg("已关闭提交蒙层。若后端仍卡住，请刷新页面或重启服务后再试。");
    }
  };

  /** 取消锁屏：确认后终止当前 Job 并解除蒙层 */
  const doCancelLockAndStop = async () => {
    setCancellingOverlay(true);
    try {
      if (job?.job_id) {
        const r = await postJson<ExploreJob>(
          `/api/v1/browser-explore/jobs/${job.job_id}/cancel`,
          {},
          { timeoutMs: 15000 },
        );
        if (r.code === "ARW_OK" && r.data) {
          setJob(r.data);
        } else if (r.code !== "ARW_OK" && r.code !== "ARW_ACCEPTED") {
          setMsg(`${r.code}: ${r.message || "取消请求未成功，已先解除锁屏"}`);
        }
      }
      setUserStoppedExplore(true);
      setOverlayDismissed(true);
      setStarting(false);
      setSubmitStuck(false);
      setGapBatchRunning(false);
      setMsg(
        batchActive
          ? "已取消锁屏并请求终止补跑。可继续查看本页；需要时请刷新摘要。"
          : "已取消锁屏并请求终止摸路。可继续查看本页；需要时请刷新摘要。",
      );
      await refreshSummary();
      await refreshGate();
    } catch (e) {
      setUserStoppedExplore(true);
      setOverlayDismissed(true);
      setStarting(false);
      setGapBatchRunning(false);
      setMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setCancellingOverlay(false);
    }
  };

  const cancelLockAndStop = () => {
    setConfirmKind("cancelLock");
  };

  const doRunGapBatch = async () => {
    if (!id || !nodeId || exploring || gapBatchRunning) return;
    const n = summary?.cfm?.open_gaps ?? 0;
    setGapBatchRunning(true);
    setOverlayDismissed(false);
    setUserStoppedExplore(false);
    setStarting(true);
    setMsg("");
    setDataConfirmed(false);
    try {
      const r = await postJson<
        ExploreJob & {
          cfm_batch_id?: string;
          queued?: number;
          started?: boolean;
          message_zh?: string;
          batch_status?: string;
        }
      >(
        `/api/v1/projects/${id}/nodes/${nodeId}/browser-explore/cfm/gaps/run-batch`,
        {},
        { timeoutMs: 45000 },
      );
      if (r.code !== "ARW_OK" && r.code !== "ARW_ACCEPTED") {
        setMsg(`${r.code}: ${r.message}`);
        setGapBatchRunning(false);
        return;
      }
      if (r.data?.job_id) setJob(r.data);
      setMsg(
        r.data?.message_zh ||
          `一键补跑已受理（批次 ${r.data?.cfm_batch_id || "—"}，排队 ${r.data?.queued ?? n}）`,
      );
      if (!r.data?.started) {
        setGapBatchRunning(false);
        await refreshSummary();
      }
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
      setGapBatchRunning(false);
    } finally {
      setStarting(false);
    }
  };

  const runGapBatch = () => {
    if (!id || !nodeId || exploring || gapBatchRunning) return;
    setConfirmKind("gapBatch");
  };

  const confirmDialogCopy = useMemo(() => {
    const n = summary?.cfm?.open_gaps ?? 0;
    if (confirmKind === "reexplore") {
      return {
        title: "确认重新摸路",
        body: `重新摸路将覆盖「${functionName || "当前功能"}」已有摸路轨迹与对比结果，是否继续？`,
        ok: "开始摸路",
        okColor: "primary" as const,
      };
    }
    if (confirmKind === "cancelLock") {
      return {
        title: "确认取消锁屏并终止",
        body: batchActive
          ? "将终止当前缺口补跑并解除锁屏。进行中的任务会被请求取消；已完成条目保留。"
          : "将终止当前摸路并解除锁屏。进行中的任务会被请求取消。",
        ok: "确认终止",
        okColor: "warning" as const,
      };
    }
    if (confirmKind === "gapBatch") {
      return {
        title: "确认一键补跑",
        body: `将对当前 ${n} 条开放缺口串行补跑（占用浏览器会话）。单项机制不可用则跳过不拦；全部结束后自动结案，判断清单是否属实。`,
        ok: "开始补跑",
        okColor: "primary" as const,
      };
    }
    return null;
  }, [batchActive, confirmKind, functionName, summary?.cfm?.open_gaps]);

  const onConfirmDialogOk = () => {
    const kind = confirmKind;
    setConfirmKind(null);
    if (kind === "reexplore") void doStartExplore();
    else if (kind === "cancelLock") void doCancelLockAndStop();
    else if (kind === "gapBatch") void doRunGapBatch();
  };

  const confirmData = () => {
    if (!hasCompletedResult) {
      setMsg("尚无已完成的摸路结果可确认");
      return;
    }
    setDataConfirmed(true);
    if (gate?.qualified) {
      setMsg("已确认摸路数据，可点击右下角「继续逆向」");
    } else {
      setMsg("已确认本页摸路结果；但尚未合格 L1，不能继续逆向。请查看下方不合格原因。");
    }
  };

  const continueReverse = async () => {
    if (!id || !nodeId) return;
    if (!gate?.qualified || !dataConfirmed) {
      setMsg(
        !dataConfirmed
          ? "请先确认摸路数据后再继续逆向"
          : "摸路未达合格 L1，不能继续逆向",
      );
      return;
    }
    setContinuing(true);
    try {
      const r = await postJson<{ job_id?: string }>(
        `/api/v1/projects/${id}/nodes/${nodeId}/reverse`,
        { async: true, capture_mode: "read_only" },
      );
      if (r.code === "ARW_BU_L1_NOT_QUALIFIED") {
        setMsg(`${r.code}: ${r.message}`);
        setDataConfirmed(false);
        await refreshGate();
        return;
      }
      if (r.code !== "ARW_OK" && r.code !== "ARW_ACCEPTED") {
        setMsg(`${r.code}: ${r.message}`);
        return;
      }
      const jobId = r.data?.job_id || "";
      navigate(`/projects/${id}/workbench?job=${encodeURIComponent(jobId)}`);
    } finally {
      setContinuing(false);
    }
  };

  const coverage = summary?.trace_summary?.intent_coverage || [];
  const reasonsZh =
    (gate?.reasons_zh && gate.reasons_zh.length > 0
      ? gate.reasons_zh
      : (gate?.reasons || []).map((r) => {
          if (r.startsWith("Q6_missing_intent:")) {
            const intent = r.split(":")[1] || "";
            return `缺少成功的「${INTENT_ZH[intent] || intent}」操作`;
          }
          return r;
        })) || [];

  const controlPreview = (brief?.expect_controls || []).slice(0, 6);
  const controlMore = Math.max(0, (brief?.expect_controls || []).length - controlPreview.length);
  const conflictPreview = (summary?.prior_compare_summary?.conflicts_zh || []).slice(0, 8);
  const conflictMore = Math.max(
    0,
    (summary?.prior_compare_summary?.conflicts_count || 0) - conflictPreview.length,
  );

  if (BROWSER_USE_SEALED) {
    return (
      <PageFrame
        fullWidth
        title="Browser-use 摸路工作台（已封存）"
        subtitle="整段业务已暂时下线：不删代码、不删路由；地图逆向已恢复为直连 REA。"
      >
        <Alert severity="warning" sx={{ mb: 2 }}>
          Browser-use 业务块已封存。请回功能地图直接「逆向」。解封时将前端
          <code>BROWSER_USE_SEALED</code> 与后端 <code>ARW_BU_SEALED</code> 同设为关闭即可。
        </Alert>
        <Stack direction="row" spacing={1}>
          <Button component={RouterLink} to={`/projects/${id}/map`} variant="contained">
            回功能地图
          </Button>
          {nodeId ? (
            <Button component={RouterLink} to={`/projects/${id}/map`}>
              当前叶：{nodeId.slice(0, 8)}…
            </Button>
          ) : null}
        </Stack>
      </PageFrame>
    );
  }

  return (
    <PageFrame
      fullWidth
      title="Browser-use 摸路工作台"
      subtitle="先验核验 → 真机摸路 → 业务链路图谱 → 一键补跑（新增标出）→ 确认数据 → 继续逆向。本页全宽执行面。"
    >
      <Box sx={{ position: "relative", pb: 12, width: "100%" }}>
        <Stack
          direction={{ xs: "column", md: "row" }}
          spacing={1.5}
          alignItems={{ md: "center" }}
          justifyContent="space-between"
          sx={{ mb: 2 }}
        >
          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
            <Button component={RouterLink} to={`/projects/${id}/map`} disabled={exploring}>
              回地图
            </Button>
            <Button component={RouterLink} to={`/projects/${id}/warehouse`} disabled={exploring}>
              资料库观察
            </Button>
            <Button
              disabled={exploring}
              onClick={() => {
                void refreshBrief();
                void refreshGate();
                void refreshSummary();
              }}
            >
              刷新
            </Button>
            {functionName ? (
              <Chip color="primary" label={`功能：${functionName}`} sx={{ fontWeight: 700 }} />
            ) : null}
            {summary?.module_name ? (
              <Chip variant="outlined" label={`模块：${summary.module_name}`} />
            ) : null}
            <Chip
              label={gate?.qualified ? "L1 合格" : "L1 未合格"}
              color={gate?.qualified ? "success" : "warning"}
              variant={gate?.qualified ? "filled" : "outlined"}
            />
          </Stack>
          <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
            <Button
              variant="contained"
              disabled={!nodeId || exploring}
              onClick={() => void startExplore()}
            >
              {exploring
                ? "摸路执行中…"
                : hasPriorResult
                  ? "重新摸路"
                  : "启动真机摸路"}
            </Button>
            <Button
              variant="outlined"
              disabled={!hasCompletedResult || exploring || dataConfirmed}
              onClick={confirmData}
            >
              {dataConfirmed ? "数据已确认" : "确认数据"}
            </Button>
          </Stack>
        </Stack>

        {msg ? (
          <Alert severity="warning" sx={{ mb: 2 }} onClose={() => setMsg("")}>
            {msg}
          </Alert>
        ) : null}

        {!nodeId ? null : (
          <Box
            sx={{
              display: "grid",
              gap: 2,
              gridTemplateColumns: {
                xs: "1fr",
                lg: "minmax(280px, 0.9fr) minmax(0, 1.6fr)",
                xl: "minmax(320px, 0.85fr) minmax(0, 1.8fr)",
              },
              alignItems: "start",
            }}
          >
            {/* 左栏：核验 / 启动状态 / L1 / 确认 */}
            <Stack spacing={2}>
              <SectionCard title="先验核验" step="1">
                {brief ? (
                  <Stack spacing={0.75}>
                    <Typography variant="body2">
                      入口：{brief.start_url || "未配置"}
                    </Typography>
                    <Typography variant="body2">
                      操作：
                      {(brief.expect_intents || [])
                        .map((i) => INTENT_ZH[i] || i)
                        .join("、") || "—"}
                    </Typography>
                    {controlPreview.length ? (
                      <Typography variant="body2" color="text.secondary">
                        关键控件：{controlPreview.join("、")}
                        {controlMore > 0 ? ` 等 ${controlMore + controlPreview.length} 项` : ""}
                      </Typography>
                    ) : (
                      <Typography variant="body2" color="text.secondary">
                        关键控件：无
                      </Typography>
                    )}
                    {(brief.gaps || []).length ? (
                      <Alert severity="warning" sx={{ mt: 0.5 }}>
                        缺口：{(brief.gaps || []).join("；")}
                      </Alert>
                    ) : (
                      <Typography variant="caption" color="success.main">
                        先验缺口：无
                      </Typography>
                    )}
                  </Stack>
                ) : (
                  <Typography color="text.secondary">加载 Brief…</Typography>
                )}
              </SectionCard>

              <SectionCard title="摸路执行" step="2">
                {job && !exploring ? (
                  <Stack spacing={1}>
                    <Typography variant="body2">
                      状态=
                      {job.status === "failed"
                        ? "失败"
                        : job.status === "completed"
                          ? "完成"
                          : String(job.status || "—")}
                      · 阶段={phaseZh(job.phase)}
                    </Typography>
                    {job.error_code || job.status === "failed" ? (
                      <Alert severity="error">{exploreJobErrorZh(job)}</Alert>
                    ) : null}
                  </Stack>
                ) : (
                  <Typography variant="body2" color="text.secondary">
                    {exploring
                      ? `执行中：${phaseZh(job?.phase)}`
                      : "点击右上「启动/重新摸路」开始真机会话。"}
                  </Typography>
                )}
              </SectionCard>

              <SectionCard title="合格判定 L1" step="3">
                <Chip
                  sx={{ mb: 1 }}
                  label={
                    gate?.qualified
                      ? "合格 L1 · 待人工确认数据"
                      : "未合格 · 禁止开逆向"
                  }
                  color={gate?.qualified ? "success" : "warning"}
                />
                {!gate?.qualified && reasonsZh.length ? (
                  <Alert severity="warning">
                    <Typography variant="body2" fontWeight={700} gutterBottom>
                      为什么还不能继续逆向
                    </Typography>
                    <Stack component="ul" sx={{ m: 0, pl: 2 }} spacing={0.5}>
                      {reasonsZh.map((r, idx) => (
                        <Typography component="li" key={`${idx}-${r}`} variant="body2">
                          {r}
                        </Typography>
                      ))}
                    </Stack>
                    {gate?.q_bits_zh ? (
                      <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
                        {Object.entries(gate.q_bits_zh).map(([k, v]) => (
                          <Chip
                            key={k}
                            size="small"
                            color={v.ok ? "success" : "default"}
                            variant={v.ok ? "filled" : "outlined"}
                            label={`${v.label || k}${v.ok ? " ✓" : " ✗"}`}
                          />
                        ))}
                      </Stack>
                    ) : null}
                  </Alert>
                ) : (
                  <Typography variant="body2" color="text.secondary">
                    L1 与能力图覆盖率正交；图谱/补跑不替代逆前门禁。
                  </Typography>
                )}
              </SectionCard>

              <SectionCard title="确认数据" step="4">
                <Alert severity={dataConfirmed ? "success" : "info"} sx={{ mb: 1.5 }}>
                  {dataConfirmed
                    ? gate?.qualified
                      ? "已确认，右下角「继续逆向」可用。"
                      : "已确认本页结果；因未合格 L1，「继续逆向」仍不可用。"
                    : "摸路完成并展示结果后，请人工确认。确认且 L1 合格后才可继续逆向。"}
                </Alert>
                {!hasCompletedResult && summary?.trace_summary ? (
                  <Typography variant="caption" color="text.secondary">
                    当前轨迹未标记为「完成且成功」，故不能确认。
                  </Typography>
                ) : null}
              </SectionCard>
            </Stack>

            {/* 右栏：结果条带 + 图谱 + 缺口 */}
            <Stack spacing={2}>
              <Box
                sx={{
                  display: "grid",
                  gap: 1.5,
                  gridTemplateColumns: {
                    xs: "1fr",
                    md: "repeat(3, minmax(0, 1fr))",
                  },
                }}
              >
                <Paper
                  elevation={0}
                  sx={{ p: 2, borderRadius: 2, border: "1px solid", borderColor: "divider" }}
                >
                  <Typography variant="caption" color="text.secondary">
                    摸路结果
                  </Typography>
                  {summary?.trace_summary ? (
                    <>
                      <Typography variant="body1" fontWeight={700}>
                        {summary.trace_summary.status_zh || summary.trace_summary.status} ·{" "}
                        {summary.trace_summary.success_zh ||
                          (summary.trace_summary.success ? "成功" : "未成功")}
                      </Typography>
                      <Stack direction="row" spacing={0.75} flexWrap="wrap" useFlexGap sx={{ mt: 1 }}>
                        {(coverage.length
                          ? coverage
                          : (["read", "create", "update", "delete"] as const).map((i) => ({
                              intent: i,
                              label: INTENT_ZH[i],
                              ok: (summary.trace_summary?.ok_intents || []).includes(i),
                            }))
                        ).map((c) => (
                          <Chip
                            key={String(c.intent)}
                            size="small"
                            color={c.ok ? "success" : "default"}
                            variant={c.ok ? "filled" : "outlined"}
                            label={`${c.label || INTENT_ZH[String(c.intent)] || c.intent}${
                              c.ok ? " ✓" : ""
                            }`}
                          />
                        ))}
                      </Stack>
                      <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1 }}>
                        控件 {summary.trace_summary.controls_count ?? 0}
                      </Typography>
                    </>
                  ) : (
                    <Typography color="text.secondary">尚无摸路结果</Typography>
                  )}
                </Paper>

                <Paper
                  elevation={0}
                  sx={{ p: 2, borderRadius: 2, border: "1px solid", borderColor: "divider" }}
                >
                  <Typography variant="caption" color="text.secondary">
                    与先验对比
                  </Typography>
                  {summary?.prior_compare_summary ? (
                    <>
                      <Typography variant="body1" fontWeight={700}>
                        {summary.prior_compare_summary.status_zh ||
                          summary.prior_compare_summary.status}
                      </Typography>
                      <Typography variant="body2" sx={{ mt: 0.75 }}>
                        命中 {(summary.prior_compare_summary.matched_count ?? 0)} · 未命中{" "}
                        {summary.prior_compare_summary.conflicts_count ?? 0}
                      </Typography>
                      {conflictPreview.length ? (
                        <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.75 }}>
                          {conflictPreview.join("、")}
                          {conflictMore > 0 ? ` 等` : ""}
                        </Typography>
                      ) : null}
                    </>
                  ) : (
                    <Typography color="text.secondary">尚无对比</Typography>
                  )}
                </Paper>

                <Paper
                  elevation={0}
                  sx={{ p: 2, borderRadius: 2, border: "1px solid", borderColor: "divider" }}
                >
                  <Typography variant="caption" color="text.secondary">
                    能力图覆盖（≠ L1）
                  </Typography>
                  {summary?.cfm ? (
                    <>
                      <Typography variant="body1" fontWeight={700}>
                        {summary.cfm.verified_count ?? 0}/{summary.cfm.real_count ?? 0}
                        {summary.cfm.coverage_real == null
                          ? ""
                          : ` · ${Math.round(Number(summary.cfm.coverage_real) * 100)}%`}
                      </Typography>
                      <Typography variant="body2" sx={{ mt: 0.75 }}>
                        缺口 {summary.cfm.open_gaps ?? 0} · AI {summary.cfm.ai_count ?? 0} · 编译{" "}
                        {summary.cfm.compile_status || "—"}
                      </Typography>
                    </>
                  ) : (
                    <Typography color="text.secondary">尚无能力图</Typography>
                  )}
                </Paper>
              </Box>

              <BusinessFlowGraphPanel graph={summary?.cfm?.flow_graph} />

              <SectionCard
                title="开放缺口与一键补跑"
                step="补跑"
                action={
                  (summary?.cfm?.open_gap_items || []).length ? (
                    <Button
                      size="small"
                      variant="contained"
                      disabled={
                        exploring ||
                        gapBatchRunning ||
                        summary?.cfm?.gap_batch?.status === "running"
                      }
                      onClick={() => runGapBatch()}
                    >
                      {gapBatchRunning || summary?.cfm?.gap_batch?.status === "running"
                        ? "一键补跑中…"
                        : "一键补跑"}
                    </Button>
                  ) : null
                }
              >
                <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1 }}>
                  补跑验证通过的能力会进入上方图谱并标「补跑新增」。不等于 L1。
                </Typography>
                {(summary?.cfm?.open_gap_items || []).length ? (
                  <Box
                    sx={{
                      display: "grid",
                      gap: 1,
                      gridTemplateColumns: {
                        xs: "1fr",
                        sm: "repeat(2, minmax(0, 1fr))",
                        xl: "repeat(3, minmax(0, 1fr))",
                      },
                    }}
                  >
                    {(summary?.cfm?.open_gap_items || []).slice(0, 18).map((g) => (
                      <Paper
                        key={String(g.gap_id || g.capability_id)}
                        variant="outlined"
                        sx={{ p: 1.25, borderRadius: 1.5 }}
                      >
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Chip
                            size="small"
                            label={g.priority === "required" ? "必达" : "可选"}
                            color={g.priority === "required" ? "warning" : "default"}
                          />
                          <Typography variant="body2" fontWeight={600} noWrap sx={{ flex: 1 }}>
                            {g.display || g.capability_id || g.gap_id}
                          </Typography>
                        </Stack>
                        {g.schedule_state && g.schedule_state !== "open" ? (
                          <Typography variant="caption" color="text.secondary">
                            {g.schedule_state}
                          </Typography>
                        ) : null}
                      </Paper>
                    ))}
                  </Box>
                ) : (
                  <Typography variant="body2" color="text.secondary">
                    当前无开放缺口
                  </Typography>
                )}
                {summary?.cfm?.gap_batch ? (
                  <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 1.5 }}>
                    批次 {summary.cfm.gap_batch.batch_id || "—"} · {summary.cfm.gap_batch.status || "—"}{" "}
                    · mode={summary.cfm.gap_batch.mode || "serial"}
                    {summary.cfm.gap_batch.pool_k != null
                      ? ` · K=${summary.cfm.gap_batch.pool_k}`
                      : ""}{" "}
                    · 排队 {summary.cfm.gap_batch.queued ?? 0} · 待跑{" "}
                    {summary.cfm.gap_batch.pending ?? 0} · 进行中 {summary.cfm.gap_batch.running ?? 0}
                    {summary.cfm.gap_batch.active_slot_id
                      ? ` · 槽 ${summary.cfm.gap_batch.active_slot_id}`
                      : ""}
                    {summary.cfm.gap_batch.truncated ? " · 已截断" : ""}
                    {summary.cfm.gap_batch.status === "needs_repair"
                      ? ` · 待修复 ${summary.cfm.gap_batch.repair_reason || ""}`
                      : ""}
                    {summary.cfm.gap_batch.status === "aborted" ? " · 已因服务关闭中止" : ""}
                  </Typography>
                ) : null}
                {summary?.cfm?.gap_verdict?.stale ? (
                  <Alert severity="warning" sx={{ mt: 1.5 }}>
                    旧结案已过期（stale），勿当作当前批成功结案
                    {summary.cfm.gap_verdict.superseded_by
                      ? `；已被 ${summary.cfm.gap_verdict.superseded_by} 取代`
                      : ""}
                  </Alert>
                ) : null}
                {summary?.cfm?.gap_verdict?.summary && !summary?.cfm?.gap_verdict?.stale ? (
                  <Alert severity="success" sx={{ mt: 1.5 }}>
                    <Typography variant="body2" fontWeight={600}>
                      缺口清单结案
                    </Typography>
                    <Typography variant="body2">
                      属实 {summary.cfm.gap_verdict.summary.confirmed_gap ?? 0} · 清除{" "}
                      {summary.cfm.gap_verdict.summary.cleared ?? 0} · 未决{" "}
                      {summary.cfm.gap_verdict.summary.inconclusive ?? 0}
                      {summary.cfm.gap_verdict.list_trustworthiness?.confirmed_rate != null
                        ? ` · 属实率 ${Math.round(
                            Number(summary.cfm.gap_verdict.list_trustworthiness.confirmed_rate) *
                              100,
                          )}%`
                        : ""}
                    </Typography>
                  </Alert>
                ) : null}
              </SectionCard>
            </Stack>
          </Box>
        )}

        <Box sx={{ position: "fixed", right: 28, bottom: 28, zIndex: 20 }}>
          <Button
            variant="contained"
            color="secondary"
            size="large"
            disabled={!dataConfirmed || !gate?.qualified || exploring || continuing}
            onClick={() => void continueReverse()}
          >
            {continuing ? "启动逆向中…" : "继续逆向"}
          </Button>
        </Box>

        <Backdrop
          open={showExploreOverlay}
          sx={{
            color: "#fff",
            zIndex: (t) => t.zIndex.modal + 1,
            flexDirection: "column",
            gap: 2,
            bgcolor: "rgba(15, 23, 42, 0.72)",
          }}
        >
          <Paper
            elevation={8}
            sx={{
              p: 3,
              minWidth: 320,
              maxWidth: 440,
              bgcolor: "#fff",
              color: "text.primary",
            }}
          >
            <Stack spacing={2} alignItems="center">
              <CircularProgress size={48} />
              <Typography variant="h6" fontWeight={800} textAlign="center">
                {batchActive
                  ? functionName
                    ? `「${functionName}」缺口补跑中`
                    : "缺口补跑执行中"
                  : functionName
                    ? `「${functionName}」摸路中`
                    : "真机摸路执行中"}
              </Typography>
              <Button
                variant="outlined"
                color="inherit"
                size="small"
                disabled={cancellingOverlay}
                onClick={() => void cancelLockAndStop()}
              >
                {cancellingOverlay ? "终止中…" : "取消锁屏"}
              </Button>
              <Typography variant="body2" color="text.secondary" textAlign="center">
                {overlayCurrentGapZh}
              </Typography>
              {batchActive && job?.phase ? (
                <Typography variant="caption" color="text.secondary" textAlign="center">
                  执行相位：{phaseZh(job.phase)}
                </Typography>
              ) : null}
              <Box sx={{ width: "100%" }}>
                <Stack direction="row" justifyContent="space-between" sx={{ mb: 0.5 }}>
                  <Typography variant="caption" color="text.secondary">
                    {overlayProgress.label}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {overlayProgress.pct}%
                  </Typography>
                </Stack>
                <LinearProgress variant="determinate" value={overlayProgress.pct} />
              </Box>
              <Typography variant="caption" color="text.secondary" textAlign="center">
                {job?.job_id
                  ? "请保持本页打开；完成后将自动展示结果与业务链路图谱。也可「取消锁屏」解除蒙层并终止任务。"
                  : "正常情况提交应在数秒内完成并进入执行阶段。"}
              </Typography>
              {starting && !job?.job_id && submitStuck ? (
                <Button variant="outlined" color="warning" onClick={dismissOverlay}>
                  关闭蒙层并重试
                </Button>
              ) : null}
            </Stack>
          </Paper>
        </Backdrop>

        <Dialog
          open={Boolean(confirmKind && confirmDialogCopy)}
          onClose={() => setConfirmKind(null)}
          maxWidth="sm"
          fullWidth
          aria-labelledby="bu-confirm-title"
        >
          {confirmDialogCopy ? (
            <>
              <DialogTitle id="bu-confirm-title" sx={{ fontWeight: 800 }}>
                {confirmDialogCopy.title}
              </DialogTitle>
              <DialogContent>
                <DialogContentText sx={{ whiteSpace: "pre-wrap", color: "text.primary" }}>
                  {confirmDialogCopy.body}
                </DialogContentText>
              </DialogContent>
              <DialogActions sx={{ px: 3, pb: 2.5, gap: 1 }}>
                <Button onClick={() => setConfirmKind(null)} color="inherit">
                  取消
                </Button>
                <Button
                  variant="contained"
                  color={confirmDialogCopy.okColor}
                  onClick={onConfirmDialogOk}
                  autoFocus
                >
                  {confirmDialogCopy.ok}
                </Button>
              </DialogActions>
            </>
          ) : null}
        </Dialog>
      </Box>
    </PageFrame>
  );
}
