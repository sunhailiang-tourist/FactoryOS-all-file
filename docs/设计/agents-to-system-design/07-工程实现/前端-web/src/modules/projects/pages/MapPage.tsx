/**
 * 功能地图：全屏分步（模块 → 列表 → 详情）；中间状态保持，回根清空。
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Alert,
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
  Modal,
  Stack,
  Tab,
  Tabs,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { Link as RouterLink, useNavigate, useParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson, patchJson, postJson } from "../../../platform/apiClient";
import MapDetailWizard from "../map/MapDetailWizard";
import ReverseJobDrawer, { type ReverseJobView } from "../map/ReverseJobDrawer";
import ReverseHitlPanel from "../map/ReverseHitlPanel";
import {
  EMPTY_HITL_COMPLETED,
  mergeHitlCompleted,
  type ReverseJobUpdatePatch,
} from "../map/reverseJobModel";
import { STRUCTURE_REASON_MAP, gradePlain, lifePlain } from "../map/reasonMap";
import { BROWSER_USE_SEALED } from "../browserUseSeal";

type PrecheckProgress = {
  phase?: string;
  running?: boolean;
  unique_total?: number;
  unique_done?: number;
  leaf_total?: number;
  leaf_done?: number;
  workers?: number;
  message?: string;
};

type Node = {
  id: string;
  parent_id: string | null;
  kind: string;
  name: string;
  path: string;
  status: string;
  lifecycle?: string;
  sop_grade?: string;
  closed_loop: boolean;
  candidate_closed_loop?: boolean;
  verb: string;
  confuse_with: string;
  gold_samples: unknown[];
  inputs: Record<string, unknown>;
  outputs: Record<string, unknown>;
  provenance?: Record<string, unknown>;
  probe?: Record<string, unknown>;
  reconcile?: Record<string, unknown>;
  structure?: Record<string, unknown>;
};

type MapPayload = {
  project: { id: string; name: string; map_status: string; probe_ok: boolean };
  nodes: Node[];
  suspect_count: number;
};

type ModuleRow = {
  module_id: string;
  module_name: string;
  menu_leaves: number;
  sop_ready: number;
  sop_ready_leaves?: number;
  rea_ok: number;
  blocked: number;
  blocked_leaves?: number;
  standby: number;
  suspect: number;
};

type Summary = {
  catalog_phase?: string;
  precheck_needed?: boolean;
  dedupe_policy?: string;
  totals: {
    modules: number;
    menu_leaves?: number;
    functions?: number;
    sop_ready: number;
    sop_ready_leaves?: number;
    rea_ok: number;
    blocked?: number;
    blocked_leaves?: number;
    standby: number;
    suspects: number;
  };
  modules: ModuleRow[];
};

type Step = "modules" | "functions" | "detail";
type ModuleTab = "sop" | "blocked" | "catalog";

type Draft = {
  closed_loop: boolean;
  verb: string;
  confuse_with: string;
  goldText: string;
};

/** 危险操作二次确认（抓取 / 各级预核） */
type ConfirmJob = {
  title: string;
  body: string;
  confirmLabel: string;
  busyLabel: string;
  run: () => Promise<void>;
};

function isSopGrade(g?: string) {
  return g === "sop_ready" || g === "rea_reachable";
}

function dedupeByFormId(nodes: Node[]): Node[] {
  const seen = new Set<string>();
  const out: Node[] = [];
  for (const n of nodes) {
    const fid = String(n.inputs?.form_id || "").trim() || `__id:${n.id}`;
    if (seen.has(fid)) continue;
    seen.add(fid);
    out.push(n);
  }
  return out;
}

function draftFromNode(n: Node): Draft {
  return {
    closed_loop: !!n.closed_loop,
    verb: n.verb || "",
    confuse_with: n.confuse_with || "",
    goldText: JSON.stringify(n.gold_samples || [], null, 2),
  };
}

function formIdOf(n: Node): string {
  return String(n.inputs?.form_id || "").trim();
}

/** 做什么：优先动词 → 档案卡 blurb → 对象名 → 菜单名 */
function whatItDoes(n: Node, draft?: Draft): string {
  const verb = (draft?.verb || n.verb || "").trim();
  if (verb) return `动词：${verb}`;
  const profile = (n.structure as { profile?: Record<string, unknown> } | undefined)?.profile;
  const blurb = String((profile as { blurb?: { text?: string } } | undefined)?.blurb?.text || "").trim();
  if (blurb) {
    return blurb.length > 72 ? `${blurb.slice(0, 70)}…` : blurb;
  }
  const objectName = String(
    (profile as { identity?: { object_name?: string } } | undefined)?.identity?.object_name || "",
  ).trim();
  if (objectName) return objectName;
  return n.name || "—";
}

/** 解决什么 / 说明：易混项，或阻断原因 map */
function whatProblem(n: Node, draft?: Draft): string {
  const confuse = (draft?.confuse_with || n.confuse_with || "").trim();
  if (confuse) return confuse;
  const reason = String((n.structure as { reason?: string } | undefined)?.reason || "");
  if (reason && STRUCTURE_REASON_MAP[reason]) return STRUCTURE_REASON_MAP[reason];
  if (reason) return reason;
  return isSopGrade(n.sop_grade) ? "结构可开拆的标准业务能力（待人确认闭环）" : "—";
}

function statusLabel(n: Node): string {
  return `${gradePlain(n.sop_grade)} · ${lifePlain(n.lifecycle)}`;
}

