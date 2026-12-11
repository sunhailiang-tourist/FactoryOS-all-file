/**
 * 先验资料台 · S0b-UI + E1-d 真库接线。
 * 作用：搜→批→库；旗 off 整页 fixture；ARW_PRIOR_ENABLED∧LIBRARY on 时资料库读写真 API。
 * 上游：新建项目「探测并创建」成功默认进入（?from=create）；亦可从地图/列表进入。
 * 下游：步骤走完或末步「下一步」进功能地图；liveSearch 时查找/预览走真 API。
 * 查找：点「开始/重新查找资料」须先弹窗确认可编辑关键词（默认项目名），空名禁抓。
 * 预览：点列表 → 有 .cache 则只读回填显示；无缓存显示「未爬取」。网络抓取仅右上角「爬取数据/重新爬取」（同 URL 覆盖）。fixture 仍 mockFetchToDoc。
 * 爬虫门禁：真搜/预览前探活；死→弹窗拉起→loading→「拉起成功」再继续。
 * 门禁：不改 discover/map/reverse；关旗 ≡ fixture，零写盘。
 */
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Alert,
  Backdrop,
  Box,
  Button,
  Checkbox,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  Divider,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Paper,
  Stack,
  Step,
  StepLabel,
  Stepper,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import { Link as RouterLink, useNavigate, useParams, useSearchParams } from "react-router-dom";
import PageFrame from "../../../platform/PageFrame";
import { getJson } from "../../../platform/apiClient";
import {
  INITIAL_CANDIDATES,
  INITIAL_DOCS,
  INITIAL_FOLDERS,
  LIBRARY_CHIP_ORDER,
  RULES_FOLDER_LABEL,
  SUPPLEMENT_FOLDER_LABEL,
  folderForChannel,
  PRIOR_STEPS,
  channelLabel,
  inferCandidateChannel,
  kindLabel,
  mockFetchToDoc,
  type PriorCandidate,
  type PriorDoc,
  type PriorFolder,
  type PriorStepId,
} from "../prior/fixtureData";
import {
  addManualPriorCandidate,
  approvePriorCandidate,
  clearLibraryForReingest,
  confirmOfficial,
  createPriorFolder,
  deleteConnectConfig,
  deletePriorDoc,
  deletePriorFolder,
  deleteRuleDoc,
  fetchConnectConfig,
  fetchCrawlerStatus,
  fetchPriorDoc,
  fetchPriorInbox,
  fetchPriorLibrary,
  fetchPriorPreviewCache,
  fetchPriorReconcile,
  fetchPriorStatus,
  fetchPriorUrlPreview,
  fetchRuleDocContent,
  fetchRuleDocs,
  fetchSupplementDocContent,
  fetchSupplementDocs,
  isOk,
  mapApiDoc,
  mapApiFolders,
  patchPriorDoc,
  previewLikelyNeedsBrowser,
  rejectPriorCandidate,
  runPriorSearch,
  savePriorPreviewCacheBody,
  startCrawler,
  uploadConnectConfig,
  uploadPriorFile,
  uploadRuleDoc,
  uploadSupplementDoc,
  deleteSupplementDoc,
  type ConnectConfigStatus,
  type PriorReconcilePayload,
} from "../prior/priorApi";
import {
  GitHubRepoPreview,
  type GithubBundle,
} from "../prior/GitHubRepoPreview";
import { PriorContentImages } from "../prior/PriorContentImages";
import { PriorFetchProgress } from "../prior/PriorFetchProgress";
import {
  WebApiFoxPreview,
  type WebApiCatalog,
} from "../prior/WebApiFoxPreview";

/** inbox API 行 → 查找步候选（含已批，供默认勾选 + 缓存预览）。 */
function mapInboxCandidates(
  rows: Array<{
    id: string;
    title: string;
    url: string;
    domain?: string;
    kind?: string;
    tier?: string;
    version_hint?: string;
    summary?: string;
    approvable?: boolean;
    official_pending?: boolean;
    channel?: string;
    source?: string;
    status?: string;
    doc_id?: string;
  }>,
): PriorCandidate[] {
  return rows
    .filter((c) => {
      const st = c.status || "pending";
      return st !== "rejected" && c.kind !== "noise";
    })
    .map((c) => {
      const channel = inferCandidateChannel({
        channel: c.channel,
        officialPending: !!c.official_pending,
        domain: c.domain,
        url: c.url,
      });
      return {
        id: c.id,
        title: c.title,
        url: c.url,
        domain: c.domain || "",
        kind: (c.kind as PriorCandidate["kind"]) || "api_doc",
        versionHint: `${channelLabel(channel)} · ${c.tier || c.version_hint || "?"}`,
        summary: c.summary || "",
        approvable: c.approvable,
        officialPending: !!c.official_pending,
        tier: c.tier,
        channel,
        source: c.source,
        inboxStatus:
          c.status === "approved" || c.status === "rejected" || c.status === "pending"
            ? c.status
            : "pending",
        docId: c.doc_id || undefined,
      };
    });
}

/** 已入库（同源 URL）的候选 → 默认勾选。 */
function selectionFromIngested(
  candList: PriorCandidate[],
  docList: PriorDoc[],
): Record<string, boolean> {
  const next: Record<string, boolean> = {};
  for (const c of candList) {
    if (
      c.inboxStatus === "approved" ||
      docList.some((d) => d.approved && d.sourceUrl === c.url)
    ) {
      next[c.id] = true;
    }
  }
  return next;
}

/** 查找资料 / 选择文件：同尺寸主操作按钮。 */
const PRIOR_ACTION_BTN_SX = {
  fontWeight: 800,
  minWidth: 220,
  height: 48,
  px: 4,
  fontSize: "1rem",
  bgcolor: "#0B5FFF",
  boxShadow: "none",
  "&:hover": { bgcolor: "#0847C7", boxShadow: "none" },
} as const;

/** 模块内主操作区：上下左右居中。 */
const PRIOR_ACTION_ZONE_SX = {
  minHeight: 168,
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  justifyContent: "center",
  gap: 1,
} as const;

/** 查找步渠道 Tab / 资料库夹 Tab：同一套下划线菜单。 */
const PRIOR_MENU_TABS_WRAP_SX = {
  bgcolor: "#F0F4FF",
  border: "1px solid",
  borderColor: "rgba(11,95,255,0.22)",
  borderRadius: 1.5,
  px: 1.25,
  pt: 1.25,
  pb: 0.5,
  mb: 1,
  boxShadow: "0 1px 0 rgba(11,95,255,0.08)",
} as const;

const PRIOR_MENU_TABS_SX = {
  minHeight: 48,
  "& .MuiTabs-indicator": {
    height: 3,
    borderRadius: "3px 3px 0 0",
    bgcolor: "#0B5FFF",
  },
  "& .MuiTabs-scrollButtons": {
    color: "#0B5FFF",
  },
} as const;

const PRIOR_MENU_TAB_SX = {
  minHeight: 48,
  px: 1.75,
  py: 1,
  textTransform: "none",
  fontSize: "0.95rem",
  fontWeight: 700,
  color: "text.secondary",
  "&.Mui-selected": {
    color: "#0B5FFF",
    fontWeight: 800,
  },
} as const;

const LIBRARY_ALL_TAB = "全部";