export default function MapPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState<MapPayload | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [step, setStep] = useState<Step>("modules");
  const [activeModule, setActiveModule] = useState<ModuleRow | null>(null);
  const [moduleAllFns, setModuleAllFns] = useState<Node[]>([]);
  const [moduleTab, setModuleTab] = useState<ModuleTab>("sop");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  const [busyLabel, setBusyLabel] = useState("");
  const [pageLoading, setPageLoading] = useState(true);
  const [modPage, setModPage] = useState(0);
  const [precheckProgress, setPrecheckProgress] = useState<PrecheckProgress | null>(null);
  const [confirmJob, setConfirmJob] = useState<ConfirmJob | null>(null);
  const [reverseOpen, setReverseOpen] = useState(false);
  const [reverseEditOpen, setReverseEditOpen] = useState(false);
  const pendingReverseIncludeEdited = useRef(false);
  /** 逆向进行中冻结整页；可点「解除冻结」并确认后解冻 */
  const [reverseFrozen, setReverseFrozen] = useState(false);
  /** 本轮已结束但仍停在冻结层；可在弹窗内做人确，再「屏幕解锁」 */
  const [reverseAwaitDismiss, setReverseAwaitDismiss] = useState(false);
  const [unlockConfirmOpen, setUnlockConfirmOpen] = useState(false);
  const reversePollAbort = useRef(0);
  /** 上次逆向是否带已编辑业务流，供「重新逆向」复用 */
  const lastReverseIncludeEdited = useRef(false);
  const [reverseView, setReverseView] = useState<ReverseJobView>({
    nodeName: "",
    verb: "",
    formId: "",
    loading: false,
    error: "",
    jobId: "",
    status: "",
    phase: "",
    message: "",
    flowNotice: "",
    compareNotice: "",
    blockers: [],
    adjudication: null,
    goldVerify: null,
    liveVerify: null,
    capabilityPath: "",
    capabilityId: "",
    layout: null,
    evidenceDir: "",
    progress: [],
    progressCurrent: "",
    progressMessage: "",
    hitlCompleted: { ...EMPTY_HITL_COMPLETED },
  });

  /** 锁屏 / 侧栏共用：合并 Job 结果 + 人确完成锁 */
  const applyHitlJobPatch = (patch: ReverseJobUpdatePatch) => {
    setReverseView((prev) => ({
      ...prev,
      loading: false,
      error: "",
      status: patch.status,
      phase: patch.phase,
      message: patch.message,
      blockers: patch.blockers,
      adjudication: patch.adjudication,
      formId: String(patch.adjudication?.form_id || prev.formId || ""),
      ...(patch.compareNotice != null ? { compareNotice: patch.compareNotice } : {}),
      ...(patch.goldVerify !== undefined ? { goldVerify: patch.goldVerify } : {}),
      ...(patch.liveVerify !== undefined ? { liveVerify: patch.liveVerify } : {}),
      ...(patch.capabilityPath !== undefined
        ? { capabilityPath: patch.capabilityPath }
        : {}),
      ...(patch.capabilityId !== undefined ? { capabilityId: patch.capabilityId } : {}),
      ...(patch.layout !== undefined ? { layout: patch.layout } : {}),
      ...(patch.evidenceDir !== undefined ? { evidenceDir: patch.evidenceDir } : {}),
      hitlCompleted: mergeHitlCompleted(prev.hitlCompleted, patch.hitlCompleted),
    }));
  };
  const pageSize = 40;
  /** 会话内模块功能列表缓存（读自 Meta API，非反复打目标系统库） */
  const moduleFnCache = useRef<Record<string, Node[]>>({});
  const precheckBusy =
    busy &&
    (busyLabel.includes("L1") ||
      busyLabel.includes("模块预核") ||
      busyLabel.includes("功能预核"));

  const withBusy = useCallback(async (label: string, fn: () => Promise<void>) => {
    setBusy(true);
    setBusyLabel(label);
    setMsg(label);
    try {
      await fn();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
      setBusyLabel("");
      setPrecheckProgress(null);
    }
  }, []);

  const askConfirm = useCallback((job: ConfirmJob) => {
    if (busy || pageLoading) return;
    setConfirmJob(job);
  }, [busy, pageLoading]);

  const reloadModuleFns = useCallback(async (mod: ModuleRow) => {
    if (!id) return;
    delete moduleFnCache.current[mod.module_id];
    const fr = await getJson<{ functions?: Node[] }>(
      `/api/v1/projects/${id}/map/modules/${mod.module_id}/functions`,
    );
    if (fr.code === "ARW_OK") {
      const functions = fr.data?.functions || [];
      moduleFnCache.current[mod.module_id] = functions;
      setModuleAllFns(functions);
    }
  }, [id]);

  useEffect(() => {
    if (!precheckBusy || !id) return;
    let cancelled = false;
    const tick = async () => {
      const r = await getJson<PrecheckProgress>(
        `/api/v1/projects/${id}/catalog/structure-precheck/progress`,
      );
      if (!cancelled && r.code === "ARW_OK") setPrecheckProgress(r.data || null);
    };
    void tick();
    const t = window.setInterval(() => void tick(), 2000);
    return () => {
      cancelled = true;
      window.clearInterval(t);
    };
  }, [precheckBusy, id]);

  const load = useCallback(async () => {
    if (!id) return;
    const r = await getJson<MapPayload>(`/api/v1/projects/${id}/map`);
    if (r.code !== "ARW_OK") {
      setMsg(`${r.code}: ${r.message}`);
      return;
    }
    setData(r.data);
    const s = await getJson<Summary>(`/api/v1/projects/${id}/map/summary`);
    if (s.code === "ARW_OK") setSummary(s.data);
  }, [id]);

  useEffect(() => {
    void (async () => {
      setPageLoading(true);
      try {
        await load();
      } finally {
        setPageLoading(false);
      }
    })();
  }, [load]);

  /** 有菜单叶即可进：未跑 L1 时 sop/blocked 为 0，不能整表藏空 */
  const modulesPaged = useMemo(() => {
    const all = (summary?.modules || [])
      .filter((m) => (m.menu_leaves || 0) > 0)
      .slice()
      .sort((a, b) => {
        const score = (m: ModuleRow) => (m.sop_ready || 0) * 1000 + (m.blocked || 0);
        return score(b) - score(a) || (b.menu_leaves || 0) - (a.menu_leaves || 0);
      });
    const start = modPage * pageSize;
    return { total: all.length, rows: all.slice(start, start + pageSize) };
  }, [summary, modPage]);

  const precheckDone = (summary?.totals.sop_ready || 0) + (summary?.totals.blocked || 0) > 0;
  /** 已有目录但尚未 L1：仅体验引导，不改业务判定 */
  const needL1Guide =
    !!summary &&
    modulesPaged.total > 0 &&
    (!precheckDone || !!summary.precheck_needed);

  const requestFullL1Precheck = useCallback(() => {
    if (!id) return;
    askConfirm({
      title: "确认跑全量 L1 结构预核？",
      body:
        "下一步必做：对照目标系统 ObjectType/主表/物理表，写出独立 SOP 与阻断。" +
        "仅「抓取目录」不会产生 SOP（独立 SOP=0 属预期）。本操作可能较久，将写回本项目全部功能叶预核结果。已经改过的业务流程图会被清掉。",
      confirmLabel: "开始 L1 预核",
      busyLabel: "正在跑 L1 结构预核（逐叶查 ObjectType/主表，可能较久）…",
      run: async () => {
        const r = await postJson<{
          sop_ready?: number;
          blocked?: number;
          sop_ready_leaves?: number;
          blocked_leaves?: number;
          functions?: number;
          unique_form_ids_checked?: number;
        }>(`/api/v1/projects/${id}/catalog/structure-precheck`, {});
        if (r.code === "ARW_OK") {
          const d = r.data || {};
          setMsg(
            `L1 完成：菜单叶 ${d.functions ?? "?"} · 独立SOP(去重) ${d.sop_ready ?? 0} · 阻断(去重) ${d.blocked ?? 0}` +
              (d.sop_ready_leaves != null
                ? ` · 叶级通过 ${d.sop_ready_leaves}/阻断叶 ${d.blocked_leaves ?? 0}`
                : "") +
              (d.unique_form_ids_checked != null
                ? ` · 唯一FormId核验 ${d.unique_form_ids_checked}`
                : ""),
          );
        } else {
          setMsg(`${r.code}: ${r.message}`);
        }
        moduleFnCache.current = {};
        setModPage(0);
        await load();
      },
    });
  }, [askConfirm, id, load]);

  const sopList = useMemo(
    () => dedupeByFormId(moduleAllFns.filter((n) => isSopGrade(n.sop_grade))),
    [moduleAllFns],
  );
  const blockedList = useMemo(
    () => moduleAllFns.filter((n) => (n.sop_grade || "") === "blocked"),
    [moduleAllFns],
  );
  const catalogList = useMemo(
    () =>
      moduleAllFns.filter((n) => {
        const g = n.sop_grade || "catalog_only";
        return g === "catalog_only" || g === "";
      }),
    [moduleAllFns],
  );
  const listForTab =
    moduleTab === "sop" ? sopList : moduleTab === "blocked" ? blockedList : catalogList;

  const selected = useMemo(
    () => moduleAllFns.find((n) => n.id === selectedId) || null,
    [moduleAllFns, selectedId],
  );

  const currentDraft: Draft | null = selectedId
    ? drafts[selectedId] || (selected ? draftFromNode(selected) : null)
    : null;

  const patchDraft = (partial: Partial<Draft>) => {
    if (!selectedId || !selected) return;
    setDrafts((prev) => ({
      ...prev,
      [selectedId]: {
        ...(prev[selectedId] || draftFromNode(selected)),
        ...partial,
      },
    }));
  };

  /** 彻底回功能地图根：清空钻取与草稿（保留会话模块缓存，避免重复打 API） */
  const clearToMapRoot = () => {
    setStep("modules");
    setActiveModule(null);
    setModuleAllFns([]);
    setModuleTab("sop");
    setSelectedId(null);
    setDrafts({});
  };

  const openModule = async (
    m: ModuleRow,
    opts?: { stayOnDetailId?: string; preferTab?: ModuleTab; forceReload?: boolean },
  ) => {
    if (!id) return;
    await withBusy(`加载模块「${m.module_name}」…`, async () => {
      setActiveModule(m);
      let functions = moduleFnCache.current[m.module_id];
      if (!functions || opts?.forceReload) {
        const r = await getJson<{ functions: Node[] }>(
          `/api/v1/projects/${id}/map/modules/${m.module_id}/functions`,
        );
        if (r.code !== "ARW_OK") {
          setMsg(`${r.code}: ${r.message}`);
          return;
        }
        functions = r.data.functions;
        moduleFnCache.current[m.module_id] = functions;
      }
      setModuleAllFns(functions);
      if (opts?.preferTab) setModuleTab(opts.preferTab);
      else if (!opts?.stayOnDetailId) {
        if (m.sop_ready > 0) setModuleTab("sop");
        else if (m.blocked > 0) setModuleTab("blocked");
        else setModuleTab("catalog");
      }
      if (opts?.stayOnDetailId) {
        setSelectedId(opts.stayOnDetailId);
        setStep("detail");
      } else {
        setSelectedId(null);
        setStep("functions");
      }
    });
  };

  const openDetail = (n: Node) => {
    setSelectedId(n.id);
    setDrafts((prev) => (prev[n.id] ? prev : { ...prev, [n.id]: draftFromNode(n) }));
    setStep("detail");
  };

  const requestFunctionPrecheck = () => {
    if (!selected || !id) return;
    const node = selected;
    const mod = activeModule;
    askConfirm({
      title: `确认功能预核「${node.name}」？`,
      body: "仅对本功能叶重跑结构预核（ObjectType/主表/档案卡），判定与全量 L1 相同、不降精准。其它功能/模块不动。已经改过的业务流程图会被清掉。成本约 1 次 FormId SQL。",
      confirmLabel: "确认功能预核",
      busyLabel: `正在跑功能预核「${node.name}」…`,
      run: async () => {
        const r = await postJson<{
          scope?: string;
          functions?: number;
          sop_ready_leaves?: number;
          blocked_leaves?: number;
          unique_form_ids_checked?: number;
        }>(`/api/v1/projects/${id}/catalog/structure-precheck`, {
          function_id: node.id,
        });
        if (r.code === "ARW_OK") {
          const d = r.data || {};
          setMsg(
            `功能预核完成：本批叶 ${d.functions ?? 1}` +
              (d.sop_ready_leaves != null
                ? ` · 通过 ${d.sop_ready_leaves}/阻断 ${d.blocked_leaves ?? 0}`
                : "") +
              (d.unique_form_ids_checked != null
                ? ` · FormId核验 ${d.unique_form_ids_checked}`
                : ""),
          );
        } else {
          setMsg(`${r.code}: ${r.message}`);
        }
        if (mod) {
          await openModule(mod, {
            stayOnDetailId: node.id,
            preferTab: moduleTab,
            forceReload: true,
          });
        } else {
          await load();
        }
      },
    });
  };

  const goBack = () => {
    if (step === "detail") {
      setStep("functions");
      return;
    }
    if (step === "functions") {
      clearToMapRoot();
    }
  };

  const backBar =
    step === "modules" ? null : (
      <Box
        sx={{
          position: "sticky",
          top: 0,
          zIndex: 20,
          mb: 2,
          py: 1.5,
          px: 2,
          mx: -1,
          bgcolor: "background.paper",
          borderBottom: "1px solid",
          borderColor: "divider",
          display: "flex",
          alignItems: "center",
          gap: 2,
          flexWrap: "wrap",
          boxShadow: "0 2px 8px rgba(0,0,0,0.06)",
        }}
      >
        <Button variant="contained" size="large" onClick={goBack} sx={{ minWidth: 140 }}>
          ← 返回上一级
        </Button>
        {step === "detail" && selected ? (
          <Button
            variant="contained"
            size="large"
            disabled={busy}
            onClick={() => requestFunctionPrecheck()}
            sx={{ fontWeight: 700, bgcolor: "#4A148C", "&:hover": { bgcolor: "#311B92" } }}
          >
            功能重新预核
          </Button>
        ) : null}
        <Typography variant="subtitle1" color="text.secondary" sx={{ flex: 1, fontSize: "1.125rem" }}>
          <Box
            component="span"
            sx={{ cursor: "pointer", "&:hover": { textDecoration: "underline" } }}
            onClick={clearToMapRoot}
          >
            模块列表
          </Box>
          {activeModule ? (
            <>
              {" / "}
              <Box
                component="span"
                sx={{
                  cursor: step === "detail" ? "pointer" : "default",
                  fontWeight: step === "functions" ? 800 : 600,
                  color: step === "functions" ? "text.primary" : "text.secondary",
                  "&:hover": step === "detail" ? { textDecoration: "underline" } : undefined,
                }}
                onClick={() => {
                  if (step === "detail") setStep("functions");
                }}
              >
                {activeModule.module_name}
              </Box>
            </>
          ) : null}
          {step === "detail" && selected ? (
            <>
              {" / "}
              <Box component="span" sx={{ fontWeight: 800, color: "text.primary" }}>
                {selected.name}
              </Box>
            </>
          ) : null}
        </Typography>
      </Box>
    );

  /** 详情短页仅吸顶返回；列表长页保留底栏（复盘：避免双主按钮） */
  const backFooter =
    step !== "functions" ? null : (
      <Box
        sx={{
          position: "sticky",
          bottom: 0,
          zIndex: 20,
          mt: 3,
          py: 1.5,
          px: 2,
          bgcolor: "background.paper",
          borderTop: "1px solid",
          borderColor: "divider",
          display: "flex",
          justifyContent: "flex-start",
          boxShadow: "0 -2px 8px rgba(0,0,0,0.06)",
        }}
      >
        <Button variant="contained" size="large" onClick={goBack} sx={{ minWidth: 160 }}>
          ← 返回上一级
        </Button>
      </Box>
    );

  const emptyReverse = (nodeName: string, verb: string, patch: Partial<ReverseJobView> = {}): ReverseJobView => ({
    nodeName,
    verb,
    formId: "",
    loading: false,
    error: "",
    jobId: "",
    status: "",
    phase: "",
    message: "",
    flowNotice: "",
    compareNotice: "",
    blockers: [],
    adjudication: null,
    goldVerify: null,
    liveVerify: null,
    capabilityPath: "",
    capabilityId: "",
    layout: null,
    evidenceDir: "",
    progress: [],
    progressCurrent: "",
    progressMessage: "",
    // 重新逆向 / 新 Job：解锁全部人确按钮
    hitlCompleted: { ...EMPTY_HITL_COMPLETED },
    ...patch,
  });

  const applyJobPayload = (
    nodeName: string,
    verb: string,
    jobId: string,
    status: string,
    result: Record<string, unknown> | undefined,
    loading: boolean,
  ): ReverseJobView => {
    const progressRaw = Array.isArray(result?.progress) ? result!.progress : [];
    const progress = progressRaw
      .filter((s): s is Record<string, unknown> => !!s && typeof s === "object")
      .map((s) => ({
        id: String(s.id || ""),
        label: String(s.label || s.id || ""),
        status: String(s.status || "pending"),
      }));
    const adjRaw = result?.adjudication;
    const adjudication =
      adjRaw && typeof adjRaw === "object" ? (adjRaw as ReverseJobView["adjudication"]) : null;
    const gvRaw = result?.gold_verify;
    const goldVerify =
      gvRaw && typeof gvRaw === "object" ? (gvRaw as ReverseJobView["goldVerify"]) : null;
    const lvRaw = result?.live_verify;
    const liveVerify =
      lvRaw && typeof lvRaw === "object" ? (lvRaw as ReverseJobView["liveVerify"]) : null;
    const layoutRaw = result?.layout;
    const layout =
      layoutRaw && typeof layoutRaw === "object"
        ? (layoutRaw as Record<string, unknown>)
        : null;
    return emptyReverse(nodeName, verb, {
      loading,
      jobId,
      status,
      formId: String(
        (adjudication && typeof adjudication.form_id === "string" && adjudication.form_id) ||
          result?.form_id ||
          "",
      ),
      phase: String(result?.phase || ""),
      message: String(result?.message || ""),
      flowNotice: String(result?.flow_notice || ""),
      compareNotice: String(result?.compare_notice || ""),
      blockers: Array.isArray(result?.blockers)
        ? (result!.blockers as unknown[]).map((b) => String(b))
        : [],
      adjudication,
      goldVerify,
      liveVerify,
      capabilityPath: String(result?.capability_path || ""),
      capabilityId: String(result?.capability_id || ""),
      layout,
      evidenceDir: String(result?.evidence_dir || ""),
      progress,
      progressCurrent: String(result?.progress_current || ""),
      progressMessage: String(result?.progress_message || result?.message || ""),
    });
  };

  /**
   * Browser-use 封存前：无合格摸路 L1 → 跳工作台。
   * 封存后：直接放行，地图「逆向」不再挂摸路。
   */
  const ensureQualifiedL1 = async (): Promise<boolean> => {
    if (!id || !selected) return false;
    if (BROWSER_USE_SEALED) return true;
    const nodeId = selected.id;
    try {
      const gateR = await getJson<{ qualified?: boolean }>(
        `/api/v1/projects/${id}/nodes/${nodeId}/browser-explore/gate`,
      );
      if (gateR.code === "ARW_OK" && gateR.data && gateR.data.qualified !== true) {
        setReverseEditOpen(false);
        navigate(
          `/projects/${id}/browser-explore?node=${encodeURIComponent(nodeId)}`,
        );
        return false;
      }
    } catch {
      // gate 失败仍放行，后端硬门禁兜底
    }
    return true;
  };

  /** 直接开 REA 逆向（封存后不再经摸路 L1；默认 read_only） */
  const beginReverseAfterL1 = async (includeEdited = false) => {
    if (!(await ensureQualifiedL1())) return;
    await startReverse(includeEdited, "read_only");
  };

  const startReverse = async (
    includeEdited: boolean,
    captureMode: "read_only" | "full_capture" = "read_only",
  ) => {
    if (!id || !selected) return;
    if (!(await ensureQualifiedL1())) return;
    const nodeName = selected.name;
    const nodeId = selected.id;
    const verb = String(selected.verb || "").trim();
    const pollGen = ++reversePollAbort.current;
    lastReverseIncludeEdited.current = includeEdited;
    // 冻结期间只挂锁屏弹窗人确，不打开侧栏抽屉（避免双挂载 / HMR 白屏）
    setReverseOpen(false);
    setReverseFrozen(true);
    setReverseAwaitDismiss(false);
    setUnlockConfirmOpen(false);
    setReverseView(
      emptyReverse(nodeName, verb, {
        loading: true,
        status: "running",
        progressMessage:
          captureMode === "full_capture" ? "排队启动（全量取证）…" : "排队启动…",
      }),
    );
    setBusy(true);
    setBusyLabel(captureMode === "full_capture" ? "全量取证逆向进行中" : "逆向进行中");
    /** 锁屏只允许按钮关掉，任何结束/报错都停在锁屏上 */
    const finishOnLock = (patch: Partial<ReverseJobView>) => {
      if (pollGen !== reversePollAbort.current) return;
      setReverseView((prev) => ({
        ...prev,
        loading: false,
        ...patch,
        nodeName: patch.nodeName ?? prev.nodeName ?? nodeName,
        verb: patch.verb ?? prev.verb ?? verb,
      }));
      setReverseAwaitDismiss(true);
      // 绝不在这里 setReverseFrozen(false)
    };
    try {
      const r = await postJson<{
        job_id?: string;
        status?: string;
        result?: Record<string, unknown>;
      }>(`/api/v1/projects/${id}/nodes/${nodeId}/reverse`, {
        async: true,
        ...(includeEdited ? { include_edited_flow: true } : {}),
        // CI-A/F：缺省 read_only；full_capture 仅经人确对话框显式传入
        capture_mode: captureMode,
      });
      if (pollGen !== reversePollAbort.current) return;
      if (r.code === "ARW_BU_L1_NOT_QUALIFIED") {
        setReverseFrozen(false);
        setBusy(false);
        // 封存后后端不应再抛此码；若仍出现则留在地图，不跳摸路
        if (!BROWSER_USE_SEALED) {
          navigate(
            `/projects/${id}/browser-explore?node=${encodeURIComponent(nodeId)}`,
          );
        }
        return;
      }
      if (r.code !== "ARW_OK") {
        finishOnLock({ error: `${r.code}: ${r.message}` });
        return;
      }
      const jobId = r.data?.job_id || "";
      setReverseView(
        applyJobPayload(nodeName, verb, jobId, r.data?.status || "running", r.data?.result, true),
      );
      if (!jobId) {
        finishOnLock({ error: "未返回 job_id，请重试逆向" });
        return;
      }
      // 轮询节点进度，直到非 running
      for (;;) {
        if (pollGen !== reversePollAbort.current) return;
        await new Promise((res) => setTimeout(res, 900));
        if (pollGen !== reversePollAbort.current) return;
        let jr;
        try {
          jr = await getJson<{
            id?: string;
            status?: string;
            result?: Record<string, unknown>;
          }>(`/api/v1/projects/jobs/${jobId}`);
        } catch (pollErr) {
          finishOnLock({
            jobId,
            error: pollErr instanceof Error ? pollErr.message : String(pollErr),
          });
          return;
        }
        if (pollGen !== reversePollAbort.current) return;
        if (jr.code !== "ARW_OK") {
          finishOnLock({
            jobId,
            error: `${jr.code}: ${jr.message}`,
          });
          return;
        }
        const st = jr.data?.status || "";
        const still = st === "running" || st === "queued";
        setReverseView(
          applyJobPayload(nodeName, verb, jobId, st, jr.data?.result, still),
        );
        if (!still) {
          finishOnLock(
            applyJobPayload(nodeName, verb, jobId, st, jr.data?.result, false),
          );
          return;
        }
      }
    } catch (e) {
      finishOnLock({
        error: e instanceof Error ? e.message : String(e),
      });
    } finally {
      if (pollGen === reversePollAbort.current) {
        setBusy(false);
        setBusyLabel("");
        // 锁屏永不自动关；只清 busy
      }
    }
  };

  return (
    <Box sx={{ display: "flex", alignItems: "flex-start" }}>
    <Box sx={{ flex: 1, minWidth: 0 }}>
    <PageFrame
      fullWidth
      title={data ? `功能地图 · ${data.project.name}` : "功能地图"}
      subtitle="两步：① 抓取目录 → ② L1 结构预核才有独立 SOP。结果落本地 Meta；日常只读本地，点「抓取/L1」才回目标系统库。"
    >
      {backBar}
      <Modal
        open={precheckBusy}
        disableEscapeKeyDown
        hideBackdrop={false}
        sx={{ zIndex: (t) => t.zIndex.modal + 2 }}
      >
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
          <Box
            sx={{
              textAlign: "center",
              px: 3,
              py: 4,
              maxWidth: 440,
              borderRadius: 3,
              bgcolor: "background.paper",
              boxShadow: 8,
            }}
          >
            <Box
              component="img"
              src="/arw-precheck-calm.gif"
              alt="耐心等待中"
              sx={{ width: 180, height: 180, objectFit: "contain", mb: 1 }}
            />
            <Typography variant="h6" fontWeight={700} gutterBottom>
              慢慢核呢，喝口水也行
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              正在对照目标系统元数据做结构预核，绝不瞎编。全屏已锁定，完成后会自动解开。
            </Typography>
            <LinearProgress
              variant={
                precheckProgress?.unique_total
                  ? "determinate"
                  : "indeterminate"
              }
              value={
                precheckProgress?.unique_total
                  ? Math.min(
                      100,
                      Math.round(
                        (100 * (precheckProgress.unique_done || 0)) /
                          Math.max(1, precheckProgress.unique_total || 1),
                      ),
                    )
                  : undefined
              }
              sx={{ mb: 1.5, borderRadius: 1 }}
            />
            <Typography variant="body2" color="text.secondary">
              {precheckProgress?.message ||
                busyLabel ||
                "正在跑 L1 结构预核…"}
            </Typography>
            {precheckProgress?.unique_total ? (
              <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.5 }}>
                唯一 FormId {precheckProgress.unique_done ?? 0}/
                {precheckProgress.unique_total}
                {precheckProgress.leaf_total
                  ? ` · 菜单叶 ${precheckProgress.leaf_done ?? 0}/${precheckProgress.leaf_total}`
                  : ""}
                {precheckProgress.workers
                  ? ` · 并行 ${precheckProgress.workers}`
                  : ""}
              </Typography>
            ) : null}
          </Box>
        </Box>
      </Modal>
      <Modal
        open={reverseFrozen}
        disableEscapeKeyDown
        hideBackdrop={false}
        onClose={() => {
          /* 禁止 Esc/点遮罩关锁屏；只能点按钮 */
        }}
        sx={{ zIndex: (t) => t.zIndex.modal + 3 }}
      >
        <Box
          sx={{
            position: "fixed",
            inset: 0,
            bgcolor: "rgba(18, 24, 38, 0.78)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            pointerEvents: "all",
            userSelect: "none",
          }}
          onClick={(e) => e.stopPropagation()}
        >
          <Box
            sx={{
              textAlign: "left",
              px: 3,
              py: 3.5,
              width: "min(560px, 94vw)",
              maxHeight: "90vh",
              overflow: "auto",
              borderRadius: 3,
              bgcolor: "background.paper",
              boxShadow: 8,
            }}
          >
            <Typography variant="h6" fontWeight={800} gutterBottom>
              {reverseAwaitDismiss
                ? reverseView.error
                  ? "逆向已中断 / 报错"
                  : "本轮逆向已结束"
                : "逆向进行中 · 界面已冻结"}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              {reverseView.nodeName}
              {reverseView.verb ? ` · ${reverseView.verb}` : ""}
              {reverseAwaitDismiss
                ? "。可在下方直接做人确（不必先关锁屏）；完成后点「屏幕解锁」查看抽屉结果。"
                : "。正在按节点自动推进，请勿中途乱点。"}
            </Typography>
            {!reverseAwaitDismiss ? (
              <LinearProgress sx={{ mb: 2, borderRadius: 1 }} />
            ) : (
              <Box sx={{ mb: 2 }} />
            )}
            {reverseView.error && reverseAwaitDismiss ? (
              <Alert severity="error" sx={{ mb: 1.5, whiteSpace: "pre-wrap" }}>
                {reverseView.error}
              </Alert>
            ) : (
              <Typography variant="body2" fontWeight={700} sx={{ mb: 1 }}>
                {reverseView.progressMessage || reverseView.message || "排队启动…"}
              </Typography>
            )}
            {reverseView.compareNotice && reverseAwaitDismiss ? (
              <Alert severity="warning" sx={{ mb: 1.5, whiteSpace: "pre-wrap" }}>
                {reverseView.compareNotice}
              </Alert>
            ) : null}
            <Stack spacing={0.75} sx={{ mb: 2, maxHeight: 160, overflow: "auto" }}>
              {(reverseView.progress.length
                ? reverseView.progress
                : [
                    { id: "queued", label: "排队启动", status: "running" },
                    { id: "capture", label: "启动浏览器 · 等待手动登录 · 取证", status: "pending" },
                    { id: "compare", label: "核对端点与字段", status: "pending" },
                    { id: "done", label: "本轮结束", status: "pending" },
                  ]
              ).map((s) => {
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
            {reverseAwaitDismiss &&
            !reverseView.error &&
            reverseView.jobId &&
            reverseView.status !== "running" ? (
              <Box
                sx={{
                  mb: 2,
                  pt: 1.5,
                  borderTop: "1px solid",
                  borderColor: "divider",
                }}
              >
                <Typography variant="subtitle2" sx={{ mb: 1 }}>
                  人确操作（与侧栏抽屉相同，可在此完成）
                </Typography>
                <ReverseHitlPanel view={reverseView} onJobUpdated={applyHitlJobPatch} />
              </Box>
            ) : null}
            <Stack direction="row" spacing={1} flexWrap="wrap">
              {reverseAwaitDismiss ? (
                <Button
                  variant="contained"
                  onClick={() => {
                    setReverseFrozen(false);
                    setReverseAwaitDismiss(false);
                    setReverseOpen(true);
                  }}
                >
                  屏幕解锁
                </Button>
              ) : (
                <Button
                  size="small"
                  color="warning"
                  variant="outlined"
                  onClick={() => setUnlockConfirmOpen(true)}
                >
                  解除冻结（允许操作）
                </Button>
              )}
              <Button
                variant="outlined"
                disabled={!reverseAwaitDismiss}
                onClick={() => {
                  void beginReverseAfterL1(lastReverseIncludeEdited.current);
                }}
              >
                重新逆向
              </Button>
            </Stack>
          </Box>
        </Box>
      </Modal>

      <Dialog
        open={unlockConfirmOpen}
        onClose={() => setUnlockConfirmOpen(false)}
        sx={{ zIndex: (t) => t.zIndex.modal + 4 }}
      >
        <DialogTitle>确认解除冻结？</DialogTitle>
        <DialogContent>
          <DialogContentText>
            逆向过程时间比较长，如果中途操作有可能中断逆向。确认后将解冻界面，允许你操作；后台逆向仍会继续，但请尽量不要再点「逆向」或改节点。
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setUnlockConfirmOpen(false)}>继续等待</Button>
          <Button
            color="warning"
            variant="contained"
            onClick={() => {
              setUnlockConfirmOpen(false);
              setReverseFrozen(false);
              setReverseAwaitDismiss(false);
            }}
          >
            确认解冻
          </Button>
        </DialogActions>
      </Dialog>
      {(busy || pageLoading) && step === "modules" && !precheckBusy && !reverseFrozen ? (
        <Box sx={{ mb: 2 }}>
          <LinearProgress />
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {busyLabel || (pageLoading ? "加载本地目录…" : "处理中…")}
          </Typography>
        </Box>
      ) : null}
      {step === "modules" ? (
        <Stack direction="row" spacing={1} sx={{ mb: 2, flexWrap: "wrap" }} alignItems="center">
          <Button
            variant="contained"
            disabled={busy || pageLoading}
            startIcon={busy && busyLabel.includes("抓取") ? <CircularProgress size={16} color="inherit" /> : undefined}
            onClick={() =>
              askConfirm({
                title: "确认抓取全量功能目录？",
                body: precheckDone
                  ? "将从目标系统库重建目录树（可能需数十秒）。本地已有 L1 预核时，同 FormId 的预核结果会尽量自动恢复，但仍可能打断当前浏览状态。"
                  : "将从目标系统库抓取全量菜单目录（可能需数十秒），并写入本地 Meta。请确认当前项目 SQL/Web 探针已通。",
                confirmLabel: "确认抓取",
                busyLabel: "正在从目标系统库抓取全量菜单目录（可能需数十秒）…",
                run: async () => {
                  const r = await postJson<
                    MapPayload & {
                      discover_meta?: {
                        precheck_restored_leaves?: number;
                        catalog_phase?: string;
                        function_count?: number;
                      };
                    }
                  >(`/api/v1/projects/${id}/discover`, {});
                  if (r.code === "ARW_OK") {
                    const nodes = r.data?.nodes || [];
                    const fn = nodes.filter((n) => n.kind === "function").length;
                    const mod = nodes.filter((n) => n.kind === "module").length;
                    const restored = r.data?.discover_meta?.precheck_restored_leaves ?? 0;
                    const phase = r.data?.discover_meta?.catalog_phase || "";
                    setMsg(
                      restored > 0
                        ? `抓取成功：模块 ${mod} · 功能 ${fn}；已按 FormId 恢复预核 ${restored} 叶（阶段 ${phase}）。`
                        : `① 目录已抓取：模块 ${mod} · 功能 ${fn}。\n② 独立 SOP=0 属正常（抓取只建目录，不算 SOP）。\n③ 请点紫色按钮「L1 结构预核(SOP)」——没有这一步就不会有独立 SOP / 阻断。`,
                    );
                  } else {
                    setMsg(`${r.code}: ${r.message}`);
                  }
                  moduleFnCache.current = {};
                  clearToMapRoot();
                  setModPage(0);
                  await load();
                },
              })
            }
          >
            抓取全量功能目录
          </Button>
          <Button
            variant="contained"
            color="secondary"
            disabled={busy || pageLoading}
            startIcon={busy && busyLabel.includes("L1") ? <CircularProgress size={16} color="inherit" /> : undefined}
            onClick={() => requestFullL1Precheck()}
            sx={
              needL1Guide
                ? {
                    boxShadow: 4,
                    outline: "2px solid",
                    outlineColor: "secondary.main",
                    outlineOffset: 2,
                  }
                : undefined
            }
          >
            {needL1Guide ? "下一步：L1 结构预核(SOP)" : "L1 结构预核(SOP)"}
          </Button>
          {needL1Guide ? (
            <Chip size="small" color="warning" label="SOP 尚未生成" />
          ) : null}
          <Button
            disabled={busy || pageLoading}
            onClick={() =>
              void withBusy("正在跑 L3 REA 有界可达…", async () => {
                const r = await postJson(`/api/v1/projects/${id}/catalog/rea-reach`, {});
                setMsg(`${r.code}: ${r.message}`);
                await load();
              })
            }
          >
            L3 REA有界可达
          </Button>
          <Button
            disabled={busy || pageLoading}
            onClick={() =>
              void withBusy("正在对账 REA 主粮…", async () => {
                const r = await postJson(`/api/v1/projects/${id}/catalog/reconcile`, {});
                setMsg(`${r.code}: ${r.message}`);
                await load();
              })
            }
          >
            REA主粮对账
          </Button>
          <Button component={RouterLink} to={`/projects/${id}/prior`} disabled={busy}>
            先验资料台
          </Button>
          <Button component={RouterLink} to={`/projects/${id}/warehouse`} disabled={busy}>
            资料仓库
          </Button>
          <Button component={RouterLink} to={`/projects/${id}/suspects`} disabled={busy}>
            存疑 ({data?.suspect_count ?? "…"})
          </Button>
          <Button
            disabled={busy || pageLoading}
            onClick={() =>
              void withBusy("刷新本地 Meta…", async () => {
                await load();
                setMsg("已刷新");
              })
            }
          >
            刷新
          </Button>
        </Stack>
      ) : null}

      {needL1Guide && step === "modules" ? (
        <Alert
          severity="warning"
          sx={{ mb: 2 }}
          action={
            <Button
              color="inherit"
              variant="outlined"
              size="small"
              disabled={busy || pageLoading}
              onClick={() => requestFullL1Precheck()}
              sx={{ whiteSpace: "nowrap", ml: 1 }}
            >
              去跑 L1
            </Button>
          }
        >
          <Typography fontWeight={700} gutterBottom>
            下一步：跑「L1 结构预核」才会有独立 SOP
          </Typography>
          <Typography variant="body2">
            你现在只完成了「抓取功能目录」。目录里的模块/功能已经落本地（约{" "}
            {summary?.totals.menu_leaves ?? modulesPaged.total} 叶），但还没有对照目标系统元数据做结构预核，所以
            独立 SOP=0、阻断=0、列表全 0 —— 这是正常阶段，不是抓取失败。
          </Typography>
          <Typography variant="body2" sx={{ mt: 0.75 }}>
            请点上方紫色「下一步：L1 结构预核(SOP)」或右侧「去跑 L1」。L1 可能较久，完成后才会出现可开拆的独立
            SOP。
          </Typography>
        </Alert>
      ) : null}
      {summary && step === "modules" ? (
        <Alert
          severity={modulesPaged.total > 0 ? (precheckDone ? "success" : "info") : "warning"}
          sx={{ mb: 2 }}
        >
          模块 {modulesPaged.total}
          {" · "}
          独立 SOP {summary.totals.sop_ready}
          {summary.totals.sop_ready_leaves != null
            ? `（叶 ${summary.totals.sop_ready_leaves}）`
            : ""}
          {" · "}
          阻断 {summary.totals.blocked ?? 0}
          {summary.totals.blocked_leaves != null
            ? `（叶 ${summary.totals.blocked_leaves}）`
            : ""}
          {" · "}
          REA可达 {summary.totals.rea_ok}
          {" · "}
          待命 {summary.totals.standby}
          {" · "}
          存疑 {summary.totals.suspects}
          {precheckDone && summary.totals.menu_leaves != null ? (
            <Typography variant="body2" sx={{ mt: 0.5 }}>
              口径：SOP/阻断均为「模块内 FormId 去重」后加总
              {summary.dedupe_policy ? `（${summary.dedupe_policy}）` : ""}
              ；括号内为菜单叶原数。全库菜单叶 {summary.totals.menu_leaves}
              {summary.totals.sop_ready_leaves != null &&
              summary.totals.blocked_leaves != null
                ? ` · 叶合计 ${summary.totals.sop_ready_leaves + summary.totals.blocked_leaves}`
                : ""}
              。
            </Typography>
          ) : null}
          {modulesPaged.total === 0 ? (
            <Typography variant="body2" sx={{ mt: 0.5 }}>
              本地尚无模块。请先「抓取全量功能目录」。
            </Typography>
          ) : null}
        </Alert>
      ) : null}
      {msg ? (
        <Alert
          severity={busy ? "info" : "info"}
          sx={{ mb: 2, whiteSpace: "pre-wrap" }}
          onClose={busy ? undefined : () => setMsg("")}
          icon={busy ? <CircularProgress size={18} /> : undefined}
        >
          {msg}
        </Alert>
      ) : null}

      {step === "modules" ? (
        <Typography variant="h6" sx={{ mb: 1.5 }}>
          ① 模块列表
        </Typography>
      ) : null}

      {step === "modules" ? (
        <Box sx={{ width: "100%" }}>
          <Typography variant="body1" color="text.secondary" sx={{ mb: 1.5 }}>
            点击模块进入全屏列表（分页 {pageSize}/页，共 {modulesPaged.total}）
          </Typography>
          <Table size="medium" sx={{ width: "100%" }}>
            <TableHead>
              <TableRow>
                <TableCell sx={{ fontWeight: 800, fontSize: "1.125rem" }}>模块</TableCell>
                <TableCell sx={{ fontWeight: 800, fontSize: "1.125rem" }}>独立SOP</TableCell>
                <TableCell sx={{ fontWeight: 800, fontSize: "1.125rem" }}>阻断待确认</TableCell>
                <TableCell sx={{ fontWeight: 800, fontSize: "1.125rem" }}>REA</TableCell>
                <TableCell sx={{ fontWeight: 800, fontSize: "1.125rem" }}>待命</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {modulesPaged.rows.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5}>
                    <Typography color="text.secondary">
                      {pageLoading || busy
                        ? "加载中…"
                        : "暂无模块。若刚点抓取且接口 200，请看上方提示是否写明「抓取成功」；否则点「刷新」。"}
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                modulesPaged.rows.map((m) => (
                  <TableRow
                    key={m.module_id}
                    hover
                    sx={{
                      cursor: busy ? "wait" : "pointer",
                      opacity: busy ? 0.6 : 1,
                      "& td": { py: 2.25, fontSize: "1.125rem" },
                    }}
                    onClick={() => {
                      if (!busy) void openModule(m);
                    }}
                  >
                    <TableCell sx={{ fontWeight: 800 }}>{m.module_name}</TableCell>
                    <TableCell sx={{ fontWeight: 800 }}>{m.sop_ready}</TableCell>
                    <TableCell sx={{ fontWeight: 800 }}>{m.blocked}</TableCell>
                    <TableCell>{m.rea_ok}</TableCell>
                    <TableCell>{m.standby}</TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
          <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
            <Button disabled={modPage <= 0} onClick={() => setModPage((p) => p - 1)}>
              上一页
            </Button>
            <Button
              disabled={(modPage + 1) * pageSize >= modulesPaged.total}
              onClick={() => setModPage((p) => p + 1)}
            >
              下一页
            </Button>
          </Stack>
        </Box>
      ) : null}

      {step === "functions" ? (
        <Box sx={{ width: "100%" }}>
          <Stack direction="row" spacing={1} sx={{ mb: 1 }} alignItems="center" flexWrap="wrap">
            <Button
              size="small"
              variant="outlined"
              color="secondary"
              disabled={busy || pageLoading || !activeModule}
              startIcon={
                busy && busyLabel.includes("模块预核") ? (
                  <CircularProgress size={14} color="inherit" />
                ) : undefined
              }
              onClick={() => {
                if (!activeModule || !id) return;
                const mod = activeModule;
                askConfirm({
                  title: `确认模块预核「${mod.module_name}」？`,
                  body: "仅重核本模块下功能叶，判定规则与全量 L1 相同（不降精准）。其它模块不动。本模块里已经改过的业务流程图会被清掉。将占用预核锁，期间不能并行跑其它预核。",
                  confirmLabel: "确认模块预核",
                  busyLabel: `正在跑模块预核「${mod.module_name}」（同 L1 判定，仅本模块）…`,
                  run: async () => {
                    const r = await postJson<{
                      sop_ready?: number;
                      blocked?: number;
                      functions?: number;
                      unique_form_ids_checked?: number;
                      scope?: string;
                      module_id?: string;
                    }>(`/api/v1/projects/${id}/catalog/structure-precheck`, {
                      module_id: mod.module_id,
                    });
                    if (r.code === "ARW_OK") {
                      const d = r.data || {};
                      setMsg(
                        `模块预核完成：叶 ${d.functions ?? "?"} · 独立SOP ${d.sop_ready ?? 0} · 阻断 ${d.blocked ?? 0}` +
                          (d.unique_form_ids_checked != null
                            ? ` · 唯一FormId ${d.unique_form_ids_checked}`
                            : ""),
                      );
                    } else {
                      setMsg(`${r.code}: ${r.message}`);
                    }
                    await reloadModuleFns(mod);
                    await load();
                  },
                });
              }}
            >
              本模块预核
            </Button>
            <Typography variant="body1" color="text.secondary">
              仅重核当前模块；规则与全量 L1 相同。单叶请进详情用「功能重新预核」。
            </Typography>
          </Stack>
          <Tabs
            value={moduleTab}
            onChange={(_, v: ModuleTab) => {
              setModuleTab(v);
              setSelectedId(null);
            }}
            sx={{ borderBottom: 1, borderColor: "divider", mb: 1 }}
          >
            <Tab value="sop" label={`独立SOP (${sopList.length})`} />
            <Tab
              value="blocked"
              label={`阻断待确认 · 叶 ${blockedList.length}`}
            />
            <Tab value="catalog" label={`目录叶 (${catalogList.length})`} />
          </Tabs>
          {moduleTab === "catalog" && catalogList.length > 0 ? (
            <Alert
              severity="warning"
              sx={{ mb: 1 }}
              action={
                <Button
                  color="inherit"
                  size="small"
                  disabled={busy}
                  onClick={() => {
                    setStep("modules");
                    requestFullL1Precheck();
                  }}
                >
                  去跑 L1
                </Button>
              }
            >
              这些是「仅目录」叶（catalog_only），还不是独立 SOP。请回模块列表跑「L1
              结构预核」——抓取不会自动生成 SOP。
            </Alert>
          ) : null}
          {listForTab.length === 0 ? (
            <Alert severity="warning" sx={{ mb: 1 }}>
              当前 Tab 无数据。
              {moduleTab !== "catalog" && catalogList.length > 0
                ? "可切换到「目录叶」，或回上一级跑 L1。"
                : "可返回模块列表重新抓取或预核。"}
            </Alert>
          ) : null}
          <Table size="medium" sx={{ width: "100%", tableLayout: "fixed" }}>
            <TableHead>
              <TableRow>
                <TableCell sx={{ fontWeight: 800, width: "16%", fontSize: "1.125rem" }}>功能</TableCell>
                <TableCell sx={{ fontWeight: 800, width: "16%", fontSize: "1.125rem" }}>做什么</TableCell>
                <TableCell sx={{ fontWeight: 800, width: "28%", fontSize: "1.125rem" }}>
                  {moduleTab === "blocked" ? "阻断原因" : moduleTab === "catalog" ? "预核状态" : "说明/易混"}
                </TableCell>
                <TableCell sx={{ fontWeight: 800, width: "14%", fontSize: "1.125rem" }}>状态</TableCell>
                <TableCell sx={{ fontWeight: 800, width: "10%", fontSize: "1.125rem" }}>闭环确认</TableCell>
                <TableCell sx={{ fontWeight: 800, width: "16%", fontSize: "1.125rem" }}>FormId</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {listForTab.map((n) => {
                const d = drafts[n.id];
                const closed = d ? d.closed_loop : !!n.closed_loop;
                const reasonCode = String(
                  (n.structure as { reason?: string } | undefined)?.reason || "",
                );
                return (
                  <TableRow
                    key={n.id}
                    hover
                    selected={selectedId === n.id}
                    sx={{ cursor: "pointer", "& td": { py: 2, verticalAlign: "top", fontSize: "1.0625rem" } }}
                    onClick={() => openDetail(n)}
                  >
                    <TableCell sx={{ minWidth: 160 }}>
                      <Typography fontWeight={800} sx={{ fontSize: "1.125rem" }}>{n.name}</Typography>
                      {d ? <Chip size="small" label="未保存" sx={{ mt: 0.5 }} /> : null}
                    </TableCell>
                    <TableCell sx={{ minWidth: 140 }}>{whatItDoes(n, d)}</TableCell>
                    <TableCell sx={{ minWidth: 220 }}>
                      {moduleTab === "blocked" && reasonCode ? (
                        <Stack spacing={0.5}>
                          <Chip size="small" color="warning" label={reasonCode} />
                          <Typography variant="body2">
                            {STRUCTURE_REASON_MAP[reasonCode] || whatProblem(n, d)}
                          </Typography>
                        </Stack>
                      ) : (
                        <Typography variant="body2">{whatProblem(n, d)}</Typography>
                      )}
                    </TableCell>
                    <TableCell sx={{ minWidth: 120 }}>
                      <Chip
                        size="small"
                        color={isSopGrade(n.sop_grade) ? "success" : "warning"}
                        label={statusLabel(n)}
                      />
                    </TableCell>
                    <TableCell sx={{ fontWeight: closed ? 800 : 600, color: closed ? "success.dark" : "text.secondary" }}>
                      {closed ? "已确认" : "未确认"}
                    </TableCell>
                    <TableCell sx={{ fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace", fontSize: "1rem", fontWeight: 700 }}>
                      {formIdOf(n) || "—"}
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
          {listForTab.length === 0 ? <Alert severity="info">当前 Tab 无条目</Alert> : null}
        </Box>
      ) : null}

      {step === "detail" && selected && currentDraft && id ? (
        <MapDetailWizard
          projectId={id}
          node={selected}
          draft={currentDraft}
          onDraft={patchDraft}
          busy={busy}
          onBackToList={() => setStep("functions")}
          onRefreshNode={async () => {
            if (activeModule) {
              await openModule(activeModule, {
                stayOnDetailId: selected.id,
                preferTab: moduleTab,
                forceReload: true,
              });
            } else {
              await load();
            }
          }}
          onSaveOnly={async () => {
            setBusy(true);
            try {
              let gold: unknown[] = [];
              try {
                gold = JSON.parse(currentDraft.goldText) as unknown[];
              } catch {
                throw new Error("黄金样例 JSON 非法");
              }
              const r = await patchJson<Node>(`/api/v1/projects/${id}/map/nodes/${selected.id}`, {
                closed_loop: currentDraft.closed_loop,
                verb: currentDraft.verb,
                confuse_with: currentDraft.confuse_with,
                gold_samples: gold,
              });
              if (r.code !== "ARW_OK") throw new Error(`${r.code}: ${r.message}`);
              setMsg(`${r.code}: ${r.message}`);
              setDrafts((prev) => {
                const next = { ...prev };
                delete next[selected.id];
                return next;
              });
              if (activeModule) {
                await openModule(activeModule, {
                  stayOnDetailId: selected.id,
                  preferTab: moduleTab,
                  forceReload: true,
                });
              }
            } finally {
              setBusy(false);
            }
          }}
          onSaveAndStandby={async () => {
            setBusy(true);
            try {
              let gold: unknown[] = [];
              try {
                gold = JSON.parse(currentDraft.goldText) as unknown[];
              } catch {
                throw new Error("黄金样例 JSON 非法");
              }
              const save = await patchJson<Node>(
                `/api/v1/projects/${id}/map/nodes/${selected.id}`,
                {
                  closed_loop: currentDraft.closed_loop,
                  verb: currentDraft.verb,
                  confuse_with: currentDraft.confuse_with,
                  gold_samples: gold,
                },
              );
              if (save.code !== "ARW_OK") throw new Error(`${save.code}: ${save.message}`);
              const st = await postJson(`/api/v1/projects/${id}/nodes/${selected.id}/standby`, {});
              if (st.code !== "ARW_OK") throw new Error(`${st.code}: ${st.message}`);
              setMsg(`${st.code}: 已保存并升待命`);
              setDrafts((prev) => {
                const next = { ...prev };
                delete next[selected.id];
                return next;
              });
              await load();
              if (activeModule) {
                await openModule(activeModule, {
                  stayOnDetailId: selected.id,
                  preferTab: moduleTab,
                  forceReload: true,
                });
              }
            } finally {
              setBusy(false);
            }
          }}
          onReverse={async () => {
            // 无 L1 → 摸路工作台；有 L1 → 直接 REA 逆向（不弹取证模式）
            if (!(await ensureQualifiedL1())) return;
            const profile = selected.structure?.profile;
            const flow =
              profile && typeof profile === "object"
                ? (profile as { business_flow?: { status?: string } }).business_flow
                : undefined;
            if (flow?.status === "human_edited") {
              setReverseEditOpen(true);
              return;
            }
            pendingReverseIncludeEdited.current = false;
            await startReverse(false, "read_only");
          }}
        />
      ) : null}

      <Dialog
        open={!!confirmJob}
        onClose={() => {
          if (!busy) setConfirmJob(null);
        }}
        disableEscapeKeyDown={busy}
      >
        <DialogTitle>{confirmJob?.title || "确认操作"}</DialogTitle>
        <DialogContent>
          <DialogContentText sx={{ whiteSpace: "pre-wrap" }}>
            {confirmJob?.body}
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button disabled={busy} onClick={() => setConfirmJob(null)}>
            取消
          </Button>
          <Button
            variant="contained"
            color="primary"
            disabled={busy || !confirmJob}
            onClick={() => {
              const job = confirmJob;
              if (!job) return;
              setConfirmJob(null);
              void withBusy(job.busyLabel, job.run);
            }}
          >
            {confirmJob?.confirmLabel || "确认"}
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={reverseEditOpen}
        onClose={() => {
          setReverseEditOpen(false);
          pendingReverseIncludeEdited.current = false;
          void beginReverseAfterL1(false);
        }}
      >
        <DialogTitle>带上你改过的业务流程图？</DialogTitle>
        <DialogContent>
          <DialogContentText>
            这张图已经保存过修改，还没再核查。确认后只作为参考带入逆向，不会当成可注入的单据顺序。取消则不带这张图，逆向照常进行。
          </DialogContentText>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => {
              setReverseEditOpen(false);
              pendingReverseIncludeEdited.current = false;
              void beginReverseAfterL1(false);
            }}
          >
            不带这张图
          </Button>
          <Button
            variant="contained"
            onClick={() => {
              setReverseEditOpen(false);
              pendingReverseIncludeEdited.current = true;
              void beginReverseAfterL1(true);
            }}
          >
            带上这一版
          </Button>
        </DialogActions>
      </Dialog>

      {backFooter}
    </PageFrame>
    </Box>
    <ReverseJobDrawer
      open={reverseOpen}
      view={reverseView}
      onClose={() => setReverseOpen(false)}
      onJobUpdated={applyHitlJobPatch}
    />
    </Box>
  );
}