export default function PriorDeskPage() {
  const { id: projectId } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  /** 建项探测成功后的默认落地；仅影响文案，不改后端。 */
  const fromCreate = searchParams.get("from") === "create";
  const mapPath = `/projects/${projectId}/map`;
  const [activeStep, setActiveStep] = useState(0);
  const stepId = PRIOR_STEPS[activeStep]?.id ?? "inbox";

  const [candidates, setCandidates] = useState<PriorCandidate[]>([]);
  const [searching, setSearching] = useState(false);
  const [searched, setSearched] = useState(false);
  const [selected, setSelected] = useState<Record<string, boolean>>({});
  /** 候选预览（入库前）：点「预览」查看 Agent 整理稿。 */
  const [previewCandidateId, setPreviewCandidateId] = useState<string | null>(null);
  /** 入库前编辑稿：candidateId → 已保存正文；入库时优先生效。 */
  const [candidateDrafts, setCandidateDrafts] = useState<Record<string, string>>({});
  const [folders, setFolders] = useState<PriorFolder[]>(INITIAL_FOLDERS);
  const [docs, setDocs] = useState<PriorDoc[]>(INITIAL_DOCS);
  const [activeFolder, setActiveFolder] = useState(LIBRARY_ALL_TAB);
  const [activeDocId, setActiveDocId] = useState<string | null>(null);
  const [toast, setToast] = useState("");
  const [toastSeverity, setToastSeverity] = useState<"success" | "warning" | "info">("success");
  const [newFolderName, setNewFolderName] = useState("");
  const [newNoteName, setNewNoteName] = useState("");
  const [dragDocId, setDragDocId] = useState<string | null>(null);
  const [skipOpen, setSkipOpen] = useState(false);
  /** 资料库步：核查仓库只读对账弹窗（不写盘）。 */
  const [reconcileOpen, setReconcileOpen] = useState(false);
  const [reconcileLoading, setReconcileLoading] = useState(false);
  const [reconcileError, setReconcileError] = useState("");
  const [reconcileData, setReconcileData] = useState<PriorReconcilePayload | null>(null);
  /** 查找前：确认关键词（默认项目名，可编辑；不静默改项目 system_label）。 */
  const [keywordDialogOpen, setKeywordDialogOpen] = useState(false);
  const [keywordDraft, setKeywordDraft] = useState("");
  /** 勾选「辅助/默认不批」候选前的引导确认。 */
  const [auxSelectConfirm, setAuxSelectConfirm] = useState<{
    id: string;
    title: string;
  } | null>(null);
  /** 库内已有资料时，再次入库须确认「清空后按勾选重入」。 */
  const [reingestOpen, setReingestOpen] = useState(false);
  const [pendingIngestOverride, setPendingIngestOverride] = useState<
    Record<string, string> | undefined
  >(undefined);
  const [projectLabel, setProjectLabel] = useState("");
  const [lastSearchKeyword, setLastSearchKeyword] = useState("");
  /** 规则文档：live 时真落「系统规则文档/」；fixture 仅内存。 */
  const [ruleDocs, setRuleDocs] = useState<{ id: string; name: string; size: number }[]>([]);
  /** 补充资料：live 时真落「补充资料/」；fixture 仅内存；与规则文档状态分立。 */
  const [supplementDocs, setSupplementDocs] = useState<{ id: string; name: string; size: number }[]>(
    [],
  );
  /** 连接配置（真上传 → 项目组/{项目}/连接配置/connect.env）。 */
  const [connectStatus, setConnectStatus] = useState<ConnectConfigStatus | null>(null);
  const [connectBusy, setConnectBusy] = useState(false);
  /** 保存/入库全屏 loading（资料库整改 L2）。 */
  const [saveBusy, setSaveBusy] = useState(false);
  const [busyLabel, setBusyLabel] = useState("处理中…");
  /** E1-d：后端 prior 旗 on 时资料库走真 API；默认 false（fixture）。 */
  const [liveLibrary, setLiveLibrary] = useState(false);
  /** E6：Agent 真搜旗；off 时查找仍 mock。 */
  const [liveSearch, setLiveSearch] = useState(false);
  /** 爬虫门禁：死→弹窗→拉起 loading→成功后再搜/预览。 */
  const [crawlerPhase, setCrawlerPhase] = useState<
    "closed" | "prompt" | "starting" | "success" | "failed"
  >("closed");
  const [crawlerDetail, setCrawlerDetail] = useState("");
  const crawlerWaiterRef = useRef<{ resolve: (ok: boolean) => void } | null>(null);

  const activeDoc = useMemo(
    () => docs.find((d) => d.id === activeDocId) ?? null,
    [docs, activeDocId],
  );
  const docsInFolder = useMemo(
    () => docs.filter((d) => d.folder === activeFolder),
    [docs, activeFolder],
  );
  const approvedCount = docs.filter((d) => d.approved).length;
  const keywordTrimmed = keywordDraft.trim();
  const keywordEmpty = !keywordTrimmed;

  useEffect(() => {
    if (!projectId) return;
    let cancelled = false;
    (async () => {
      const r = await getJson<{ name?: string; system_label?: string }>(
        `/api/v1/projects/${projectId}`,
      );
      if (cancelled) return;
      if (r.code === "ARW_OK" && r.data) {
        const label = String(r.data.system_label || r.data.name || "").trim();
        setProjectLabel(label);
      }
      // E1-d：探测 prior 旗；on 则拉真库，off 保持 fixture
      const st = await fetchPriorStatus(projectId);
      if (cancelled) return;
      if (isOk(st.code) && st.data?.enabled) {
        setLiveLibrary(true);
        setLiveSearch(Boolean(st.data.agent_search));
        const lib = await fetchPriorLibrary(projectId);
        if (cancelled) return;
        if (isOk(lib.code) && lib.data?.enabled) {
          setFolders(
            mapApiFolders(lib.data.folders).length
              ? mapApiFolders(lib.data.folders)
              : INITIAL_FOLDERS,
          );
          setDocs((lib.data.docs || []).map((d) => mapApiDoc(d)));
        }
        if (st.data.agent_search) {
          const inbox = await fetchPriorInbox(projectId);
          if (!cancelled && isOk(inbox.code) && inbox.data?.enabled) {
            const mapped = mapInboxCandidates(inbox.data.candidates || []);
            if (mapped.length) {
              const libDocs = (lib.data?.docs || []).map((d) => mapApiDoc(d));
              setCandidates(mapped);
              setSelected(selectionFromIngested(mapped, libDocs));
              setSearched(true);
              const first =
                mapped.find((c) =>
                  libDocs.some((d) => d.approved && d.sourceUrl === c.url),
                ) || mapped[0];
              if (first) setPreviewCandidateId(first.id);
            }
          }
        }
        const cc = await fetchConnectConfig(projectId);
        if (!cancelled && isOk(cc.code) && cc.data) {
          setConnectStatus(cc.data);
        }
      } else {
        setLiveLibrary(false);
        setLiveSearch(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  /** 真库模式：打开文档时按需拉 body（不把 docs 放依赖，避免循环）。 */
  useEffect(() => {
    if (!liveLibrary || !projectId || !activeDocId) return;
    let cancelled = false;
    (async () => {
      const r = await fetchPriorDoc(projectId, activeDocId);
      if (cancelled || !isOk(r.code) || !r.data?.doc) return;
      const mapped = mapApiDoc(r.data.doc, r.data.body || "");
      setDocs((ds) =>
        ds.map((d) => {
          if (d.id !== activeDocId) return d;
          if (d.body) return { ...mapped, body: d.body };
          return mapped;
        }),
      );
    })();
    return () => {
      cancelled = true;
    };
  }, [liveLibrary, projectId, activeDocId]);

  const showToast = (msg: string, severity: "success" | "warning" | "info" = "success") => {
    setToastSeverity(severity);
    setToast(msg);
  };

  /** §7.1.4：默认可勾选对齐 approvable / approvable_ids；辅助档须页面弹窗二次确认。 */
  const toggleSelect = (cid: string) => {
    const c = candidates.find((x) => x.id === cid);
    if (!c) return;
    if (c.kind === "noise") {
      showToast("散帖/噪声不可勾选", "warning");
      return;
    }
    if (selected[cid]) {
      setSelected((s) => ({ ...s, [cid]: false }));
      return;
    }
    if (c.officialPending) {
      showToast("官网域待确认：请先点「确认官网」", "warning");
      return;
    }
    const defaultOk = c.approvable !== false && c.tier !== "aux";
    if (!defaultOk) {
      setAuxSelectConfirm({ id: c.id, title: c.title });
      return;
    }
    setSelected((s) => ({ ...s, [cid]: true }));
  };

  const confirmAuxSelect = () => {
    if (!auxSelectConfirm) return;
    const id = auxSelectConfirm.id;
    setAuxSelectConfirm(null);
    setSelected((s) => ({ ...s, [id]: true }));
  };

  /** §7.1.6 人点选确认官网域。 */
  const confirmOfficialCandidate = async (cid: string) => {
    const c = candidates.find((x) => x.id === cid);
    if (!c || !projectId) return;
    if (!window.confirm(`确认将官网域「${c.domain}」登记为项目 official 源？`)) {
      return;
    }
    const r = await confirmOfficial(projectId, {
      host: c.domain,
      baseUrl: c.url,
      candidateId: c.id,
    });
    if (!isOk(r.code) || r.data?.ok === false) {
      showToast(r.message || "确认官网失败", "warning");
      return;
    }
    setCandidates((list) =>
      list.map((x) =>
        x.domain === c.domain || x.id === c.id
          ? { ...x, officialPending: false, approvable: true }
          : x,
      ),
    );
    showToast(`已确认官网域 ${c.domain}`, "success");
  };

  /** 打开关键词确认弹窗；确认后才执行查找。 */
  const requestStartSearch = () => {
    if (searching) return;
    const seed = (lastSearchKeyword || projectLabel || "").trim();
    setKeywordDraft(seed);
    setKeywordDialogOpen(true);
  };

  /**
   * 真抓前探活爬虫：已就绪直接过；否则弹窗等人点「拉起爬虫服务」。
   * 返回 Promise：成功 true / 取消或失败 false。
   */
  const ensureCrawlerReady = useCallback((): Promise<boolean> => {
    if (!liveSearch || !projectId) return Promise.resolve(true);
    return (async () => {
      try {
        const st = await fetchCrawlerStatus(projectId);
        if (isOk(st.code) && st.data?.ready) return true;
        const detail =
          st.data?.detail ||
          st.data?.last_error ||
          st.message ||
          "爬虫服务未就绪";
        setCrawlerDetail(String(detail));
        return await new Promise<boolean>((resolve) => {
          crawlerWaiterRef.current = { resolve };
          setCrawlerPhase("prompt");
        });
      } catch (e) {
        setCrawlerDetail(String(e));
        return await new Promise<boolean>((resolve) => {
          crawlerWaiterRef.current = { resolve };
          setCrawlerPhase("prompt");
        });
      }
    })();
  }, [liveSearch, projectId]);

  const finishCrawlerWait = (ok: boolean) => {
    const w = crawlerWaiterRef.current;
    crawlerWaiterRef.current = null;
    setCrawlerPhase("closed");
    w?.resolve(ok);
  };

  const onStartCrawlerService = () => {
    if (!projectId) return;
    setCrawlerPhase("starting");
    void (async () => {
      try {
        const r = await startCrawler(projectId);
        if (isOk(r.code) && r.data?.ok && r.data?.ready) {
          setCrawlerDetail(r.data.message || "拉起成功");
          setCrawlerPhase("success");
          window.setTimeout(() => finishCrawlerWait(true), 900);
          return;
        }
        setCrawlerDetail(
          r.data?.detail || r.data?.message || r.message || "拉起失败",
        );
        setCrawlerPhase("failed");
      } catch (e) {
        setCrawlerDetail(String(e));
        setCrawlerPhase("failed");
      }
    })();
  };

  /** 确认关键词后执行查找（mock；E6 真联网同入口）。 */
  const confirmAndStartSearch = () => {
    const kw = keywordDraft.trim();
    if (!kw) {
      showToast("查找关键词不能为空：名称决定 Agent 去哪些结果里匹配", "warning");
      return;
    }
    setKeywordDialogOpen(false);
    setLastSearchKeyword(kw);
    // 四渠道搜本身不依赖浏览器爬虫；热身推迟到需 browser_md 的预览/抓取
    executeSearch(kw);
  };

  /** 按已确认关键词跑 Agent 查找；liveSearch 走 E6，否则 mock。 */
  const executeSearch = (keyword: string) => {
    if (searching) return;
    setSearching(true);
    setPreviewCandidateId(null);
    if (liveSearch && projectId) {
      showToast(`Agent 正按「${keyword}」在四渠道查找…`, "info");
      void (async () => {
        const r = await runPriorSearch(projectId, keyword);
        setSearching(false);
        if (!isOk(r.code) || r.data?.enabled === false) {
          showToast(r.data?.reason || r.message || "搜索未开启或失败", "warning");
          return;
        }
        if (r.data?.ok === false) {
          showToast(
            `搜索未拿到结果：${(r.data.reasons || []).join("; ") || "渠道失败"}`,
            "warning",
          );
          setCandidates([]);
          setSearched(true);
          setActiveStep(1);
          return;
        }
        // 拉全量 inbox（pending+已批）：已入库的继续展示并默认勾选，预览走缓存
        const inbox = await fetchPriorInbox(projectId);
        const lib = await fetchPriorLibrary(projectId);
        const libDocs =
          isOk(lib.code) && lib.data?.docs
            ? lib.data.docs.map((d) => mapApiDoc(d))
            : docs;
        if (isOk(lib.code) && lib.data?.docs) {
          setDocs(libDocs);
          if (lib.data.folders) setFolders(mapApiFolders(lib.data.folders));
        }
        let list =
          isOk(inbox.code) && inbox.data?.candidates
            ? mapInboxCandidates(inbox.data.candidates)
            : mapInboxCandidates(r.data?.candidates || []);
        if (!list.length) {
          list = mapInboxCandidates(r.data?.candidates || []);
        }
        const synced = selectionFromIngested(list, libDocs);
        setCandidates(list);
        setSelected(synced);
        setCandidateDrafts({});
        setSearched(true);
        const prefer =
          list.find((c) => synced[c.id]) ||
          list.find((c) => c.channel === "openapi" && c.tier === "core") ||
          list.find((c) => c.channel === "official" && c.kind === "api_doc") ||
          list.find((c) => c.tier === "core") ||
          list[0];
        setPreviewCandidateId(prefer?.id ?? null);
        const accepted = r.data?.accepted ?? 0;
        const skipped = r.data?.skipped_existing ?? 0;
        const approvedKept = r.data?.approved_kept ?? 0;
        const dropped = r.data?.dropped ?? 0;
        const checkedN = Object.values(synced).filter(Boolean).length;
        if (accepted === 0 && (skipped > 0 || approvedKept > 0 || checkedN > 0)) {
          showToast(
            `关键词「${keyword}」· 已显示库内/已批 ${checkedN || approvedKept} 条（默认勾选）。改勾选后入库会清空旧库重入；不选点「下一步」直接进资料库。`,
            "info",
          );
        } else {
          showToast(
            `关键词「${keyword}」· 新入 pending ${accepted} 条（跳过已有 ${skipped} · 丢弃非法/noise ${dropped}）；已批默认勾选 ${checkedN} 条`,
            "success",
          );
        }
        setActiveStep(1);
      })();
      return;
    }
    showToast(
      `Agent 正按「${keyword}」在默认四渠道查找并整理…（mock · 未真联网）`,
      "info",
    );
    window.setTimeout(() => {
      setCandidates(INITIAL_CANDIDATES);
      setSelected({});
      setCandidateDrafts({});
      setSearching(false);
      setSearched(true);
      const first = INITIAL_CANDIDATES.find((c) => c.kind !== "noise") ?? INITIAL_CANDIDATES[0];
      setPreviewCandidateId(first?.id ?? null);
      showToast(
        `关键词「${keyword}」· 已整理 ${INITIAL_CANDIDATES.length} 条候选：请预览 → 勾选 → 入库`,
        "success",
      );
      setActiveStep(1);
    }, 900);
  };

  /** 查找步改正文 → 写 .cache/preview 原档 + 会话草稿；入库迁缓存即最新稿。 */
  const saveCandidateDraft = async (candidateId: string, body: string) => {
    setCandidateDrafts((d) => ({ ...d, [candidateId]: body }));
    const c = candidates.find((x) => x.id === candidateId);
    if (liveSearch && projectId && c?.url) {
      const r = await savePriorPreviewCacheBody(projectId, {
        url: c.url,
        body,
        channel: c.channel || null,
      });
      if (!isOk(r.code) || r.data?.ok === false) {
        showToast(r.message || r.data?.error || "写缓存失败，草稿仅留在本页内存", "warning");
        return;
      }
      showToast("已写入预览缓存原档；入库将迁移此最新稿", "success");
      return;
    }
    showToast("已保存草稿（fixture/未 live：仅本页内存）", "info");
  };

  /** §7.2 REJECT：live → reject API；fixture → 本地移除勾选并标拒。 */
  const rejectCandidate = async (candidateId: string) => {
    const c = candidates.find((x) => x.id === candidateId);
    if (!c) return;
    if (!window.confirm(`拒绝候选「${c.title}」？`)) return;
    if (liveSearch && projectId) {
      const r = await rejectPriorCandidate(projectId, candidateId, "user_reject");
      if (!isOk(r.code)) {
        showToast(r.message || "拒绝失败", "warning");
        return;
      }
    }
    setCandidates((cs) => cs.filter((x) => x.id !== candidateId));
    setSelected((s) => {
      const n = { ...s };
      delete n[candidateId];
      return n;
    });
    setCandidateDrafts((d) => {
      const n = { ...d };
      delete n[candidateId];
      return n;
    });
    if (previewCandidateId === candidateId) setPreviewCandidateId(null);
    showToast(`已拒绝：${c.title}${liveSearch ? "（已写 inbox）" : ""}`, "info");
  };

  /** 默认入库文件夹：与渠道 Tab 同名（文件名不变）。 */
  const folderForCandidate = (c: PriorCandidate): string =>
    folderForChannel(inferCandidateChannel(c), c.tier);

  /** 将勾选候选 mock 转文档入库；返回新入库数 / 已在库数。 */
  const saveSelectedToLibrary = (
    draftOverride?: Record<string, string>,
  ): { saved: number; already: number } => {
    const drafts = { ...candidateDrafts, ...(draftOverride || {}) };
    const picks = candidates.filter((c) => selected[c.id]);
    if (!picks.length) return { saved: 0, already: 0 };
    const nextDocs = [...docs];
    const stillSelected = { ...selected };
    let saved = 0;
    let already = 0;
    let lastDoc: PriorDoc | null = null;
    for (const c of picks) {
      const folder = folderForCandidate(c);
      const base = mockFetchToDoc(c, folder);
      const draft = drafts[c.id];
      const doc: PriorDoc =
        draft != null && base.approved
          ? {
              ...base,
              body: draft,
              contentSha256: `pre-edit-${c.id}-${Date.now().toString(36)}`,
            }
          : base;
      if (!doc.approved) {
        showToast(`「${c.title}」演示为 fetch_failed，未入库（散帖默认拒绝）`, "warning");
        delete stillSelected[c.id];
        continue;
      }
      const existing = nextDocs.find((d) => d.approved && d.sourceUrl === c.url);
      if (existing) {
        // 已在库：若有入库前编辑稿，同步更新正文
        if (draft != null) {
          const idx = nextDocs.findIndex((d) => d.id === existing.id);
          if (idx >= 0) {
            nextDocs[idx] = {
              ...existing,
              body: draft,
              contentSha256: `pre-edit-${c.id}-${Date.now().toString(36)}`,
            };
            lastDoc = nextDocs[idx];
          }
        } else {
          lastDoc = existing;
        }
        already += 1;
        stillSelected[c.id] = true;
        continue;
      }
      nextDocs.push(doc);
      stillSelected[c.id] = true;
      lastDoc = doc;
      saved += 1;
    }
    setDocs(nextDocs);
    setSelected(stillSelected);
    if (lastDoc) {
      setActiveFolder(lastDoc.folder);
    }
    return { saved, already };
  };

  /** 有库内文档时再次入库 → 先确认清空；否则直接入。返回 need_confirm | boolean。 */
  const requestIngest = async (
    draftOverride?: Record<string, string>,
  ): Promise<"need_confirm" | boolean> => {
    if (!searched) {
      showToast("请先点击「开始查找资料」", "warning");
      return false;
    }
    const picks = candidates.filter((c) => selected[c.id]);
    if (!picks.length) {
      showToast("请先预览并勾选要入库的资料", "warning");
      return false;
    }
    const libN = docs.filter((d) => d.approved).length;
    if (liveLibrary && projectId && libN > 0) {
      setPendingIngestOverride(draftOverride);
      setReingestOpen(true);
      return "need_confirm";
    }
    return ingestSelected(draftOverride);
  };

  const confirmReingest = async () => {
    if (!projectId) return;
    setReingestOpen(false);
    setBusyLabel("正在清空本项目旧入库资料…");
    setSaveBusy(true);
    try {
      const r = await clearLibraryForReingest(projectId);
      if (!isOk(r.code) || r.data?.ok === false) {
        showToast(r.message || "清空旧库失败", "warning");
        return;
      }
      setDocs([]);
      setCandidates((cs) =>
        cs.map((c) =>
          c.inboxStatus === "approved"
            ? { ...c, inboxStatus: "pending" as const, docId: undefined }
            : c,
        ),
      );
      setBusyLabel("旧库已清空，开始按勾选重新入库（GitHub 仓较慢，请稍候）…");
      await ingestSelected(pendingIngestOverride);
    } finally {
      setSaveBusy(false);
      setPendingIngestOverride(undefined);
    }
  };

  /** 入库选中：fixture 写内存；live 时 upload 真盘（人批=批准）。 */
  const ingestSelected = async (draftOverride?: Record<string, string>) => {
    if (!searched) {
      showToast("请先点击「开始查找资料」", "warning");
      return false;
    }
    const picks = candidates.filter((c) => selected[c.id]);
    if (!picks.length) {
      showToast("请先预览并勾选要入库的资料", "warning");
      return false;
    }
    // §7.1.4：入库守卫 — official_pending / noise 拦截；aux 已在 toggleSelect 二次确认
    const blocked = picks.filter((c) => c.kind === "noise" || c.officialPending);
    if (blocked.some((c) => c.officialPending)) {
      showToast("含官网待确认项：请先 confirmOfficial /「确认官网」", "warning");
      return false;
    }
    if (draftOverride) {
      setCandidateDrafts((d) => ({ ...d, ...draftOverride }));
    }
    if (liveLibrary && projectId) {
      // E2/E6：真搜候选走 approve 闸；否则（仅库旗）仍可 upload mock 正文
      if (liveSearch) {
        let saved = 0;
        let failed = 0;
        const failReasons: string[] = [];
        const folderHits: Record<string, number> = {};
        const drafts = { ...candidateDrafts, ...(draftOverride || {}) };
        // 入库前：人改稿先落 .cache 原档，批准只迁缓存（不用 body_override 旁路）
        for (const c of picks) {
          const draft = drafts[c.id];
          if (draft == null || !c.url) continue;
          const wr = await savePriorPreviewCacheBody(projectId, {
            url: c.url,
            body: draft,
            channel: c.channel || null,
          });
          if (!isOk(wr.code) || wr.data?.ok === false) {
            const why = wr.message || wr.data?.error || "未知";
            failReasons.push(`${c.title}: ${why}`);
            showToast(`「${c.title}」改稿写缓存失败：${why}`, "warning");
            failed += 1;
          }
        }
        for (let i = 0; i < picks.length; i += 1) {
          const c = picks[i]!;
          setBusyLabel(
            `正在入库 ${i + 1}/${picks.length}：${c.title.slice(0, 36)}…`,
          );
          if (c.kind === "noise") {
            showToast(`「${c.title}」散帖默认拒绝`, "warning");
            failed += 1;
            continue;
          }
          if (c.officialPending) {
            showToast(`「${c.title}」官网待确认，跳过`, "warning");
            failed += 1;
            continue;
          }
          const r = await approvePriorCandidate(projectId, c.id);
          if (!isOk(r.code) || r.data?.ok === false) {
            const why =
              (r.data as { detail?: string; message?: string; error?: string } | undefined)
                ?.detail ||
              (r.data as { message?: string } | undefined)?.message ||
              (r.data as { error?: string } | undefined)?.error ||
              r.message ||
              "未知错误";
            failReasons.push(`${c.title}: ${why}`);
            showToast(`批准失败：${c.title} — ${why}`, "warning");
            failed += 1;
            continue;
          }
          const doc = r.data?.doc;
          if (doc) {
            const mapped = mapApiDoc(doc);
            setDocs((ds) => [...ds.filter((d) => d.id !== mapped.id), mapped]);
            folderHits[mapped.folder] = (folderHits[mapped.folder] || 0) + 1;
          } else {
            const fb = folderForCandidate(c);
            folderHits[fb] = (folderHits[fb] || 0) + 1;
          }
          if (r.data?.fetch_fallback) {
            showToast(
              `「${c.title}」抓取失败，已写入摘要笔记 → ${doc ? mapApiDoc(doc).folder : folderForCandidate(c)}`,
              "warning",
            );
          }
          saved += 1;
        }
        const lib = await fetchPriorLibrary(projectId);
        if (isOk(lib.code) && lib.data?.docs) {
          setDocs(lib.data.docs.map((d) => mapApiDoc(d)));
          if (lib.data.folders) setFolders(mapApiFolders(lib.data.folders));
        }
        const folderSummary = Object.entries(folderHits)
          .map(([f, n]) => `「${f}」${n} 份`)
          .join("、");
        if (saved > 0) {
          const topFolder =
            Object.entries(folderHits).sort((a, b) => b[1] - a[1])[0]?.[0] ||
            folderForCandidate(picks[0]!);
          setActiveFolder(topFolder);
          const failHint =
            failed && failReasons.length
              ? `；${failed} 条失败（${failReasons[0]}${failReasons.length > 1 ? "…" : ""}）`
              : failed
                ? `；${failed} 条失败`
                : "";
          showToast(
            `已批准入库 ${saved} 份 → ${folderSummary || topFolder}${failHint}`,
            failed ? "warning" : "success",
          );
          setActiveDocId(null);
          setActiveStep(2);
          return true;
        }
        showToast(
          failed
            ? `入库未成功（${failed} 条失败${failReasons[0] ? `：${failReasons[0]}` : ""}）`
            : "无新增批准",
          "warning",
        );
        return false;
      }
      const drafts = { ...candidateDrafts, ...(draftOverride || {}) };
      let saved = 0;
      let skipped = 0;
      const nextDocs = [...docs];
      for (const c of picks) {
        if (c.kind === "noise") {
          skipped += 1;
          showToast(`「${c.title}」散帖默认拒绝，未入库`, "warning");
          continue;
        }
        const folder = folderForCandidate(c);
        const base = mockFetchToDoc(c, folder);
        if (!base.approved) {
          skipped += 1;
          continue;
        }
        const body = drafts[c.id] ?? base.body;
        const existing = nextDocs.find((d) => d.approved && d.sourceUrl === c.url);
        if (existing) {
          skipped += 1;
          continue;
        }
        const blob = new Blob([body], { type: "text/markdown" });
        const r = await uploadPriorFile(projectId, blob, {
          filename: base.name,
          folder,
          searchKeyword: lastSearchKeyword || null,
        });
        if (!isOk(r.code) || !r.data?.doc) {
          showToast(r.message || `入库失败：${c.title}`, "warning");
          continue;
        }
        nextDocs.push(mapApiDoc(r.data.doc, body));
        saved += 1;
      }
      setDocs(nextDocs);
      if (saved > 0) {
        const lastFolder = folderForCandidate(picks[picks.length - 1]!);
        setActiveFolder(lastFolder);
        showToast(`已入库 ${saved} 份 →「${lastFolder}」（真写盘）`, "success");
        setActiveDocId(null);
        setActiveStep(2);
        return true;
      }
      if (skipped > 0) {
        showToast("无新增入库（已在库或已拒绝）", "info");
        setActiveStep(2);
        return true;
      }
      return false;
    }
    const { saved, already } = saveSelectedToLibrary(draftOverride);
    if (saved > 0 || already > 0) {
      if (saved > 0) {
        const lastFolder = folderForCandidate(picks[picks.length - 1]!);
        setActiveFolder(lastFolder);
        showToast(`已入库 ${saved} 份 →「${lastFolder}」（mock）`, "success");
      } else {
        showToast(`已选 ${already} 份均在库中，进入资料库`, "info");
      }
      setActiveDocId(null);
      setActiveStep(2);
      return true;
    }
    return false;
  };

  const goStep = (idx: number) => {
    const targetId = PRIOR_STEPS[idx]?.id ?? "inbox";
    // 从上一步回到预览勾选：已入库文档默认保持勾选
    if ((targetId === "inbox" || targetId === "approve") && searched && candidates.length) {
      const synced = selectionFromIngested(candidates, docs);
      setSelected(synced);
      const firstIngested = candidates.find((c) => synced[c.id]);
      if (firstIngested) setPreviewCandidateId(firstIngested.id);
    }
    setActiveStep(idx);
    setToast("");
  };

  /** 资料台走完（或跳过）→ 原业务：功能地图。不进入结构化/分发/升格。 */
  const exitToMap = () => {
    navigate(mapPath);
  };

  const advanceOrExit = () => {
    if (stepId === "library" || activeStep >= PRIOR_STEPS.length - 1) {
      exitToMap();
      return;
    }
    goStep(activeStep + 1);
  };

  const onClickDirectNext = () => {
    setSkipOpen(true);
  };

  const onConfirmSkip = () => {
    setSkipOpen(false);
    // 跳过先验剩余步骤 → 直接回功能地图
    exitToMap();
  };

  const formatReconcileBytes = (n: number | null | undefined) => {
    if (n == null || Number.isNaN(Number(n))) return "—";
    const v = Number(n);
    if (v < 1024) return `${v} B`;
    if (v < 1024 * 1024) return `${(v / 1024).toFixed(1)} KB`;
    return `${(v / 1024 / 1024).toFixed(2)} MB`;
  };

  /** 仅资料库步：打开只读对账弹窗；不改入库/爬取逻辑。 */
  const openLibraryReconcile = () => {
    setReconcileOpen(true);
    setReconcileError("");
    setReconcileData(null);
    if (!projectId || !liveLibrary) {
      setReconcileData({
        ok: true,
        enabled: false,
        summary: {
          cache_count: 0,
          ingested_count: 0,
          missing_count: 0,
          library_doc_count: docs.filter((d) => d.approved).length,
          library_empty: docs.filter((d) => d.approved).length === 0,
        },
        rows: [],
      });
      return;
    }
    setReconcileLoading(true);
    void (async () => {
      try {
        const r = await fetchPriorReconcile(projectId);
        if (!isOk(r.code) || !r.data) {
          setReconcileError(r.message || "对账加载失败");
          return;
        }
        setReconcileData(r.data);
      } catch (e) {
        setReconcileError(e instanceof Error ? e.message : "对账加载失败");
      } finally {
        setReconcileLoading(false);
      }
    })();
  };

  const onConfirmReconcileExit = async () => {
    setReconcileOpen(false);
    setBusyLabel("核查完成，进入功能地图…");
    setSaveBusy(true);
    try {
      showToast("核查完成，进入功能地图", "success");
      await new Promise((r) => setTimeout(r, 280));
      exitToMap();
    } finally {
      setSaveBusy(false);
    }
  };

  const onSaveAndNext = async () => {
    if (stepId === "inbox" || stepId === "approve") {
      if (!searched) {
        showToast("请先点击「开始查找资料」", "warning");
        return;
      }
      const picks = candidates.filter((c) => selected[c.id]);
      if (!picks.length) {
        // 不选 = 跳过入库，直接进资料库看已有内容
        showToast("未勾选，跳过入库，进入资料库", "info");
        const libIdx = PRIOR_STEPS.findIndex((s) => s.id === "library");
        goStep(libIdx >= 0 ? libIdx : activeStep + 1);
        return;
      }
      setBusyLabel("正在批准入库，请稍候…");
      setSaveBusy(true);
      try {
        const r = await requestIngest();
        if (r === "need_confirm") {
          /* 弹窗确认；busy 交 confirmReingest */
          return;
        }
      } finally {
        setSaveBusy(false);
      }
      return;
    }
    // ③ 资料库确认完毕 → 原抓取/地图流程
    if (stepId === "library") {
      setBusyLabel("正在进入功能地图…");
      setSaveBusy(true);
      try {
        showToast("先验资料已确认，进入功能地图", "success");
        await new Promise((r) => setTimeout(r, 280));
        exitToMap();
      } finally {
        setSaveBusy(false);
      }
      return;
    }
    advanceOrExit();
  };

  const createFolder = async () => {
    const name = newFolderName.trim();
    if (!name) return;
    if (folders.some((f) => f.name === name)) {
      showToast("文件夹已存在", "warning");
      return;
    }
    if (liveLibrary && projectId) {
      const r = await createPriorFolder(projectId, name);
      if (!isOk(r.code) || r.data?.enabled === false) {
        showToast(r.message || "新建文件夹失败", "warning");
        return;
      }
      const lib = await fetchPriorLibrary(projectId);
      if (isOk(lib.code) && lib.data?.folders) {
        setFolders(mapApiFolders(lib.data.folders));
      } else {
        setFolders((f) => [...f, { id: `f_${Date.now()}`, name }]);
      }
    } else {
      setFolders((f) => [...f, { id: `f_${Date.now()}`, name }]);
    }
    setNewFolderName("");
    setActiveFolder(name);
    showToast(`已新建文件夹：${name}${liveLibrary ? "（已写盘）" : ""}`);
  };

  const deleteFolder = async (name: string) => {
    const folder = folders.find((f) => f.name === name);
    if (!folder || folder.system) {
      showToast("系统文件夹不可删", "warning");
      return;
    }
    const childDocs = docs.filter((d) => d.folder === name);
    if (childDocs.length) {
      if (!window.confirm(`文件夹「${name}」内有 ${childDocs.length} 个文档，确认一并删除？`)) {
        return;
      }
    }
    if (liveLibrary && projectId) {
      const r = await deletePriorFolder(projectId, folder.id, childDocs.length > 0);
      if (!isOk(r.code)) {
        showToast(r.message || "删除文件夹失败", "warning");
        return;
      }
    }
    setFolders((fs) => fs.filter((f) => f.name !== name));
    setDocs((ds) => ds.filter((d) => d.folder !== name));
    if (activeFolder === name) {
      setActiveFolder(folders.find((f) => f.name !== name)?.name || LIBRARY_ALL_TAB);
    }
    showToast(`已删除文件夹：${name}${liveLibrary ? "（已写盘）" : ""}`);
  };

  const createNote = async () => {
    const name = (newNoteName.trim() || "未命名笔记.md").replace(/[\\/]/g, "_");
    const fileName = name.endsWith(".md") ? name : `${name}.md`;
    const body = `# ${name}\n\n（手建笔记）\n`;
    const noteFolder =
      activeFolder === LIBRARY_ALL_TAB ||
      activeFolder === RULES_FOLDER_LABEL ||
      activeFolder === SUPPLEMENT_FOLDER_LABEL
        ? "笔记"
        : activeFolder;
    if (liveLibrary && projectId) {
      const blob = new Blob([body], { type: "text/markdown" });
      const r = await uploadPriorFile(projectId, blob, {
        filename: fileName,
        folder: noteFolder,
        searchKeyword: lastSearchKeyword || null,
      });
      if (!isOk(r.code) || !r.data?.doc) {
        showToast(r.message || "新建笔记失败", "warning");
        return;
      }
      const mapped = mapApiDoc(r.data.doc, body);
      setDocs((d) => [...d.filter((x) => x.id !== mapped.id), mapped]);
      setActiveFolder(mapped.folder || noteFolder);
      setActiveDocId(mapped.id);
      setNewNoteName("");
      showToast(`已新建并写盘：${mapped.name}`);
      return;
    }
    const doc: PriorDoc = {
      id: `note-${Date.now()}`,
      name: fileName,
      folder: noteFolder,
      previewKind: "markdown",
      contentSha256: `fixture-note-${Date.now()}`,
      approved: true,
      body,
    };
    setDocs((d) => [...d, doc]);
    setActiveFolder(noteFolder);
    setActiveDocId(doc.id);
    setNewNoteName("");
    showToast(`已新建：${doc.name}`);
  };

  const deleteDoc = async (docId: string) => {
    const doc = docs.find((d) => d.id === docId);
    if (!doc) return;
    if (!window.confirm(`删除文档「${doc.name}」？`)) return;
    if (liveLibrary && projectId) {
      let r = await deletePriorDoc(projectId, docId);
      if (!isOk(r.code)) {
        showToast(r.message || "删除失败", "warning");
        return;
      }
      // §7.4：被引用 → source_missing 警告；确认后仍可删（不静默改 CT）
      if (r.data?.source_missing && r.data?.deleted === false) {
        const refs = (r.data.refs || [])
          .map((x) => `${x.table || "?"}:${x.id || "?"}`)
          .join(", ");
        if (
          !window.confirm(
            `source_missing：该文档仍被三表引用（${refs || "有引用"}）。确认删除？不会静默改 CT/R5。`,
          )
        ) {
          showToast("已取消删除（source_missing）", "info");
          return;
        }
        r = await deletePriorDoc(projectId, docId, { confirmSourceMissing: true });
        if (!isOk(r.code) || r.data?.deleted === false) {
          showToast(r.message || "确认删除失败", "warning");
          return;
        }
      }
    }
    setDocs((ds) => ds.filter((d) => d.id !== docId));
    if (activeDocId === docId) setActiveDocId(null);
    showToast(`已删除：${doc.name}${liveLibrary ? "（已写盘）" : ""}`);
  };

  /** §7.4 文档改名 → PATCH name。 */
  const renameDoc = async (docId: string) => {
    const doc = docs.find((d) => d.id === docId);
    if (!doc) return;
    const next = window.prompt("重命名文档", doc.name);
    if (next == null) return;
    const name = next.trim();
    if (!name || name === doc.name) return;
    if (liveLibrary && projectId) {
      const r = await patchPriorDoc(projectId, docId, { name: name });
      if (!isOk(r.code) || !r.data?.doc) {
        showToast(r.message || "改名失败", "warning");
        return;
      }
      const mapped = mapApiDoc(r.data.doc, doc.body);
      setDocs((ds) => ds.map((d) => (d.id === docId ? { ...mapped, body: d.body } : d)));
      showToast(`已改名：${name}（真写盘）`, "success");
      return;
    }
    setDocs((ds) => ds.map((d) => (d.id === docId ? { ...d, name } : d)));
    showToast(`已改名：${name}`, "success");
  };

  /** 保存预览编辑后的正文；live → PATCH body 真写盘。 */
  const saveDocBody = async (docId: string, body: string) => {
    if (liveLibrary && projectId) {
      const r = await patchPriorDoc(projectId, docId, { body });
      if (!isOk(r.code) || !r.data?.doc) {
        showToast(r.message || "保存失败", "warning");
        return;
      }
      const mapped = mapApiDoc(r.data.doc, body);
      setDocs((ds) => ds.map((d) => (d.id === docId ? { ...mapped, body } : d)));
      showToast("已保存文档正文（真写盘）", "success");
      return;
    }
    setDocs((ds) =>
      ds.map((d) =>
        d.id === docId
          ? { ...d, body, contentSha256: `edited-${docId}-${Date.now().toString(36)}` }
          : d,
      ),
    );
    showToast("已保存编辑后的文档（fixture 内存态）", "success");
  };

  const onDropToFolder = async (folderName: string) => {
    if (!dragDocId) return;
    if (liveLibrary && projectId) {
      const r = await patchPriorDoc(projectId, dragDocId, { folder: folderName });
      if (!isOk(r.code) || !r.data?.doc) {
        showToast(r.message || "移动失败", "warning");
        setDragDocId(null);
        return;
      }
      const mapped = mapApiDoc(r.data.doc);
      setDocs((ds) =>
        ds.map((d) =>
          d.id === dragDocId ? { ...mapped, body: d.body } : d,
        ),
      );
      setDragDocId(null);
      showToast(`已移动到「${folderName}」（已写盘）`);
      return;
    }
    setDocs((ds) =>
      ds.map((d) => (d.id === dragDocId ? { ...d, folder: folderName } : d)),
    );
    setActiveFolder(folderName);
    setDragDocId(null);
    showToast(`已移动到「${folderName}」`);
  };

  const refreshRuleDocs = useCallback(async () => {
    if (!projectId || !liveLibrary) return;
    const r = await fetchRuleDocs(projectId);
    if (!isOk(r.code) || !r.data?.items) return;
    setRuleDocs(
      r.data.items.map((it) => ({
        id: `rule-${it.name}`,
        name: it.name,
        size: it.bytes,
      })),
    );
  }, [projectId, liveLibrary]);

  const refreshSupplementDocs = useCallback(async () => {
    if (!projectId || !liveLibrary) return;
    const r = await fetchSupplementDocs(projectId);
    if (!isOk(r.code) || !r.data?.items) return;
    setSupplementDocs(
      r.data.items.map((it) => ({
        id: `supp-${it.name}`,
        name: it.name,
        size: it.bytes,
      })),
    );
  }, [projectId, liveLibrary]);

  useEffect(() => {
    if (liveLibrary && projectId) void refreshRuleDocs();
  }, [liveLibrary, projectId, refreshRuleDocs]);

  useEffect(() => {
    if (liveLibrary && projectId) void refreshSupplementDocs();
  }, [liveLibrary, projectId, refreshSupplementDocs]);

  const onPickRuleDocs = async (files: FileList | File[] | null) => {
    if (!files || (files instanceof FileList ? !files.length : !files.length)) return;
    const list = files instanceof FileList ? Array.from(files) : files;
    if (liveLibrary && projectId) {
      let okN = 0;
      for (const f of list) {
        const r = await uploadRuleDoc(projectId, f);
        if (isOk(r.code) && r.data?.ok) okN += 1;
        else showToast(r.message || `上传失败：${f.name}`, "warning");
      }
      await refreshRuleDocs();
      if (okN) showToast(`已上传 ${okN} 份到「系统规则文档/」`, "success");
      return;
    }
    const added = list.map((f) => ({
      id: `rule-${Date.now()}-${f.name}-${f.size}`,
      name: f.name,
      size: f.size,
    }));
    setRuleDocs((prev) => [...added, ...prev]);
    showToast(`已登记 ${added.length} 份规则文档（fixture · 未真写盘）`, "info");
  };

  const removeRuleDoc = async (id: string) => {
    const row = ruleDocs.find((r) => r.id === id);
    if (liveLibrary && projectId && row) {
      const r = await deleteRuleDoc(projectId, row.name);
      if (!isOk(r.code)) {
        showToast(r.message || "删除失败", "warning");
        return;
      }
      await refreshRuleDocs();
      return;
    }
    setRuleDocs((prev) => prev.filter((r) => r.id !== id));
  };

  const onPickSupplementDocs = async (files: FileList | File[] | null) => {
    if (!files || (files instanceof FileList ? !files.length : !files.length)) return;
    const list = files instanceof FileList ? Array.from(files) : files;
    if (liveLibrary && projectId) {
      let okN = 0;
      for (const f of list) {
        const r = await uploadSupplementDoc(projectId, f);
        if (isOk(r.code) && r.data?.ok) okN += 1;
        else showToast(r.message || `上传失败：${f.name}`, "warning");
      }
      await refreshSupplementDocs();
      if (okN) showToast(`已上传 ${okN} 份到「补充资料/」`, "success");
      return;
    }
    const added = list.map((f) => ({
      id: `supp-${Date.now()}-${f.name}-${f.size}`,
      name: f.name,
      size: f.size,
    }));
    setSupplementDocs((prev) => [...added, ...prev]);
    showToast(`已登记 ${added.length} 份补充资料（fixture · 未真写盘）`, "info");
  };

  const removeSupplementDoc = async (id: string) => {
    const row = supplementDocs.find((r) => r.id === id);
    if (liveLibrary && projectId && row) {
      const r = await deleteSupplementDoc(projectId, row.name);
      if (!isOk(r.code)) {
        showToast(r.message || "删除失败", "warning");
        return;
      }
      await refreshSupplementDocs();
      return;
    }
    setSupplementDocs((prev) => prev.filter((r) => r.id !== id));
  };

  const refreshConnectStatus = useCallback(async () => {
    if (!projectId || !liveLibrary) return;
    const r = await fetchConnectConfig(projectId);
    if (isOk(r.code) && r.data) setConnectStatus(r.data);
  }, [projectId, liveLibrary]);

  const onUploadConnectEnv = async (files: FileList | File[] | null) => {
    if (!projectId || !liveLibrary) {
      showToast("请先开启先验资料台后再上传连接配置", "warning");
      return;
    }
    if (!files || !files.length) return;
    const file = files instanceof FileList ? files[0] : files[0];
    if (!file) return;
    setConnectBusy(true);
    try {
      const r = await uploadConnectConfig(projectId, file);
      if (isOk(r.code) && r.data?.present) {
        setConnectStatus(r.data);
        showToast(r.data.message || "连接配置已保存", "success");
      } else {
        showToast(r.message || r.data?.message || "上传失败", "warning");
      }
    } finally {
      setConnectBusy(false);
    }
  };

  const onRemoveConnectEnv = async () => {
    if (!projectId || !liveLibrary) return;
    if (!window.confirm("确认删除项目连接配置 connect.env？")) return;
    setConnectBusy(true);
    try {
      const r = await deleteConnectConfig(projectId);
      if (isOk(r.code)) {
        setConnectStatus(r.data || { present: false });
        showToast("已删除连接配置", "info");
      }
    } finally {
      setConnectBusy(false);
    }
  };

  /**
   * 连接 BASE_URL → 真写 inbox（OpenAPI 核心可批）并默认勾选，可批准入库。
   * 同时保留其它已入库项的勾选态。
   */
  const onUseConnectBaseUrl = async () => {
    const url = String(connectStatus?.base_url || "").trim();
    if (!url) {
      showToast("连接配置中无 BASE_URL", "warning");
      return;
    }
    if (!liveSearch || !projectId) {
      showToast("请先开启先验真搜后再填入 BASE_URL", "warning");
      return;
    }
    setConnectBusy(true);
    try {
      const r = await addManualPriorCandidate(projectId, {
        url,
        channel: "openapi",
        title: "OpenAPI · 连接配置 BASE_URL",
        fromConnect: true,
      });
      if (!isOk(r.code) || !r.data?.candidate) {
        showToast(r.message || r.data?.detail || "BASE_URL 写入 inbox 失败", "warning");
        return;
      }
      const mapped = mapInboxCandidates([r.data.candidate]);
      const added = mapped[0];
      if (!added) {
        showToast("BASE_URL 候选解析失败", "warning");
        return;
      }
      setCandidates((prev) => {
        const rest = prev.filter(
          (c) =>
            c.id !== added.id &&
            c.id !== "connect_base_url" &&
            c.url.replace(/\/$/, "") !== url.replace(/\/$/, ""),
        );
        const nextList = [added, ...rest];
        setSelected((prevSel) => {
          const synced = selectionFromIngested(nextList, docs);
          const merged: Record<string, boolean> = { ...synced };
          for (const [k, v] of Object.entries(prevSel)) {
            if (v) merged[k] = true;
          }
          merged[added.id] = true; // OpenAPI BASE_URL 默认勾选，可入库
          delete merged.connect_base_url;
          return merged;
        });
        return nextList;
      });
      setSearched(true);
      setPreviewCandidateId(added.id);
      setActiveStep(1);
      showToast(
        "已将 BASE_URL 写入 OpenAPI 候选并勾选；可爬取预览，入库会进「OpenAPI」夹。已入库项勾选已保留。",
        "success",
      );
    } finally {
      setConnectBusy(false);
    }
  };

  return (
    <PageFrame
      fullWidth
      title="先验资料台"
      subtitle={
        fromCreate
          ? "建项探测已通过 · 请先收集可靠资料，再继续功能地图（可暂跳过）。"
          : "外到内 · 界面演示（假数据）。确认习惯后再接真搜索/落盘/R1。"
      }
    >
      <Stack spacing={2} sx={{ width: "100%" }}>
        {fromCreate ? (
          <Alert severity="success">
            <strong>项目已创建</strong>
            ：连通探测只证明「连得上」。请先「开始查找资料」并勾选保存；走完步骤后进入功能地图。
            「直接下一步」可跳过但会二次确认。项目 id：
            <code>{projectId}</code>
          </Alert>
        ) : (
          <Alert severity="info">
            <strong>演示模式</strong>
            ：未调用后端先验 API，不改 R1–R5。项目 id：<code>{projectId}</code>
            。请走完步骤后反馈是否习惯；确认「界面流程确认」后再接线。
          </Alert>
        )}

        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap alignItems="center">
          {!fromCreate ? (
            <Button component={RouterLink} to={mapPath} variant="outlined">
              回功能地图
            </Button>
          ) : null}
          <Chip
            label={
              liveSearch
                ? "search=live · library=live"
                : liveLibrary
                  ? "search=fixture · library=live"
                  : "search=fixture · library=fixture"
            }
            color={liveSearch ? "success" : "warning"}
            size="small"
          />
          {!liveSearch ? (
            <Chip
              size="small"
              color="warning"
              label="预览=fixture·禁止当真抓"
            />
          ) : (
            <Chip size="small" color="success" label="预览=fetch-url 真抓" />
          )}
          <Chip label={`库内文档 ${approvedCount}`} size="small" />
          <Chip label={`规则文档 ${ruleDocs.length}`} size="small" />
          <Chip label={`补充资料 ${supplementDocs.length}`} size="small" />
        </Stack>

        {toast ? (
          <Alert severity={toastSeverity} onClose={() => setToast("")}>
            {toast}
          </Alert>
        ) : null}

        <Paper variant="outlined" sx={{ p: 2 }}>
          <Stepper activeStep={activeStep} alternativeLabel>
            {PRIOR_STEPS.map((s, i) => (
              <Step key={s.id} completed={i < activeStep}>
                <StepLabel
                  optional={
                    <Typography variant="caption" color="text.secondary">
                      {s.hint}
                    </Typography>
                  }
                  onClick={() => goStep(i)}
                  sx={{ cursor: "pointer" }}
                >
                  {s.label}
                </StepLabel>
              </Step>
            ))}
          </Stepper>
        </Paper>

        {stepId === "inbox" || stepId === "approve" ? (
          <InboxPanel
            projectId={projectId}
            liveSearch={liveSearch}
            candidates={candidates}
            selected={selected}
            candidateDrafts={candidateDrafts}
            ingestedUrls={new Set(
              docs.filter((d) => d.approved && d.sourceUrl).map((d) => d.sourceUrl as string),
            )}
            searching={searching}
            searched={searched}
            previewCandidateId={previewCandidateId}
            onToggle={toggleSelect}
            onPreview={(id) => setPreviewCandidateId(id)}
            setPreviewCandidateId={setPreviewCandidateId}
            onSaveCandidateDraft={saveCandidateDraft}
            onReject={rejectCandidate}
            onConfirmOfficial={confirmOfficialCandidate}
            onStartSearch={requestStartSearch}
            onIngest={async (draftOverride) => {
              setBusyLabel("正在批准入库，请稍候…");
              setSaveBusy(true);
              try {
                const r = await requestIngest(draftOverride);
                if (r === "need_confirm") return;
              } finally {
                setSaveBusy(false);
              }
            }}
            ensureCrawlerReady={ensureCrawlerReady}
            mode={stepId}
            lastSearchKeyword={lastSearchKeyword}
            showToast={showToast}
            setCandidates={setCandidates}
            setSearched={setSearched}
          />
        ) : null}

        {stepId === "inbox" || stepId === "approve" ? (
          <Stack spacing={2}>
            <RuleDocsDropzone
              ruleDocs={ruleDocs}
              onPick={onPickRuleDocs}
              onRemove={removeRuleDoc}
            />
            <SupplementDocsDropzone
              supplementDocs={supplementDocs}
              onPick={onPickSupplementDocs}
              onRemove={removeSupplementDoc}
            />
            <ConnectConfigPanel
              live={liveLibrary}
              busy={connectBusy}
              status={connectStatus}
              onRefresh={() => void refreshConnectStatus()}
              onPick={onUploadConnectEnv}
              onRemove={() => void onRemoveConnectEnv()}
              onUseBaseUrl={onUseConnectBaseUrl}
            />
          </Stack>
        ) : null}

        {stepId === "library" ? (
          <LibraryPanel
            projectId={projectId || ""}
            docs={docs.filter((d) => d.approved)}
            folders={folders}
            activeFolder={activeFolder}
            setActiveFolder={setActiveFolder}
            newFolderName={newFolderName}
            setNewFolderName={setNewFolderName}
            newNoteName={newNoteName}
            setNewNoteName={setNewNoteName}
            liveLibrary={liveLibrary}
            dragDocId={dragDocId}
            setDragDocId={setDragDocId}
            activeDoc={activeDoc}
            setActiveDocId={setActiveDocId}
            ruleDocs={ruleDocs}
            supplementDocs={supplementDocs}
            onRefreshRules={() => void refreshRuleDocs()}
            onRefreshSupplement={() => void refreshSupplementDocs()}
            onDeleteDoc={deleteDoc}
            onRenameDoc={renameDoc}
            onSaveDoc={saveDocBody}
            onCreateFolder={createFolder}
            onDeleteFolder={deleteFolder}
            onCreateNote={createNote}
            onDropToFolder={onDropToFolder}
          />
        ) : null}

        <Backdrop
          open={saveBusy}
          sx={{ zIndex: (t) => t.zIndex.modal + 2, color: "#fff", flexDirection: "column", gap: 2 }}
        >
          <CircularProgress color="inherit" />
          <Typography variant="body1" fontWeight={700}>
            {busyLabel}
          </Typography>
        </Backdrop>

        <Stack direction="row" spacing={1} justifyContent="space-between" alignItems="center">
          <Button disabled={activeStep === 0} onClick={() => goStep(activeStep - 1)}>
            上一步
          </Button>
          {stepId === "library" ? (
            <Button variant="contained" color="primary" onClick={openLibraryReconcile}>
              核查仓库，进入功能地图
            </Button>
          ) : (
            <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
              <Button variant="text" color="inherit" onClick={onClickDirectNext}>
                跳过资料搜集，进入功能地图
              </Button>
              {approvedCount > 0 ? (
                <Button
                  variant="outlined"
                  onClick={() => {
                    const libIdx = PRIOR_STEPS.findIndex((s) => s.id === "library");
                    goStep(libIdx >= 0 ? libIdx : activeStep + 1);
                  }}
                >
                  进入资料库
                </Button>
              ) : null}
              <Button variant="contained" color="primary" onClick={onSaveAndNext}>
                保存资料，下一步
              </Button>
            </Stack>
          )}
        </Stack>
      </Stack>

      <Dialog
        open={Boolean(auxSelectConfirm)}
        onClose={() => setAuxSelectConfirm(null)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>这是辅助资料，要勾选吗？</DialogTitle>
        <DialogContent>
          <DialogContentText component="div">
            <Typography paragraph sx={{ mb: 1.5 }}>
              「{auxSelectConfirm?.title || "该条目"}」被标为
              <Box component="span" sx={{ fontWeight: 700 }}>
                {" "}
                辅助参考
              </Box>
              ，不是官方核心文档。
            </Typography>
            <Box component="ul" sx={{ m: 0, pl: 2.5, color: "text.secondary" }}>
              <li>辅助资料默认不勾选，避免把个人仓、示例或转载当权威</li>
              <li>若你确认仍有参考价值，可勾选后再点「批准入库」</li>
              <li>不确定时建议先预览内容，或改选官网 / OpenAPI / 官方仓</li>
            </Box>
          </DialogContentText>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setAuxSelectConfirm(null)}>暂不勾选</Button>
          <Button variant="contained" color="primary" onClick={confirmAuxSelect}>
            仍要勾选
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={reingestOpen}
        onClose={() => {
          setReingestOpen(false);
          setPendingIngestOverride(undefined);
        }}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>确认重新入库？</DialogTitle>
        <DialogContent>
          <DialogContentText component="div">
            <Typography paragraph sx={{ mb: 1.5 }}>
              本项目资料库已有入库文档。按本次勾选重新入库将：
            </Typography>
            <Box component="ul" sx={{ m: 0, pl: 2.5, color: "text.secondary" }}>
              <li>
                <Box component="span" sx={{ fontWeight: 700, color: "error.main" }}>
                  清空本项目库内原有资料
                </Box>
                （不删系统规则文档 / 连接配置）
              </li>
              <li>仅重新入库当前勾选的条目</li>
              <li>未勾选的不会保留在库中</li>
            </Box>
            <Typography sx={{ mt: 1.5 }} color="text.secondary">
              若只想查看已有资料：取消勾选后点「保存资料，下一步」即可跳过入库进入资料库。
            </Typography>
          </DialogContentText>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button
            onClick={() => {
              setReingestOpen(false);
              setPendingIngestOverride(undefined);
            }}
          >
            取消
          </Button>
          <Button variant="contained" color="error" onClick={() => void confirmReingest()}>
            确认重新入库
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={skipOpen} onClose={() => setSkipOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>尚未完成先验资料确认</DialogTitle>
        <DialogContent>
          <DialogContentText component="div">
            <Typography paragraph>
              直接跳过将离开先验资料台，进入原业务流程（功能地图）。可能缺少可核对资料，后续逆向更易试错：
            </Typography>
            <Box component="ul" sx={{ m: 0, pl: 2.5 }}>
              <li>接口/对象名对照不准，反复试错成本升高</li>
              <li>把散帖或过期说明当成权威，污染假设</li>
              <li>后续结构化/升格缺少可靠依据</li>
            </Box>
            <Typography sx={{ mt: 2 }} color="text.secondary">
              建议在资料库确认后再「保存资料，下一步」。跳过不阻断现网主链（软依赖 · 演示阶段）。
            </Typography>
          </DialogContentText>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button variant="contained" onClick={() => setSkipOpen(false)}>
            继续查资料
          </Button>
          <Button variant="text" color="inherit" onClick={onConfirmSkip}>
            坚持跳过，进功能地图
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={reconcileOpen}
        onClose={() => !reconcileLoading && setReconcileOpen(false)}
        maxWidth="lg"
        fullWidth
      >
        <DialogTitle>核查仓库 · 缓存 vs 资料库</DialogTitle>
        <DialogContent dividers>
          <Alert severity="info" sx={{ mb: 2 }}>
            缓存为左轴；库侧空白表示未入库。资料库为空或存在未入库项时仍可确认进入功能地图（软依赖）。本弹窗只读识别状态，不改文件、不触发入库。
          </Alert>
          {reconcileLoading ? (
            <Stack alignItems="center" sx={{ py: 4 }}>
              <CircularProgress size={28} />
              <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                正在读取缓存与资料库…
              </Typography>
            </Stack>
          ) : null}
          {reconcileError ? (
            <Alert severity="error" sx={{ mb: 2 }}>
              {reconcileError}
            </Alert>
          ) : null}
          {!reconcileLoading && reconcileData ? (
            <Stack spacing={1.5}>
              <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                <Chip
                  size="small"
                  label={`缓存 ${reconcileData.summary?.cache_count ?? 0}`}
                />
                <Chip
                  size="small"
                  color="success"
                  variant="outlined"
                  label={`成功入库 ${reconcileData.summary?.ingested_count ?? 0}`}
                />
                <Chip
                  size="small"
                  color="warning"
                  variant="outlined"
                  label={`未入库 ${reconcileData.summary?.missing_count ?? 0}`}
                />
                <Chip
                  size="small"
                  variant="outlined"
                  label={`库文档 ${reconcileData.summary?.library_doc_count ?? 0}`}
                />
                {reconcileData.summary?.library_empty ? (
                  <Chip size="small" color="warning" label="资料库为空" />
                ) : null}
                <Chip
                  size="small"
                  variant="outlined"
                  label={`缓存合计 ${formatReconcileBytes(reconcileData.summary?.cache_bytes_total)}`}
                />
                <Chip
                  size="small"
                  variant="outlined"
                  label={`已入库合计 ${formatReconcileBytes(reconcileData.summary?.library_matched_bytes_total)}`}
                />
                <Chip
                  size="small"
                  variant="outlined"
                  label={`规则文档 ${reconcileData.summary?.rule_docs_count ?? reconcileData.rule_docs?.count ?? 0}`}
                />
                <Chip
                  size="small"
                  variant="outlined"
                  label={`补充资料 ${reconcileData.summary?.supplement_docs_count ?? reconcileData.supplement_docs?.count ?? 0}`}
                />
              </Stack>
              <TableContainer sx={{ maxHeight: "min(55vh, 520px)", border: "1px solid", borderColor: "divider" }}>
                <Table stickyHeader size="small">
                  <TableHead>
                    <TableRow>
                      <TableCell>资料分类</TableCell>
                      <TableCell>名称/简述</TableCell>
                      <TableCell>缓存·类型</TableCell>
                      <TableCell align="right">缓存·体积</TableCell>
                      <TableCell>资料库·类型</TableCell>
                      <TableCell align="right">资料库·体积</TableCell>
                      <TableCell>结论</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(reconcileData.rows || []).length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={7}>
                          <Typography variant="body2" color="text.secondary">
                            暂无预览缓存行可对账（空库亦可确认进入功能地图）。
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ) : (
                      (reconcileData.rows || []).map((row) => {
                        const ingested = row.verdict === "ingested";
                        return (
                          <TableRow key={row.key || row.source_url}>
                            <TableCell>{row.folder || row.channel || "—"}</TableCell>
                            <TableCell>
                              <Typography variant="body2" fontWeight={700} noWrap title={row.title}>
                                {row.title || "—"}
                              </Typography>
                              <Typography
                                variant="caption"
                                color="text.secondary"
                                display="block"
                                noWrap
                                title={row.summary || row.source_url}
                              >
                                {row.summary || row.source_url || ""}
                              </Typography>
                            </TableCell>
                            <TableCell>{row.cache?.type || "—"}</TableCell>
                            <TableCell align="right">{formatReconcileBytes(row.cache?.bytes)}</TableCell>
                            <TableCell>
                              {row.library?.present ? row.library?.type || "—" : ""}
                            </TableCell>
                            <TableCell align="right">
                              {row.library?.present ? formatReconcileBytes(row.library?.bytes) : ""}
                            </TableCell>
                            <TableCell>
                              <Chip
                                size="small"
                                color={ingested ? "success" : "warning"}
                                variant="outlined"
                                label={ingested ? "成功入库" : "未入库"}
                              />
                            </TableCell>
                          </TableRow>
                        );
                      })
                    )}
                  </TableBody>
                </Table>
              </TableContainer>

              <Typography variant="subtitle2" fontWeight={800}>
                规则文档（{reconcileData.rule_docs?.dir || "系统规则文档"} · 实有{" "}
                {reconcileData.rule_docs?.count ?? 0}）
              </Typography>
              <TableContainer sx={{ maxHeight: 220, border: "1px solid", borderColor: "divider" }}>
                <Table size="small" stickyHeader>
                  <TableHead>
                    <TableRow>
                      <TableCell>文件名</TableCell>
                      <TableCell align="right">体积</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(reconcileData.rule_docs?.items || []).length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={2}>
                          <Typography variant="body2" color="text.secondary">
                            暂无规则文档文件
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ) : (
                      (reconcileData.rule_docs?.items || []).map((it) => (
                        <TableRow key={`rule-${it.name}`}>
                          <TableCell>{it.name}</TableCell>
                          <TableCell align="right">{formatReconcileBytes(it.bytes)}</TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              </TableContainer>

              <Typography variant="subtitle2" fontWeight={800}>
                补充资料（{reconcileData.supplement_docs?.dir || "补充资料"} · 实有{" "}
                {reconcileData.supplement_docs?.count ?? 0}）
              </Typography>
              <TableContainer sx={{ maxHeight: 220, border: "1px solid", borderColor: "divider" }}>
                <Table size="small" stickyHeader>
                  <TableHead>
                    <TableRow>
                      <TableCell>文件名</TableCell>
                      <TableCell align="right">体积</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {(reconcileData.supplement_docs?.items || []).length === 0 ? (
                      <TableRow>
                        <TableCell colSpan={2}>
                          <Typography variant="body2" color="text.secondary">
                            暂无补充资料文件
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ) : (
                      (reconcileData.supplement_docs?.items || []).map((it) => (
                        <TableRow key={`supp-${it.name}`}>
                          <TableCell>{it.name}</TableCell>
                          <TableCell align="right">{formatReconcileBytes(it.bytes)}</TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>
              </TableContainer>
            </Stack>
          ) : null}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button
            variant="text"
            color="inherit"
            disabled={reconcileLoading}
            onClick={() => setReconcileOpen(false)}
          >
            取消
          </Button>
          <Button
            variant="contained"
            disabled={reconcileLoading || Boolean(reconcileError)}
            onClick={() => void onConfirmReconcileExit()}
          >
            确认，进入功能地图
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={keywordDialogOpen}
        onClose={() => !searching && setKeywordDialogOpen(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>确认查找关键词</DialogTitle>
        <DialogContent>
          <Alert severity="warning" sx={{ mb: 2 }}>
            关键词决定 Agent 在 GitHub / Gitee / 官网 / OpenAPI 中匹配什么。名称错了会抓偏甚至抓空；
            此处修改只影响本次查找，不会改项目档案里的系统名。
          </Alert>
          <TextField
            autoFocus
            fullWidth
            label="查找关键词（默认项目名称）"
            value={keywordDraft}
            onChange={(e) => setKeywordDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !keywordEmpty) confirmAndStartSearch();
            }}
            error={keywordEmpty}
            helperText={
              keywordEmpty
                ? "不能为空，请填写系统或产品名称后再开始"
                : projectLabel
                  ? `项目档案默认：${projectLabel}`
                  : "将按此词联网检索（当前为 mock）"
            }
            sx={{ mt: 0.5 }}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setKeywordDialogOpen(false)}>取消</Button>
          <Button
            variant="contained"
            disabled={keywordEmpty}
            onClick={confirmAndStartSearch}
            sx={{ fontWeight: 700 }}
          >
            确认并开始查找
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={crawlerPhase !== "closed"}
        onClose={() => {
          if (crawlerPhase === "starting" || crawlerPhase === "success") return;
          finishCrawlerWait(false);
        }}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>
          {crawlerPhase === "success"
            ? "拉起成功"
            : crawlerPhase === "starting"
              ? "正在拉起爬虫服务…"
              : crawlerPhase === "failed"
                ? "拉起失败"
                : "爬虫服务未就绪"}
        </DialogTitle>
        <DialogContent>
          {crawlerPhase === "starting" ? (
            <Stack alignItems="center" spacing={2} sx={{ py: 2 }}>
              <CircularProgress />
              <Typography color="text.secondary">正在热身浏览器引擎，请稍候</Typography>
            </Stack>
          ) : crawlerPhase === "success" ? (
            <Alert severity="success">拉起成功，即将继续抓取</Alert>
          ) : (
            <>
              <DialogContentText sx={{ mb: 1.5 }}>
                Agent 真抓需要本机爬虫引擎（Crawl4AI + Playwright）。当前未就绪，请先拉起后再继续。
              </DialogContentText>
              {crawlerDetail ? (
                <Alert severity={crawlerPhase === "failed" ? "error" : "warning"} sx={{ mb: 1 }}>
                  {crawlerDetail}
                </Alert>
              ) : null}
            </>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          {crawlerPhase === "prompt" || crawlerPhase === "failed" ? (
            <>
              <Button onClick={() => finishCrawlerWait(false)}>取消</Button>
              <Button
                variant="contained"
                onClick={onStartCrawlerService}
                sx={{ fontWeight: 700 }}
              >
                拉起爬虫服务
              </Button>
            </>
          ) : null}
        </DialogActions>
      </Dialog>
    </PageFrame>
  );
}

function ConnectConfigPanel(props: {
  live: boolean;
  busy: boolean;
  status: ConnectConfigStatus | null;
  onRefresh: () => void;
  onPick: (files: FileList | File[] | null) => void;
  onRemove: () => void;
  onUseBaseUrl: () => void;
}) {
  const { live, busy, status, onRefresh, onPick, onRemove, onUseBaseUrl } = props;
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const present = Boolean(status?.present);

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between" flexWrap="wrap" useFlexGap>
        <Typography variant="h6">上传连接配置（.env）</Typography>
        <Button size="small" onClick={onRefresh} disabled={!live || busy}>
          刷新状态
        </Button>
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        独立落点：<code>项目组/&#123;项目&#125;/连接配置/connect.env</code>
        。与规则文档/先验库分离；爬取内网 WebAPI 时自动读取鉴权。勿把密钥写进预览正文。
      </Typography>
      {!live ? (
        <Alert severity="warning" sx={{ mb: 2 }}>
          先验资料台未开启时无法真上传连接配置。
        </Alert>
      ) : null}
      <Box
        role="button"
        tabIndex={0}
        onClick={() => live && !busy && inputRef.current?.click()}
        onDragEnter={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={(e) => {
          e.preventDefault();
          setDragging(false);
        }}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          if (live && !busy) onPick(e.dataTransfer.files);
        }}
        sx={{
          border: "2px dashed",
          borderColor: dragging ? "#0B5FFF" : "divider",
          bgcolor: dragging ? "rgba(11,95,255,0.06)" : "#FAFBFD",
          borderRadius: 2,
          p: 2,
          textAlign: "center",
          cursor: live && !busy ? "pointer" : "not-allowed",
          opacity: live ? 1 : 0.6,
        }}
      >
        <Typography variant="body2" fontWeight={700}>
          {busy ? "上传中…" : "拖拽或点击选择 .env / connect.env"}
        </Typography>
        <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.5 }}>
          须含 BASE_URL（http/https）；密钥仅存本机项目目录
        </Typography>
      </Box>
      <input
        ref={inputRef}
        type="file"
        hidden
        accept=".env,text/plain"
        onChange={(e) => {
          onPick(e.target.files);
          e.target.value = "";
        }}
      />
      <Stack spacing={1} sx={{ mt: 2 }}>
        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
          <Chip
            size="small"
            color={present ? "success" : "default"}
            label={present ? "已配置" : "未上传"}
          />
          {status?.base_url ? (
            <Chip size="small" variant="outlined" label={`BASE ${status.base_url}`} />
          ) : null}
          {status?.has_app_secret ? <Chip size="small" label="含 APP_SECRET" /> : null}
          {status?.has_password ? <Chip size="small" label="含 PASSWORD" /> : null}
          {status?.username_set ? <Chip size="small" label="含用户名" /> : null}
          {present ? (
            <Chip
              size="small"
              color={status?.login_paths_set ? "success" : "warning"}
              label={status?.login_paths_set ? "已配登录地址" : "缺 LOGIN_PATHS/TOKEN"}
            />
          ) : null}
        </Stack>
        {status?.path_rel ? (
          <Typography variant="caption" color="text.secondary">
            路径：{status.path_rel}
          </Typography>
        ) : null}
        <Stack direction="row" spacing={1}>
          <Button
            size="small"
            variant="contained"
            disabled={!present || !status?.base_url}
            onClick={onUseBaseUrl}
            sx={{ fontWeight: 800, bgcolor: "#0B5FFF", "&:hover": { bgcolor: "#0847C7" } }}
          >
            填入 BASE_URL 到预览
          </Button>
          <Button size="small" color="inherit" disabled={!present || busy} onClick={onRemove}>
            删除配置
          </Button>
        </Stack>
      </Stack>
    </Paper>
  );
}

function SupplementDocsDropzone(props: {
  supplementDocs: { id: string; name: string; size: number }[];
  onPick: (files: FileList | File[] | null) => void;
  onRemove: (id: string) => void;
}) {
  const { supplementDocs, onPick, onRemove } = props;
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const openPicker = () => inputRef.current?.click();

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="h6" gutterBottom>
        添加补充资料
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        独立落点：<code>补充资料/</code>（跟项目走）。拖拽或点击选择；live 下真上传。资料库「补充资料」Chip
        可预览。
      </Typography>

      <Box
        role="button"
        tabIndex={0}
        onClick={openPicker}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            openPicker();
          }
        }}
        onDragEnter={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(true);
        }}
        onDragLeave={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(false);
        }}
        onDrop={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(false);
          onPick(e.dataTransfer.files);
        }}
        sx={{
          ...PRIOR_ACTION_ZONE_SX,
          border: "2px dashed",
          borderColor: dragging ? "#0B5FFF" : "divider",
          bgcolor: dragging ? "rgba(11,95,255,0.06)" : "#FAFBFD",
          borderRadius: 2,
          px: 2,
          textAlign: "center",
          cursor: "pointer",
          transition: "border-color 0.15s, background-color 0.15s",
          outline: "none",
          "&:hover": {
            borderColor: "#0B5FFF",
            bgcolor: "rgba(11,95,255,0.04)",
          },
        }}
      >
        <Button variant="contained" sx={{ ...PRIOR_ACTION_BTN_SX, pointerEvents: "none" }}>
          选择文件
        </Button>
        <Typography variant="body2" color="text.secondary">
          {dragging
            ? "松开以上传"
            : "也可拖拽到此区域 · 支持 md / pdf / doc / rar / zip（可多选）"}
        </Typography>
      </Box>

      <input
        ref={inputRef}
        type="file"
        hidden
        multiple
        accept=".md,.txt,.pdf,.doc,.docx,.rar,.zip"
        onChange={(e) => {
          onPick(e.target.files);
          e.target.value = "";
        }}
      />

      {supplementDocs.length ? (
        <List dense sx={{ mt: 1 }}>
          {supplementDocs.map((r) => (
            <ListItem
              key={r.id}
              disableGutters
              secondaryAction={
                <Button size="small" color="inherit" onClick={() => onRemove(r.id)}>
                  移除
                </Button>
              }
            >
              <ListItemText
                primary={r.name}
                secondary={`补充资料/${r.name} · ${(r.size / 1024).toFixed(1)} KB`}
              />
            </ListItem>
          ))}
        </List>
      ) : (
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          尚未添加。添加后显示在本列表；真落盘接线后写入项目下「补充资料/」。
        </Typography>
      )}
    </Paper>
  );
}

function RuleDocsDropzone(props: {
  ruleDocs: { id: string; name: string; size: number }[];
  onPick: (files: FileList | File[] | null) => void;
  onRemove: (id: string) => void;
}) {
  const { ruleDocs, onPick, onRemove } = props;
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);

  const openPicker = () => inputRef.current?.click();

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="h6" gutterBottom>
        添加规则文档
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        独立落点：<code>系统规则文档/</code>（跟项目走）。拖拽或点击选择；live 下真上传。资料库「规则文档」Chip
        可预览。
      </Typography>

      <Box
        role="button"
        tabIndex={0}
        onClick={openPicker}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            openPicker();
          }
        }}
        onDragEnter={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(true);
        }}
        onDragOver={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(true);
        }}
        onDragLeave={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(false);
        }}
        onDrop={(e) => {
          e.preventDefault();
          e.stopPropagation();
          setDragging(false);
          onPick(e.dataTransfer.files);
        }}
        sx={{
          ...PRIOR_ACTION_ZONE_SX,
          border: "2px dashed",
          borderColor: dragging ? "#0B5FFF" : "divider",
          bgcolor: dragging ? "rgba(11,95,255,0.06)" : "#FAFBFD",
          borderRadius: 2,
          px: 2,
          textAlign: "center",
          cursor: "pointer",
          transition: "border-color 0.15s, background-color 0.15s",
          outline: "none",
          "&:hover": {
            borderColor: "#0B5FFF",
            bgcolor: "rgba(11,95,255,0.04)",
          },
        }}
      >
        <Button variant="contained" sx={{ ...PRIOR_ACTION_BTN_SX, pointerEvents: "none" }}>
          选择文件
        </Button>
        <Typography variant="body2" color="text.secondary">
          {dragging
            ? "松开以上传"
            : "也可拖拽到此区域 · 支持 md / pdf / doc / rar / zip（可多选）"}
        </Typography>
      </Box>

      <input
        ref={inputRef}
        type="file"
        hidden
        multiple
        accept=".md,.txt,.pdf,.doc,.docx,.rar,.zip"
        onChange={(e) => {
          onPick(e.target.files);
          e.target.value = "";
        }}
      />

      {ruleDocs.length ? (
        <List dense sx={{ mt: 1 }}>
          {ruleDocs.map((r) => (
            <ListItem
              key={r.id}
              disableGutters
              secondaryAction={
                <Button size="small" color="inherit" onClick={() => onRemove(r.id)}>
                  移除
                </Button>
              }
            >
              <ListItemText
                primary={r.name}
                secondary={`系统规则文档/${r.name} · ${(r.size / 1024).toFixed(1)} KB`}
              />
            </ListItem>
          ))}
        </List>
      ) : (
        <Typography variant="body2" color="text.secondary" sx={{ mt: 2 }}>
          尚未添加。添加后显示在本列表；真落盘接线后写入项目下「系统规则文档/」。
        </Typography>
      )}
    </Paper>
  );
}

function InboxPanel(props: {
  projectId: string | undefined;
  liveSearch: boolean;
  candidates: PriorCandidate[];
  selected: Record<string, boolean>;
  candidateDrafts: Record<string, string>;
  ingestedUrls: Set<string>;
  searching: boolean;
  searched: boolean;
  previewCandidateId: string | null;
  onToggle: (id: string) => void;
  onPreview: (id: string) => void;
  setPreviewCandidateId: (id: string | null) => void;
  onSaveCandidateDraft: (id: string, body: string) => void | Promise<void>;
  onReject: (id: string) => void;
  onConfirmOfficial: (id: string) => void;
  onStartSearch: () => void;
  onIngest: (draftOverride?: Record<string, string>) => void | Promise<void>;
  ensureCrawlerReady: () => Promise<boolean>;
  mode: PriorStepId;
  lastSearchKeyword: string;
  showToast: (msg: string, severity?: "success" | "warning" | "info") => void;
  setCandidates: (updater: PriorCandidate[] | ((prev: PriorCandidate[]) => PriorCandidate[])) => void;
  setSearched: (v: boolean) => void;
}) {
  const {
    projectId,
    liveSearch,
    candidates,
    selected,
    candidateDrafts,
    ingestedUrls,
    searching,
    searched,
    previewCandidateId,
    onToggle,
    onPreview,
    setPreviewCandidateId,
    onSaveCandidateDraft,
    onReject,
    onConfirmOfficial,
    onStartSearch,
    onIngest,
    ensureCrawlerReady,
    mode,
    lastSearchKeyword,
    showToast,
    setCandidates,
    setSearched,
  } = props;
  const previewCand = candidates.find((c) => c.id === previewCandidateId) ?? null;
  const mockBase = previewCand ? mockFetchToDoc(previewCand, "预览暂存") : null;
  const [livePreviewBody, setLivePreviewBody] = useState<string | null>(null);
  const [livePreviewLoading, setLivePreviewLoading] = useState(false);
  const [livePreviewFailed, setLivePreviewFailed] = useState(false);
  const [livePreviewMeta, setLivePreviewMeta] = useState<{
    channel?: string;
    fetchMode?: string;
    resolvedUrl?: string;
    expandFollowedOk?: number;
    webapiCatalog?: WebApiCatalog | null;
    githubBundle?: GithubBundle | null;
  } | null>(null);
  /** WebAPI Fox 预览与原文切换 */
  const [webapiPreviewTab, setWebapiPreviewTab] = useState<"fox" | "raw">("fox");
  /** 同候选同 URL 预览结果会话缓存，切换条目不重复真抓。 */
  const previewCacheRef = useRef<
    Record<
      string,
      {
        body: string;
        failed: boolean;
        meta: {
          channel?: string;
          fetchMode?: string;
          resolvedUrl?: string;
          expandFollowedOk?: number;
          webapiCatalog?: WebApiCatalog | null;
          githubBundle?: GithubBundle | null;
        } | null;
      }
    >
  >({});
  /** HP-06：noise 默认隐藏。aux 按渠道进各 Tab，另设「辅助资料」汇总。 */
  const [showNoise, setShowNoise] = useState(false);
  /** 渠道 Tab（四渠道 + 社区 + 辅助资料）。 */
  const [channelTab, setChannelTab] = useState<string>("all");
  /** 人手加爬取地址（仅具体渠道 Tab）。 */
  const [manualAddOpen, setManualAddOpen] = useState(false);
  const [manualUrl, setManualUrl] = useState("");
  const [manualBusy, setManualBusy] = useState(false);
  /** 缓存写入后刷新「爬取数据/重新爬取」文案。 */
  const [cacheTick, setCacheTick] = useState(0);

  const previewCacheKey = useMemo(() => {
    if (!previewCand?.url) return "";
    return [
      "v3-webapi-fox",
      previewCand.id,
      previewCand.url,
      lastSearchKeyword || "",
      previewCand.channel || "",
    ].join("::");
  }, [previewCand?.id, previewCand?.url, previewCand?.channel, lastSearchKeyword]);

  const hasCrawlData = useMemo(() => {
    if (!previewCand) return false;
    if (candidateDrafts[previewCand.id] != null) return true;
    if (!previewCacheKey) return false;
    const cached = previewCacheRef.current[previewCacheKey];
    if (cached && !cached.failed && cached.body.trim()) return true;
    if (
      livePreviewBody &&
      !livePreviewFailed &&
      !livePreviewBody.startsWith("[未爬取]") &&
      !livePreviewBody.startsWith("[等待抓取]")
    ) {
      return true;
    }
    return false;
  }, [
    previewCand,
    previewCacheKey,
    candidateDrafts,
    livePreviewBody,
    livePreviewFailed,
    cacheTick,
  ]);

  /** live：只许 body_excerpt/失败/加载占位，禁止回退 mockBase.body（HP-02）。 */
  const canIngestPreview =
    !!previewCand &&
    previewCand.kind !== "noise" &&
    previewCand.approvable !== false &&
    !previewCand.officialPending &&
    previewCand.tier !== "aux";
  const previewBase =
    previewCand && mockBase
      ? {
          sourceUrl: previewCand.url || mockBase.sourceUrl,
          body: liveSearch
            ? livePreviewBody != null
              ? livePreviewBody
              : livePreviewLoading
                ? `正在抓取正文…\n\nURL: ${previewCand.url}`
                : `[等待抓取]\n\nURL: ${previewCand.url}`
            : mockBase.body,
          approved: liveSearch ? canIngestPreview : false,
          previewKindLabel: liveSearch
            ? livePreviewFailed
              ? "fetch_failed"
              : livePreviewLoading
                ? "fetching"
                : hasCrawlData
                  ? "live · cached"
                  : "live · 待爬取"
            : "fixture·禁止当真抓",
        }
      : null;
  const savedBody =
    previewCand && candidateDrafts[previewCand.id] != null
      ? candidateDrafts[previewCand.id]
      : previewBase?.body ?? "";
  const [draftBody, setDraftBody] = useState(savedBody);
  const dirty = !!previewCand && draftBody !== savedBody;
  const selectedCount = candidates.filter((c) => selected[c.id]).length;
  const noiseHidden = candidates.filter((c) => c.kind === "noise");
  const isAuxCandidate = (c: PriorCandidate) =>
    c.kind !== "noise" &&
    !c.officialPending &&
    (c.tier === "aux" || (c.approvable === false && c.tier !== "core" && c.tier !== "secondary"));
  const auxCount = candidates.filter(isAuxCandidate).length;
  const channelCounts = useMemo(() => {
    const m: Record<string, number> = { all: 0, aux: 0 };
    for (const c of candidates) {
      if (c.kind === "noise") continue;
      m.all += 1;
      const ch = inferCandidateChannel(c);
      m[ch] = (m[ch] || 0) + 1;
      if (isAuxCandidate(c)) m.aux += 1;
    }
    return m;
  }, [candidates]);
  const primaryList = candidates
    .filter((c) => {
      if (c.kind === "noise") return showNoise;
      const ch = inferCandidateChannel(c);
      if (channelTab === "aux") return isAuxCandidate(c);
      if (channelTab !== "all" && ch !== channelTab) return false;
      return true;
    })
    .slice()
    .sort((a, b) => {
      const rank = (c: PriorCandidate) => {
        if (c.kind === "noise") return 9;
        if (c.officialPending) return 1;
        if (c.tier === "core") return 0;
        if (c.tier === "secondary") return 2;
        if (c.tier === "aux") return 3;
        return 4;
      };
      return rank(a) - rank(b);
    });

  useEffect(() => {
    setDraftBody(savedBody);
  }, [previewCand?.id, savedBody]);

  /** 切 Tab：默认选中该 Tab 第一条（只选中预览壳，不自动爬）。 */
  useEffect(() => {
    setManualAddOpen(false);
    setManualUrl("");
    const first = primaryList[0];
    if (!first) {
      setPreviewCandidateId(null);
      return;
    }
    if (previewCandidateId === first.id) return;
    if (dirty && previewCand && previewCand.id !== first.id) {
      if (!window.confirm("当前预览有未保存编辑，切换 Tab 将丢弃改动。继续？")) {
        return;
      }
    }
    setPreviewCandidateId(first.id);
    // 仅跟随 channelTab；primaryList 随 candidates 变时不强制抢焦点
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [channelTab]);

  const applyPreviewPayload = useCallback(
    (
      key: string,
      data: Record<string, unknown>,
      fallbackUrl: string,
      fallbackChannel?: string,
    ) => {
      const preview = (data.preview || {}) as Record<string, unknown>;
      const excerpt = preview.body_excerpt as string | undefined;
      const mode =
        (data.fetch_mode as string | undefined) ||
        (preview.fetch_mode as string | undefined);
      const resolved =
        (data.resolved_url as string | undefined) ||
        (preview.resolved_url as string | undefined);
      const chOut =
        (data.channel as string | undefined) ||
        (preview.channel as string | undefined) ||
        fallbackChannel;
      const expand = (data.expand || {}) as { followed_ok?: number };
      const expandOk =
        expand.followed_ok ?? (preview.expand_followed_ok as number | undefined);
      const catalog =
        (data.webapi_catalog as WebApiCatalog | undefined) ||
        (preview.webapi_catalog as WebApiCatalog | undefined) ||
        null;
      const ghBundle =
        (data.github_bundle as GithubBundle | undefined) ||
        (preview.github_bundle as GithubBundle | undefined) ||
        null;
      const meta = {
        channel: chOut,
        fetchMode: mode,
        resolvedUrl: resolved,
        expandFollowedOk: typeof expandOk === "number" ? expandOk : undefined,
        webapiCatalog: catalog,
        githubBundle: ghBundle?.ok ? ghBundle : null,
      };
      setLivePreviewMeta(meta);
      if (catalog?.apis?.length) setWebapiPreviewTab("fox");
      // GitHub 仓包：有 bundle 即成功回填（正文可空，树来自 meta）；禁止当失败再去爬
      if (data.ok !== false && ghBundle?.ok) {
        const body =
          typeof excerpt === "string" && excerpt.length > 0
            ? excerpt
            : `[GitHub 仓缓存]\n${fallbackUrl}`;
        setLivePreviewBody(body);
        setLivePreviewFailed(false);
        previewCacheRef.current[key] = { body, failed: false, meta };
        return true;
      }
      if (data.ok !== false && typeof excerpt === "string" && excerpt.length > 0) {
        setLivePreviewBody(excerpt);
        setLivePreviewFailed(false);
        previewCacheRef.current[key] = { body: excerpt, failed: false, meta };
        return true;
      }
      const err = (data.error as string) || "无正文";
      const detail = data.detail ? `\n${String(data.detail)}` : "";
      const body = `[fetch-url 预览失败] ${err}${detail}\n\nURL: ${fallbackUrl}`;
      setLivePreviewBody(body);
      setLivePreviewFailed(true);
      previewCacheRef.current[key] = { body, failed: true, meta };
      return false;
    },
    [],
  );

  /** 切换条目：草稿 → 本会话内存 → 磁盘 preview-cache（有则显示）；无缓存才「未爬取」。不自动网络爬取。 */
  useEffect(() => {
    if (!liveSearch || !previewCand?.url) {
      setLivePreviewBody(null);
      setLivePreviewFailed(false);
      setLivePreviewLoading(false);
      setLivePreviewMeta(null);
      return;
    }
    if (candidateDrafts[previewCand.id] != null) {
      setLivePreviewBody(candidateDrafts[previewCand.id]);
      setLivePreviewLoading(false);
      setLivePreviewFailed(false);
      setLivePreviewMeta(null);
      return;
    }
    const mem = previewCacheKey
      ? previewCacheRef.current[previewCacheKey]
      : undefined;
    if (mem) {
      setLivePreviewBody(mem.body);
      setLivePreviewFailed(mem.failed);
      setLivePreviewMeta(mem.meta);
      setLivePreviewLoading(false);
      return;
    }

    const missHint = `[未爬取]\n\nURL: ${previewCand.url}\n\n点右上角「爬取数据」开始抓取；成功后写入 .cache。「重新爬取」会覆盖同 URL 缓存。`;

    if (!projectId || !previewCacheKey) {
      setLivePreviewBody(missHint);
      setLivePreviewFailed(false);
      setLivePreviewLoading(false);
      setLivePreviewMeta(null);
      return;
    }

    let cancelled = false;
    setLivePreviewLoading(true);
    setLivePreviewBody(null);
    setLivePreviewFailed(false);
    setLivePreviewMeta(null);

    void (async () => {
      try {
        const r = await fetchPriorPreviewCache(projectId, previewCand.url, {
          channel: previewCand.channel || null,
        });
        if (cancelled) return;
        if (isOk(r.code) && r.data?.ok) {
          applyPreviewPayload(
            previewCacheKey,
            r.data as Record<string, unknown>,
            previewCand.url,
            previewCand.channel || undefined,
          );
          setCacheTick((n) => n + 1);
          return;
        }
        // 已入库：无 preview-cache 时回填 library 正文 / GitHub meta
        if (previewCand.docId) {
          const docR = await fetchPriorDoc(projectId, previewCand.docId);
          if (cancelled) return;
          if (isOk(docR.code) && docR.data) {
            const body = docR.data.body || "";
            const doc = docR.data.doc;
            let meta: {
              channel?: string;
              fetchMode?: string;
              resolvedUrl?: string;
              githubBundle?: GithubBundle | null;
              webapiCatalog?: WebApiCatalog | null;
              expandFollowedOk?: number;
            } | null = {
              channel: previewCand.channel,
              fetchMode: doc?.fetch_mode || undefined,
              resolvedUrl: doc?.resolved_url || undefined,
              githubBundle: null,
              webapiCatalog: null,
            };
            if (
              doc?.kind === "github_repo" ||
              doc?.fetch_mode === "github_bundle" ||
              doc?.preview_kind === "github_repo"
            ) {
              try {
                const parsed = JSON.parse(body) as GithubBundle;
                if (parsed && typeof parsed === "object") {
                  meta = {
                    ...meta,
                    fetchMode: "github_bundle",
                    githubBundle: { ...parsed, ok: parsed.ok !== false },
                  };
                }
              } catch {
                /* 非 bundle JSON 则当正文 */
              }
            }
            const showBody =
              meta?.githubBundle?.ok
                ? `[已入库 · GitHub 仓]\n${previewCand.url}`
                : body || missHint;
            setLivePreviewBody(showBody);
            setLivePreviewFailed(false);
            setLivePreviewMeta(meta);
            previewCacheRef.current[previewCacheKey] = {
              body: showBody,
              failed: false,
              meta,
            };
            setCacheTick((n) => n + 1);
            return;
          }
        }
        setLivePreviewBody(missHint);
        setLivePreviewFailed(false);
        setLivePreviewMeta(null);
      } catch {
        if (cancelled) return;
        setLivePreviewBody(missHint);
        setLivePreviewFailed(false);
        setLivePreviewMeta(null);
      } finally {
        if (!cancelled) setLivePreviewLoading(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [
    liveSearch,
    projectId,
    previewCand?.id,
    previewCand?.url,
    previewCand?.channel,
    previewCacheKey,
    candidateDrafts,
    applyPreviewPayload,
  ]);

  const runCrawl = useCallback(
    async (opts?: { force?: boolean }) => {
      if (!liveSearch || !projectId || !previewCand?.url || !previewCacheKey) return;
      if (previewCand.kind === "noise") return;
      const force = Boolean(opts?.force);
      if (force) {
        delete previewCacheRef.current[previewCacheKey];
      }
      setLivePreviewLoading(true);
      setLivePreviewFailed(false);
      setLivePreviewBody(null);
      setLivePreviewMeta(null);
      try {
        const channel = previewCand.channel || undefined;
        if (previewLikelyNeedsBrowser(channel, previewCand.url)) {
          const ready = await ensureCrawlerReady();
          if (!ready) {
            const body = `[爬虫未就绪] 已取消预览抓取\n\nURL: ${previewCand.url}`;
            setLivePreviewBody(body);
            setLivePreviewFailed(true);
            previewCacheRef.current[previewCacheKey] = {
              body,
              failed: true,
              meta: { channel },
            };
            setCacheTick((n) => n + 1);
            return;
          }
        }
        const r = await fetchPriorUrlPreview(projectId, previewCand.url, {
          channel: channel || null,
          kind: previewCand.kind,
          tier: previewCand.tier || null,
          searchKeyword: lastSearchKeyword || null,
          officialPending: false,
          forceRefresh: force,
        });
        if (isOk(r.code) && r.data) {
          applyPreviewPayload(
            previewCacheKey,
            r.data as Record<string, unknown>,
            previewCand.url,
            channel,
          );
        } else {
          const err = r.data?.error || r.message || "无正文";
          const detail = r.data?.detail ? `\n${r.data.detail}` : "";
          const body = `[fetch-url 预览失败] ${err}${detail}\n\nURL: ${previewCand.url}`;
          setLivePreviewBody(body);
          setLivePreviewFailed(true);
          previewCacheRef.current[previewCacheKey] = {
            body,
            failed: true,
            meta: { channel },
          };
        }
      } catch (e) {
        const body = `[fetch-url 异常] ${String(e)}\n\nURL: ${previewCand.url}`;
        setLivePreviewBody(body);
        setLivePreviewFailed(true);
        previewCacheRef.current[previewCacheKey] = {
          body,
          failed: true,
          meta: { channel: previewCand.channel || undefined },
        };
      } finally {
        setLivePreviewLoading(false);
        setCacheTick((n) => n + 1);
      }
    },
    [
      liveSearch,
      projectId,
      previewCand,
      previewCacheKey,
      ensureCrawlerReady,
      lastSearchKeyword,
      applyPreviewPayload,
    ],
  );

  const onManualAddAndCrawl = async () => {
    if (!liveSearch || !projectId) {
      showToast("需开启先验 live 后才能手加爬取", "warning");
      return;
    }
    if (channelTab === "all") {
      showToast("请先切到具体渠道 Tab 再添加", "warning");
      return;
    }
    const url = manualUrl.trim();
    if (!/^https?:\/\//i.test(url)) {
      showToast("请输入 http(s) 地址", "warning");
      return;
    }
    setManualBusy(true);
    try {
      const r = await addManualPriorCandidate(projectId, {
        url,
        channel: channelTab,
      });
      if (!isOk(r.code) || !r.data?.candidate) {
        showToast(r.message || r.data?.detail || r.data?.error || "添加失败", "warning");
        return;
      }
      const raw = r.data.candidate;
      const channel = inferCandidateChannel({
        channel: raw.channel,
        officialPending: !!raw.official_pending,
        domain: raw.domain,
        url: raw.url,
      });
      const mapped: PriorCandidate = {
        id: raw.id,
        title: raw.title,
        url: raw.url,
        domain: raw.domain || "",
        kind: (raw.kind as PriorCandidate["kind"]) || "api_doc",
        versionHint: `手动 · ${channelLabel(channel)} · ${raw.tier || "?"}`,
        summary: raw.summary || "手动添加",
        approvable: raw.approvable,
        officialPending: !!raw.official_pending,
        tier: channelTab === "aux" ? "aux" : raw.tier,
        channel: channelTab === "aux" ? channel : channelTab,
        source: "manual",
      };
      setCandidates((prev) => {
        const rest = prev.filter(
          (x) => x.id !== mapped.id && x.url.replace(/\/$/, "") !== mapped.url.replace(/\/$/, ""),
        );
        return [mapped, ...rest];
      });
      setManualAddOpen(false);
      setManualUrl("");
      setPreviewCandidateId(mapped.id);
      setSearched(true);
      showToast(r.data.reused ? "已复用同 URL 候选，开始爬取…" : "已加入本 Tab，开始爬取…", "success");

      // 立即爬取（不依赖尚未提交的 previewCand state）
      setLivePreviewLoading(true);
      setLivePreviewFailed(false);
      setLivePreviewBody(null);
      setLivePreviewMeta(null);
      const cacheKey = [
        "v3-webapi-fox",
        mapped.id,
        mapped.url,
        lastSearchKeyword || "",
        mapped.channel || "",
      ].join("::");
      try {
        if (previewLikelyNeedsBrowser(mapped.channel, mapped.url)) {
          const ready = await ensureCrawlerReady();
          if (!ready) {
            const body = `[爬虫未就绪] 已取消预览抓取\n\nURL: ${mapped.url}`;
            setLivePreviewBody(body);
            setLivePreviewFailed(true);
            previewCacheRef.current[cacheKey] = {
              body,
              failed: true,
              meta: { channel: mapped.channel },
            };
            return;
          }
        }
        const fr = await fetchPriorUrlPreview(projectId, mapped.url, {
          channel: mapped.channel || null,
          kind: mapped.kind,
          tier: mapped.tier || null,
          searchKeyword: lastSearchKeyword || null,
          officialPending: false,
          forceRefresh: false,
        });
        if (isOk(fr.code) && fr.data) {
          applyPreviewPayload(
            cacheKey,
            fr.data as Record<string, unknown>,
            mapped.url,
            mapped.channel,
          );
        } else {
          const err = fr.data?.error || fr.message || "无正文";
          const detail = fr.data?.detail ? `\n${fr.data.detail}` : "";
          const body = `[fetch-url 预览失败] ${err}${detail}\n\nURL: ${mapped.url}`;
          setLivePreviewBody(body);
          setLivePreviewFailed(true);
          previewCacheRef.current[cacheKey] = {
            body,
            failed: true,
            meta: { channel: mapped.channel },
          };
        }
      } catch (e) {
        const body = `[fetch-url 异常] ${String(e)}\n\nURL: ${mapped.url}`;
        setLivePreviewBody(body);
        setLivePreviewFailed(true);
      } finally {
        setLivePreviewLoading(false);
        setCacheTick((n) => n + 1);
      }
    } finally {
      setManualBusy(false);
    }
  };

  const requestPreview = (id: string) => {
    if (dirty && previewCand && previewCand.id !== id) {
      if (!window.confirm("当前预览有未保存编辑，切换将丢弃改动。继续？")) return;
    }
    onPreview(id);
  };

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="h6" gutterBottom>
        {mode === "inbox" || !searched ? "查找可靠资料" : "预览 → 勾选 → 入库"}
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        点击查找会先确认关键词（默认项目名），再按写死四渠道（GitHub/Gitee/官网/OpenAPI）整理候选 → 人预览勾选 → 入库到
        <code>先验资料数据/</code>
        {liveSearch
          ? "（live：预览只显示 fetch-url 真抓正文，禁止 mock 回退）"
          : "（fixture：预览为 mock，禁止当真抓权威）"}
        。按渠道 Tab 浏览；噪声默认隐藏。点列表只选中；须点「爬取数据/重新爬取」才真抓。已爬结果会话缓存，切换回来直接展示。官网入库前须「确认官网」。
      </Typography>
      {!liveSearch ? (
        <Alert severity="warning" sx={{ mb: 2 }}>
          当前 search=fixture：预览正文是界面 mock，不是 URL 抓取。开齐 ARW_PRIOR_ENABLED + LIBRARY + AGENT_SEARCH
          后才会真抓。
        </Alert>
      ) : null}

      {!searched && !searching ? (
        <>
          <Alert severity="info" sx={{ mb: 2 }}>
            尚未查找。点中央按钮后先确认关键词，再开始；完成后可在右侧预览整理稿并勾选入库。
          </Alert>
          <Box sx={PRIOR_ACTION_ZONE_SX}>
            <Button variant="contained" onClick={onStartSearch} sx={PRIOR_ACTION_BTN_SX}>
              开始查找资料
            </Button>
          </Box>
        </>
      ) : null}

      {searching ? (
        <Box sx={PRIOR_ACTION_ZONE_SX}>
          <CircularProgress size={28} />
          <Typography>
            Agent 正在按「{lastSearchKeyword || "…"}」整理候选文档…
          </Typography>
        </Box>
      ) : null}

      {searched && !searching ? (
        <Stack spacing={2}>
          <Box
            sx={{
              display: "grid",
              gridTemplateColumns: { xs: "1fr", md: "minmax(280px, 38%) minmax(0, 1fr)" },
              gridTemplateRows: { xs: "auto", md: "minmax(0, 1fr)" },
              gap: 2,
              width: "100%",
              height: { xs: "auto", md: "min(70vh, calc(100vh - 220px))" },
              maxHeight: { xs: "none", md: "calc(100vh - 200px)" },
              minHeight: { xs: 360, md: 420 },
              alignItems: "stretch",
              overflow: "hidden",
            }}
          >
            <Stack spacing={0} sx={{ minHeight: 0, height: "100%", maxHeight: "100%", overflow: "hidden" }}>
              {/* 标题 + 渠道 Tab：固定不随列表滚动（与资料库菜单同款） */}
              <Box sx={{ ...PRIOR_MENU_TABS_WRAP_SX, flexShrink: 0, zIndex: 2 }}>
                <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap sx={{ mb: 0.5 }}>
                  <Typography variant="subtitle1" fontWeight={800} sx={{ letterSpacing: 0.2 }}>
                    候选列表{liveSearch ? "（live · 四渠道）" : "（fixture）"}
                  </Typography>
                  {noiseHidden.length > 0 ? (
                    <Button size="small" color="inherit" onClick={() => setShowNoise((v) => !v)}>
                      {showNoise ? "隐藏噪声" : `显示噪声（${noiseHidden.length}）`}
                    </Button>
                  ) : null}
                </Stack>
                <Tabs
                  value={channelTab}
                  onChange={(_, v: string) => setChannelTab(v)}
                  variant="scrollable"
                  scrollButtons="auto"
                  sx={PRIOR_MENU_TABS_SX}
                >
                  {(
                    [
                      ["all", "全部"],
                      ["official", "官网"],
                      ["openapi", "OpenAPI"],
                      ["github", "GitHub"],
                      ["gitee", "Gitee"],
                      ["forum", "社区"],
                      ["aux", "辅助资料"],
                    ] as const
                  ).map(([id, label]) => (
                    <Tab
                      key={id}
                      value={id}
                      label={`${label} (${id === "all" ? channelCounts.all || 0 : channelCounts[id] || 0})`}
                      sx={PRIOR_MENU_TAB_SX}
                    />
                  ))}
                </Tabs>
              </Box>

              <Stack spacing={1} sx={{ flex: 1, minHeight: 0, overflow: "auto", pr: 0.5 }}>
                {primaryList.map((c) => (
                  <Paper
                    key={c.id}
                    variant="outlined"
                    onClick={() => requestPreview(c.id)}
                    sx={{
                      p: 1.5,
                      cursor: "pointer",
                      borderColor: previewCandidateId === c.id ? "#0B5FFF" : "divider",
                      bgcolor: previewCandidateId === c.id ? "rgba(11,95,255,0.04)" : undefined,
                      "&:hover": {
                        borderColor: "#0B5FFF",
                        bgcolor: "rgba(11,95,255,0.03)",
                      },
                    }}
                  >
                    <Stack direction="row" alignItems="flex-start" spacing={1}>
                      <Checkbox
                        checked={!!selected[c.id]}
                        onClick={(e) => e.stopPropagation()}
                        onChange={() => onToggle(c.id)}
                        disabled={c.kind === "noise"}
                        sx={{ pt: 0.25 }}
                      />
                      <Box flex={1}>
                        <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
                          <Typography fontWeight={800}>{c.title}</Typography>
                          <Chip
                            size="small"
                            color="primary"
                            variant="outlined"
                            label={channelLabel(inferCandidateChannel(c))}
                          />
                          <Chip
                            size="small"
                            label={kindLabel(c.kind)}
                            color={c.kind === "noise" ? "error" : "default"}
                          />
                          {c.tier === "core" ? (
                            <Chip size="small" color="success" variant="outlined" label="核心" />
                          ) : c.tier === "secondary" ? (
                            <Chip size="small" variant="outlined" label="次要" />
                          ) : c.tier === "aux" ? (
                            <Chip size="small" variant="outlined" label="辅助参考" />
                          ) : c.tier ? (
                            <Chip size="small" variant="outlined" label={c.tier} />
                          ) : null}
                          {c.officialPending ? (
                            <Chip size="small" color="warning" label="官网待确认" />
                          ) : null}
                          {c.kind === "noise" ? (
                            <Chip size="small" color="error" label="默认拒绝" />
                          ) : null}
                          {c.source === "connect" ? (
                            <Chip size="small" color="success" variant="outlined" label="OpenAPI·连接" />
                          ) : null}
                          {c.approvable === false && !c.officialPending && c.kind !== "noise" ? (
                            <Chip size="small" variant="outlined" label="默认不勾选" />
                          ) : null}
                          {ingestedUrls.has(c.url) || c.inboxStatus === "approved" ? (
                            <Chip size="small" color="success" label="已入库" />
                          ) : null}
                          {c.source === "manual" ? (
                            <Chip size="small" color="secondary" variant="outlined" label="手加" />
                          ) : null}
                          {candidateDrafts[c.id] != null ? (
                            <Chip size="small" color="info" label="已编辑" />
                          ) : null}
                        </Stack>
                        <Typography variant="body2" color="text.secondary">
                          {c.summary}
                        </Typography>
                        <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.5 }}>
                          {c.versionHint} · 点击条目预览
                        </Typography>
                      </Box>
                    </Stack>
                  </Paper>
                ))}
                {!primaryList.length ? (
                  <Typography variant="body2" color="text.secondary">
                    {channelTab === "aux" ? "当前无辅助资料。" : "当前渠道下暂无候选。"}
                    {noiseHidden.length ? "（噪声默认隐藏，可点上方展开）" : ""}
                  </Typography>
                ) : null}
                {/* 列表下方居中：添加爬取地址（禁止在「全部」） */}
                <Box sx={{ pt: 1.5, pb: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 1 }}>
                  {channelTab === "all" ? (
                    <Typography variant="caption" color="text.secondary">
                      手加地址请先切到具体渠道 Tab（官网 / GitHub 等）
                    </Typography>
                  ) : manualAddOpen ? (
                    <Stack
                      direction={{ xs: "column", sm: "row" }}
                      spacing={1}
                      alignItems="center"
                      sx={{ width: "100%", maxWidth: 520 }}
                    >
                      <TextField
                        size="small"
                        fullWidth
                        placeholder={`粘贴 ${channelLabel(channelTab)} 地址…`}
                        value={manualUrl}
                        onChange={(e) => setManualUrl(e.target.value)}
                        disabled={manualBusy}
                      />
                      <Button
                        size="small"
                        variant="contained"
                        disabled={manualBusy || !manualUrl.trim()}
                        onClick={() => void onManualAddAndCrawl()}
                        sx={{ flexShrink: 0, fontWeight: 800 }}
                      >
                        {manualBusy ? "处理中…" : "爬取数据"}
                      </Button>
                      <Button
                        size="small"
                        disabled={manualBusy}
                        onClick={() => {
                          setManualAddOpen(false);
                          setManualUrl("");
                        }}
                      >
                        取消
                      </Button>
                    </Stack>
                  ) : (
                    <Button
                      size="small"
                      variant="outlined"
                      onClick={() => setManualAddOpen(true)}
                      sx={{ fontWeight: 700 }}
                    >
                      添加爬取地址
                    </Button>
                  )}
                </Box>
              </Stack>
            </Stack>

            <Paper
              variant="outlined"
              sx={{
                p: 2,
                bgcolor: "#FAFBFD",
                display: "flex",
                flexDirection: "column",
                minHeight: 0,
                height: "100%",
                maxHeight: "100%",
                overflow: "hidden",
              }}
            >
              <Stack
                direction="row"
                alignItems="center"
                justifyContent="space-between"
                sx={{ mb: 1, flexShrink: 0 }}
                flexWrap="wrap"
                useFlexGap
              >
                <Typography variant="subtitle2">文档预览（入库前 · 可编辑）</Typography>
                <Stack direction="row" spacing={1} alignItems="center">
                  {liveSearch && previewCand && previewCand.kind !== "noise" ? (
                    <Button
                      size="small"
                      variant="contained"
                      disabled={livePreviewLoading}
                      onClick={() => void runCrawl({ force: hasCrawlData })}
                      sx={{ fontWeight: 800, bgcolor: "#0B5FFF", "&:hover": { bgcolor: "#0847C7" } }}
                    >
                      {livePreviewLoading
                        ? "爬取中…"
                        : hasCrawlData
                          ? "重新爬取"
                          : "爬取数据"}
                    </Button>
                  ) : null}
                  {previewCand?.officialPending ? (
                    <Button
                      size="small"
                      variant="outlined"
                      color="warning"
                      onClick={() => onConfirmOfficial(previewCand.id)}
                    >
                      确认官网
                    </Button>
                  ) : null}
                  {previewCand ? (
                    <Button
                      size="small"
                      color="error"
                      variant="outlined"
                      onClick={() => onReject(previewCand.id)}
                    >
                      拒绝
                    </Button>
                  ) : null}
                  {previewBase && dirty ? (
                    <Button
                      size="small"
                      variant="contained"
                      disabled={!previewCand}
                      onClick={() => previewCand && onSaveCandidateDraft(previewCand.id, draftBody)}
                      sx={{ fontWeight: 800, bgcolor: "#0B5FFF", "&:hover": { bgcolor: "#0847C7" } }}
                    >
                      保存
                    </Button>
                  ) : null}
                </Stack>
              </Stack>
              {previewBase && previewCand ? (
                <>
                  <Stack
                    direction="row"
                    spacing={1}
                    flexWrap="wrap"
                    useFlexGap
                    sx={{ mb: 1, flexShrink: 0 }}
                  >
                    <Chip size="small" label={previewBase.previewKindLabel} />
                    <Chip
                      size="small"
                      color={
                        !liveSearch
                          ? "warning"
                          : previewBase.approved
                            ? "success"
                            : "error"
                      }
                      label={
                        !liveSearch
                          ? "fixture·不可当真抓"
                          : previewCand.officialPending
                            ? "官网待确认"
                            : previewCand.kind === "noise"
                              ? "默认拒绝"
                              : previewBase.approved
                                ? "可入库"
                                : "默认不批准"
                      }
                    />
                    {livePreviewLoading ? <Chip size="small" label="抓取中…" /> : null}
                    {liveSearch && (livePreviewMeta?.channel || previewCand.channel) ? (
                      <Chip
                        size="small"
                        variant="outlined"
                        label={`渠道 ${livePreviewMeta?.channel || previewCand.channel}`}
                      />
                    ) : null}
                    {liveSearch && previewCand.tier === "core" ? (
                      <Chip size="small" color="success" variant="outlined" label="核心" />
                    ) : liveSearch && previewCand.tier === "secondary" ? (
                      <Chip size="small" variant="outlined" label="次要" />
                    ) : liveSearch && previewCand.tier === "aux" ? (
                      <Chip size="small" variant="outlined" label="辅助参考" />
                    ) : liveSearch && previewCand.tier ? (
                      <Chip size="small" variant="outlined" label={previewCand.tier} />
                    ) : null}
                    {livePreviewMeta?.fetchMode ? (
                      <Chip
                        size="small"
                        color="info"
                        variant="outlined"
                        label={`抓取 ${livePreviewMeta.fetchMode}`}
                      />
                    ) : null}
                    {typeof livePreviewMeta?.expandFollowedOk === "number" &&
                    livePreviewMeta.expandFollowedOk > 0 ? (
                      <Chip
                        size="small"
                        color="success"
                        variant="outlined"
                        label={`扩抓 ${livePreviewMeta.expandFollowedOk} 链`}
                      />
                    ) : null}
                    {dirty ? <Chip size="small" color="warning" label="未保存" /> : null}
                    {candidateDrafts[previewCand.id] != null && !dirty ? (
                      <Chip size="small" color="info" label="已保存编辑" />
                    ) : null}
                  </Stack>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                    display="block"
                    sx={{ mb: 0.5, flexShrink: 0 }}
                  >
                    原链：{previewBase.sourceUrl}
                  </Typography>
                  {livePreviewMeta?.resolvedUrl &&
                  livePreviewMeta.resolvedUrl !== previewBase.sourceUrl ? (
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      display="block"
                      sx={{ mb: 1, flexShrink: 0 }}
                    >
                      实抓：{livePreviewMeta.resolvedUrl}
                    </Typography>
                  ) : (
                    <Box sx={{ mb: 1, flexShrink: 0 }} />
                  )}
                  <Box
                    sx={{
                      flex: 1,
                      minHeight: 0,
                      overflow: "hidden",
                      display: "flex",
                      flexDirection: "column",
                    }}
                  >
                    {livePreviewLoading ? (
                      <Box sx={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
                        <PriorFetchProgress
                          channel={livePreviewMeta?.channel || previewCand.channel}
                          url={previewCand.url}
                        />
                      </Box>
                    ) : livePreviewMeta?.githubBundle && projectId && !livePreviewFailed ? (
                      <Box sx={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex" }}>
                        <GitHubRepoPreview
                          projectId={projectId}
                          bundle={livePreviewMeta.githubBundle}
                        />
                      </Box>
                    ) : livePreviewMeta?.webapiCatalog?.apis?.length &&
                      !livePreviewFailed ? (
                      <Box
                        sx={{
                          flex: 1,
                          minHeight: 0,
                          overflow: "hidden",
                          display: "flex",
                          flexDirection: "column",
                        }}
                      >
                        <Tabs
                          value={webapiPreviewTab}
                          onChange={(_, v) => setWebapiPreviewTab(v)}
                          sx={{ minHeight: 36, mb: 1, flexShrink: 0 }}
                        >
                          <Tab value="fox" label="接口目录" sx={{ minHeight: 36, py: 0 }} />
                          <Tab value="raw" label="原文" sx={{ minHeight: 36, py: 0 }} />
                        </Tabs>
                        {webapiPreviewTab === "fox" ? (
                          <Box sx={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
                            <WebApiFoxPreview catalog={livePreviewMeta.webapiCatalog} />
                          </Box>
                        ) : (
                          <Box
                            sx={{
                              flex: 1,
                              minHeight: 0,
                              overflow: "hidden",
                              display: "flex",
                              flexDirection: "column",
                            }}
                          >
                            <Box sx={{ flexShrink: 0, maxHeight: "30%", overflowY: "auto" }}>
                              <PriorContentImages text={draftBody} />
                            </Box>
                            <TextField
                              multiline
                              fullWidth
                              value={draftBody}
                              onChange={(e) => setDraftBody(e.target.value)}
                              sx={{
                                flex: 1,
                                minHeight: 0,
                                display: "flex",
                                flexDirection: "column",
                                "& .MuiInputBase-root": {
                                  flex: 1,
                                  alignItems: "stretch",
                                  fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                                  fontSize: "0.88rem",
                                  lineHeight: 1.55,
                                  bgcolor: "#fff",
                                  overflow: "hidden",
                                  maxHeight: "100%",
                                },
                                "& .MuiInputBase-input": {
                                  overflow: "auto !important",
                                  maxHeight: "100%",
                                  boxSizing: "border-box",
                                  height: "100% !important",
                                },
                              }}
                            />
                          </Box>
                        )}
                      </Box>
                    ) : (
                      <Box
                        sx={{
                          flex: 1,
                          minHeight: 0,
                          overflow: "hidden",
                          display: "flex",
                          flexDirection: "column",
                        }}
                      >
                        <Box sx={{ flexShrink: 0, maxHeight: "30%", overflowY: "auto" }}>
                          <PriorContentImages text={draftBody} />
                        </Box>
                        <TextField
                          multiline
                          fullWidth
                          value={draftBody}
                          onChange={(e) => setDraftBody(e.target.value)}
                          sx={{
                            flex: 1,
                            minHeight: 0,
                            display: "flex",
                            flexDirection: "column",
                            "& .MuiInputBase-root": {
                              flex: 1,
                              alignItems: "stretch",
                              fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                              fontSize: "0.88rem",
                              lineHeight: 1.55,
                              bgcolor: "#fff",
                              overflow: "hidden",
                              maxHeight: "100%",
                            },
                            "& .MuiInputBase-input": {
                              overflow: "auto !important",
                              maxHeight: "100%",
                              boxSizing: "border-box",
                              height: "100% !important",
                            },
                          }}
                        />
                      </Box>
                    )}
                  </Box>
                </>
              ) : (
                <Typography color="text.secondary">点击左侧条目预览并可编辑 Agent 整理稿</Typography>
              )}
            </Paper>
          </Box>

          <Stack direction="row" spacing={1} justifyContent="center" flexWrap="wrap" useFlexGap>
            <Button variant="outlined" onClick={onStartSearch} sx={{ minWidth: 160, height: 44 }}>
              重新查找资料
            </Button>
            <Button
              variant="contained"
              onClick={() => {
                // 入库时带上当前未保存编辑，避免 setState 异步丢稿
                const override =
                  dirty && previewCand ? { [previewCand.id]: draftBody } : undefined;
                onIngest(override);
              }}
              sx={{ ...PRIOR_ACTION_BTN_SX, minWidth: 220 }}
            >
              入库选中{selectedCount ? `（${selectedCount}）` : ""}
            </Button>
          </Stack>
        </Stack>
      ) : null}
    </Paper>
  );
}

function LibraryPanel(props: {
  projectId: string;
  docs: PriorDoc[];
  folders: PriorFolder[];
  activeFolder: string;
  setActiveFolder: (v: string) => void;
  newFolderName: string;
  setNewFolderName: (v: string) => void;
  newNoteName: string;
  setNewNoteName: (v: string) => void;
  liveLibrary: boolean;
  dragDocId: string | null;
  setDragDocId: (v: string | null) => void;
  activeDoc: PriorDoc | null;
  setActiveDocId: (v: string | null) => void;
  ruleDocs: { id: string; name: string; size: number }[];
  supplementDocs: { id: string; name: string; size: number }[];
  onRefreshRules: () => void;
  onRefreshSupplement: () => void;
  onDeleteDoc: (id: string) => void;
  onRenameDoc: (id: string) => void;
  onSaveDoc: (id: string, body: string) => void | Promise<void>;
  onCreateFolder: () => void | Promise<void>;
  onDeleteFolder: (name: string) => void | Promise<void>;
  onCreateNote: () => void | Promise<void>;
  onDropToFolder: (folderName: string) => void | Promise<void>;
}) {
  const {
    projectId,
    docs,
    folders,
    activeFolder,
    setActiveFolder,
    newFolderName,
    setNewFolderName,
    newNoteName,
    setNewNoteName,
    liveLibrary,
    setDragDocId,
    activeDoc,
    setActiveDocId,
    ruleDocs,
    supplementDocs,
    onRefreshRules,
    onRefreshSupplement,
    onDeleteDoc,
    onRenameDoc,
    onSaveDoc,
    onCreateFolder,
    onDeleteFolder,
    onCreateNote,
    onDropToFolder,
  } = props;
  const isRulesTab = activeFolder === RULES_FOLDER_LABEL;
  const isSupplementTab = activeFolder === SUPPLEMENT_FOLDER_LABEL;
  const isBypassTab = isRulesTab || isSupplementTab;
  const isAllTab = activeFolder === LIBRARY_ALL_TAB;
  const [draftBody, setDraftBody] = useState("");
  const [ghBundle, setGhBundle] = useState<GithubBundle | null>(null);
  const [rulePreview, setRulePreview] = useState<{ name: string; body: string } | null>(null);
  const [supplementPreview, setSupplementPreview] = useState<{ name: string; body: string } | null>(
    null,
  );
  const dirty = !!activeDoc && !isBypassTab && draftBody !== activeDoc.body;
  const showPreview = isRulesTab
    ? !!rulePreview
    : isSupplementTab
      ? !!supplementPreview
      : !!activeDoc;
  const folderDocs = isAllTab
    ? docs
    : docs.filter((d) => d.folder === activeFolder);

  const visibleTabs = useMemo(() => {
    const byName = new Map(folders.filter((f) => !f.system).map((f) => [f.name, f]));
    const ordered: PriorFolder[] = [
      { id: "f_all", name: LIBRARY_ALL_TAB },
    ];
    for (const name of LIBRARY_CHIP_ORDER) {
      if (name === RULES_FOLDER_LABEL) {
        ordered.push({ id: "f_rules", name: RULES_FOLDER_LABEL });
        continue;
      }
      if (name === SUPPLEMENT_FOLDER_LABEL) {
        ordered.push({ id: "f_supplement", name: SUPPLEMENT_FOLDER_LABEL });
        continue;
      }
      const hit = byName.get(name);
      if (hit) {
        ordered.push(hit);
        byName.delete(name);
      }
    }
    for (const f of byName.values()) ordered.push(f);
    return ordered;
  }, [folders]);

  const folderCounts = useMemo(() => {
    const counts: Record<string, number> = { [LIBRARY_ALL_TAB]: docs.length };
    for (const d of docs) {
      const f = d.folder || "";
      counts[f] = (counts[f] || 0) + 1;
    }
    counts[RULES_FOLDER_LABEL] = ruleDocs.length;
    counts[SUPPLEMENT_FOLDER_LABEL] = supplementDocs.length;
    return counts;
  }, [docs, ruleDocs.length, supplementDocs.length]);

  const tabValue = useMemo(() => {
    if (visibleTabs.some((f) => f.name === activeFolder)) return activeFolder;
    return LIBRARY_ALL_TAB;
  }, [visibleTabs, activeFolder]);

  useEffect(() => {
    setDraftBody(activeDoc?.body ?? "");
    setGhBundle(null);
    if (!activeDoc || isBypassTab) return;
    const isGh =
      activeDoc.previewKind === "github_repo" ||
      activeDoc.kind === "github_repo" ||
      activeDoc.fetchMode === "github_bundle";
    if (!isGh || !projectId || !liveLibrary) return;
    let cancelled = false;
    void (async () => {
      const r = await fetchPriorDoc(projectId, activeDoc.id);
      if (cancelled || !isOk(r.code) || !r.data?.body) return;
      try {
        const meta = JSON.parse(r.data.body) as GithubBundle;
        if (meta && typeof meta === "object") {
          setGhBundle({
            ...meta,
            ok: meta.ok !== false,
            owner: meta.owner || activeDoc.githubOwner,
            repo: meta.repo || activeDoc.githubRepo,
          });
        }
      } catch {
        /* 非 JSON meta 则保持正文预览 */
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [
    activeDoc?.id,
    activeDoc?.body,
    activeDoc?.previewKind,
    activeDoc?.kind,
    activeDoc?.fetchMode,
    activeDoc?.githubOwner,
    activeDoc?.githubRepo,
    isBypassTab,
    projectId,
    liveLibrary,
  ]);

  useEffect(() => {
    if (!isRulesTab) setRulePreview(null);
  }, [isRulesTab]);

  useEffect(() => {
    if (!isSupplementTab) setSupplementPreview(null);
  }, [isSupplementTab]);

  const closePreview = () => {
    if (dirty && !window.confirm("有未保存的编辑，确定关闭预览？")) return;
    setActiveDocId(null);
    setRulePreview(null);
    setSupplementPreview(null);
    setGhBundle(null);
  };

  const openRule = async (name: string) => {
    if (!projectId || !liveLibrary) {
      setRulePreview({ name, body: "（fixture）请开启 live 后预览真文件。" });
      return;
    }
    const r = await fetchRuleDocContent(projectId, name);
    if (!isOk(r.code) || !r.data) {
      setRulePreview({ name, body: r.message || "读取失败" });
      return;
    }
    if (!r.data.previewable) {
      setRulePreview({ name, body: r.data.detail || "不可预览" });
      return;
    }
    setRulePreview({ name, body: r.data.body || "" });
    setActiveDocId(null);
    setSupplementPreview(null);
  };

  const openSupplement = async (name: string) => {
    if (!projectId || !liveLibrary) {
      setSupplementPreview({ name, body: "（fixture）请开启 live 后预览真文件。" });
      return;
    }
    const r = await fetchSupplementDocContent(projectId, name);
    if (!isOk(r.code) || !r.data) {
      setSupplementPreview({ name, body: r.message || "读取失败" });
      return;
    }
    if (!r.data.previewable) {
      setSupplementPreview({ name, body: r.data.detail || "不可预览" });
      return;
    }
    setSupplementPreview({ name, body: r.data.body || "" });
    setActiveDocId(null);
    setRulePreview(null);
  };

  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Stack direction="row" alignItems="center" justifyContent="space-between" sx={{ mb: 1 }}>
        <Typography variant="h6">资料库 · 已入库文档</Typography>
        <Chip
          size="small"
          label={
            isRulesTab
              ? `规则 ${ruleDocs.length}`
              : isSupplementTab
                ? `补充 ${supplementDocs.length}`
                : `${docs.length} 份`
          }
          color={liveLibrary ? "success" : "default"}
        />
      </Stack>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        按渠道归类展示；GitHub 仓与查找步同款树预览。规则在「{RULES_FOLDER_LABEL}」（
        <code>系统规则文档/</code>
        ）；补充在「{SUPPLEMENT_FOLDER_LABEL}」（
        <code>补充资料/</code>
        ）。
        {liveLibrary ? " live 真写盘。" : " fixture。"}
      </Typography>

      {!isBypassTab ? (
        <Stack direction={{ xs: "column", md: "row" }} spacing={1} sx={{ mb: 2 }} alignItems="flex-start">
          <TextField
            size="small"
            label="新文件夹"
            value={newFolderName}
            onChange={(e) => setNewFolderName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void onCreateFolder();
            }}
            sx={{ minWidth: 160 }}
          />
          <Button variant="outlined" onClick={() => void onCreateFolder()} sx={{ height: 40 }}>
            新建文件夹
          </Button>
          <TextField
            size="small"
            label="新笔记名"
            value={newNoteName}
            onChange={(e) => setNewNoteName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") void onCreateNote();
            }}
            sx={{ minWidth: 160 }}
          />
          <Button variant="outlined" onClick={() => void onCreateNote()} sx={{ height: 40 }}>
            新建笔记
          </Button>
        </Stack>
      ) : (
        <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
          {isRulesTab ? (
            <Button size="small" variant="outlined" onClick={onRefreshRules}>
              刷新规则列表
            </Button>
          ) : (
            <Button size="small" variant="outlined" onClick={onRefreshSupplement}>
              刷新补充资料
            </Button>
          )}
        </Stack>
      )}

      <Box sx={PRIOR_MENU_TABS_WRAP_SX}>
        <Tabs
          value={tabValue}
          onChange={(_, v: string) => {
            setActiveFolder(v);
            setActiveDocId(null);
            setRulePreview(null);
            setSupplementPreview(null);
          }}
          variant="scrollable"
          scrollButtons="auto"
          sx={PRIOR_MENU_TABS_SX}
        >
          {visibleTabs.map((f) => {
            const deletable =
              !f.system &&
              f.name !== LIBRARY_ALL_TAB &&
              f.name !== RULES_FOLDER_LABEL &&
              f.name !== SUPPLEMENT_FOLDER_LABEL &&
              !(LIBRARY_CHIP_ORDER as readonly string[]).includes(f.name);
            const count = folderCounts[f.name] || 0;
            return (
              <Tab
                key={f.id}
                value={f.name}
                label={`${f.name} (${count})`}
                sx={PRIOR_MENU_TAB_SX}
                onDragOver={(e) => {
                  if (
                    f.name === LIBRARY_ALL_TAB ||
                    f.name === RULES_FOLDER_LABEL ||
                    f.name === SUPPLEMENT_FOLDER_LABEL
                  )
                    return;
                  e.preventDefault();
                }}
                onDrop={(e) => {
                  if (
                    f.name === LIBRARY_ALL_TAB ||
                    f.name === RULES_FOLDER_LABEL ||
                    f.name === SUPPLEMENT_FOLDER_LABEL
                  )
                    return;
                  e.preventDefault();
                  void onDropToFolder(f.name);
                }}
                onContextMenu={
                  deletable
                    ? (e) => {
                        e.preventDefault();
                        void onDeleteFolder(f.name);
                      }
                    : undefined
                }
              />
            );
          })}
        </Tabs>
      </Box>

      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: showPreview
            ? { xs: "1fr", md: "minmax(280px, 36%) minmax(0, 1fr)" }
            : "1fr",
          gridTemplateRows: { xs: "auto", md: "minmax(0, 1fr)" },
          gap: 2,
          width: "100%",
          height: { xs: "auto", md: "min(70vh, calc(100vh - 240px))" },
          maxHeight: { xs: "none", md: "calc(100vh - 220px)" },
          minHeight: { xs: 280, md: 420 },
          alignItems: "stretch",
          overflow: "hidden",
        }}
      >
        <Paper variant="outlined" sx={{ minHeight: 0, height: "100%", overflow: "auto" }}>
          <List disablePadding>
            {isRulesTab
              ? ruleDocs.map((r, i) => (
                  <ListItemButton
                    key={r.id}
                    selected={rulePreview?.name === r.name}
                    onClick={() => void openRule(r.name)}
                    divider={i < ruleDocs.length - 1}
                    sx={{ py: 1.5, px: 2 }}
                  >
                    <ListItemText
                      primary={r.name}
                      secondary={`系统规则文档/ · ${(r.size / 1024).toFixed(1)} KB`}
                      primaryTypographyProps={{ fontWeight: 700, noWrap: true }}
                      secondaryTypographyProps={{ noWrap: true }}
                    />
                  </ListItemButton>
                ))
              : isSupplementTab
                ? supplementDocs.map((r, i) => (
                    <ListItemButton
                      key={r.id}
                      selected={supplementPreview?.name === r.name}
                      onClick={() => void openSupplement(r.name)}
                      divider={i < supplementDocs.length - 1}
                      sx={{ py: 1.5, px: 2 }}
                    >
                      <ListItemText
                        primary={r.name}
                        secondary={`补充资料/ · ${(r.size / 1024).toFixed(1)} KB`}
                        primaryTypographyProps={{ fontWeight: 700, noWrap: true }}
                        secondaryTypographyProps={{ noWrap: true }}
                      />
                    </ListItemButton>
                  ))
                : folderDocs.map((d, i) => (
                    <ListItemButton
                      key={d.id}
                      selected={activeDoc?.id === d.id}
                      draggable
                      onDragStart={() => setDragDocId(d.id)}
                      onDragEnd={() => setDragDocId(null)}
                      onClick={() => {
                        if (dirty && activeDoc && activeDoc.id !== d.id) {
                          if (!window.confirm("当前文档有未保存编辑，切换将丢弃改动。继续？")) return;
                        }
                        setActiveDocId(d.id);
                      }}
                      divider={i < folderDocs.length - 1}
                      sx={{ py: 1.5, px: 2 }}
                    >
                      <ListItemText
                        primary={d.name}
                        secondary={`${d.folder}${d.channel ? ` · ${d.channel}` : ""}${d.tier ? ` · ${d.tier}` : ""}${d.sourceUrl ? ` · ${d.sourceUrl}` : ""}`}
                        primaryTypographyProps={{ fontWeight: 700, noWrap: true }}
                        secondaryTypographyProps={{ noWrap: true }}
                      />
                    </ListItemButton>
                  ))}
            {isRulesTab && !ruleDocs.length ? (
              <Typography variant="body2" color="text.secondary" sx={{ p: 3 }}>
                规则目录为空。请到上一步「添加规则文档」上传。
              </Typography>
            ) : null}
            {isSupplementTab && !supplementDocs.length ? (
              <Typography variant="body2" color="text.secondary" sx={{ p: 3 }}>
                补充资料目录为空。请到上一步「添加补充资料」上传。
              </Typography>
            ) : null}
            {!isBypassTab && !folderDocs.length ? (
              <Typography variant="body2" color="text.secondary" sx={{ p: 3 }}>
                {isAllTab
                  ? "资料库暂无入库文档。在「预览勾选」入库后会出现在这里。"
                  : `「${activeFolder}」暂无入库文档。入库成功后会自动切到对应夹；也可新建笔记或从其它夹拖入。`}
              </Typography>
            ) : null}
          </List>
        </Paper>

        {showPreview && isRulesTab && rulePreview ? (
          <Paper
            variant="outlined"
            sx={{
              p: 2,
              display: "flex",
              flexDirection: "column",
              minHeight: 0,
              height: "100%",
              overflow: "hidden",
            }}
          >
            <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1, flexShrink: 0 }}>
              <Typography variant="subtitle1" fontWeight={800} noWrap>
                {rulePreview.name}
              </Typography>
              <Button size="small" onClick={closePreview}>
                关闭预览
              </Button>
            </Stack>
            <Box sx={{ flex: 1, minHeight: 0, overflowY: "auto", display: "flex", flexDirection: "column" }}>
              <PriorContentImages text={rulePreview.body} />
              <TextField
                multiline
                fullWidth
                value={rulePreview.body}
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
          </Paper>
        ) : null}

        {showPreview && isSupplementTab && supplementPreview ? (
          <Paper
            variant="outlined"
            sx={{
              p: 2,
              display: "flex",
              flexDirection: "column",
              minHeight: 0,
              height: "100%",
              overflow: "hidden",
            }}
          >
            <Stack
              direction="row"
              justifyContent="space-between"
              alignItems="center"
              sx={{ mb: 1, flexShrink: 0 }}
            >
              <Typography variant="subtitle1" fontWeight={800} noWrap>
                {supplementPreview.name}
              </Typography>
              <Button size="small" onClick={closePreview}>
                关闭预览
              </Button>
            </Stack>
            <Box sx={{ flex: 1, minHeight: 0, overflowY: "auto", display: "flex", flexDirection: "column" }}>
              <PriorContentImages text={supplementPreview.body} />
              <TextField
                multiline
                fullWidth
                value={supplementPreview.body}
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
          </Paper>
        ) : null}

        {showPreview && !isBypassTab && activeDoc ? (
          <Paper
            variant="outlined"
            sx={{
              p: 2,
              display: "flex",
              flexDirection: "column",
              minHeight: 0,
              height: "100%",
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
              <Stack direction="row" spacing={1} alignItems="center">
                {dirty && !ghBundle ? (
                  <Button
                    size="small"
                    variant="contained"
                    onClick={() => void onSaveDoc(activeDoc.id, draftBody)}
                    sx={{ fontWeight: 800, bgcolor: "#0B5FFF", "&:hover": { bgcolor: "#0847C7" } }}
                  >
                    保存
                  </Button>
                ) : null}
                {!ghBundle ? (
                  <Button size="small" onClick={() => onRenameDoc(activeDoc.id)}>
                    重命名
                  </Button>
                ) : null}
                <Button size="small" onClick={closePreview}>
                  关闭预览
                </Button>
                <Button size="small" color="error" onClick={() => onDeleteDoc(activeDoc.id)}>
                  删除
                </Button>
              </Stack>
            </Stack>
            <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap sx={{ mb: 1, flexShrink: 0 }}>
              <Chip size="small" label={activeDoc.folder} />
              {activeDoc.channel ? (
                <Chip size="small" variant="outlined" label={`渠道 ${activeDoc.channel}`} />
              ) : null}
              {activeDoc.fetchMode ? (
                <Chip size="small" color="info" variant="outlined" label={`抓取 ${activeDoc.fetchMode}`} />
              ) : null}
            </Stack>
            <Typography variant="caption" color="text.secondary" display="block" sx={{ mb: 1, flexShrink: 0 }}>
              原链：{activeDoc.sourceUrl || "本地手建"}
            </Typography>
            {ghBundle?.ok ? (
              <Box sx={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex" }}>
                <GitHubRepoPreview projectId={projectId} bundle={ghBundle} />
              </Box>
            ) : (
              <Box sx={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex", flexDirection: "column" }}>
                <Box sx={{ flexShrink: 0, maxHeight: "30%", overflowY: "auto" }}>
                  <PriorContentImages text={draftBody} />
                </Box>
                <TextField
                  multiline
                  fullWidth
                  value={draftBody}
                  onChange={(e) => setDraftBody(e.target.value)}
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
    </Paper>
  );
}
