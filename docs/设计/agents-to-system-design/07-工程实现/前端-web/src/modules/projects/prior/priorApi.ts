/**
 * 先验资料台 · 真 API 客户端（E1-d）。
 *
 * 作用：封装 /prior/*；旗 off 时由页面保持 fixture，本模块不强制写盘。
 * 业务关联：架构落地-优化步骤-先验资料台S0b-API库真写盘.md §5 · §6。
 * 上游：PriorDeskPage。
 * 下游：后端 prior_library；不碰 reverse/map。
 */
import {
  deleteJson,
  getActorId,
  getJson,
  isOk,
  patchJson,
  postJson,
  putJson,
  type Envelope,
} from "../../../platform/apiClient";
import type { PriorDoc, PriorFolder } from "./fixtureData";

export type PriorStatus = {
  enabled: boolean;
  reason?: string | null;
  scaffolded?: boolean;
  prior_root?: string;
  agent_search?: boolean;
};

export type PriorInboxCandidate = {
  id: string;
  title: string;
  url: string;
  domain?: string;
  kind?: string;
  tier?: string;
  version_hint?: string;
  summary?: string;
  status?: string;
  channel?: string;
  reason?: string;
  approvable?: boolean;
  /** §7.1.6 官网探测待确认。 */
  official_pending?: boolean;
  /** 人手加地址。 */
  source?: string;
};

export type PriorLibraryPayload = {
  enabled: boolean;
  folders: Array<{ id: string; name: string; system?: boolean }>;
  docs: Array<{
    id: string;
    name: string;
    folder: string;
    source_url?: string | null;
    resolved_url?: string | null;
    channel?: string | null;
    fetch_mode?: string | null;
    preview_kind?: string;
    mime?: string;
    bytes?: number;
    content_sha256?: string;
    approved?: boolean;
    body?: string;
    tier?: string | null;
    search_keyword?: string | null;
    kind?: string | null;
    rel_path?: string | null;
    github?: { owner?: string; repo?: string; default_branch?: string; commit_sha?: string } | null;
  }>;
};

function base(projectId: string): string {
  return `/api/v1/projects/${projectId}/prior`;
}

/** 将后端 doc 投影为前端 PriorDoc（body 可后补）。 */
export function mapApiDoc(
  d: PriorLibraryPayload["docs"][number],
  body = "",
): PriorDoc {
  const isGh =
    d.kind === "github_repo" ||
    d.fetch_mode === "github_bundle" ||
    d.preview_kind === "github_repo";
  const pk = d.preview_kind;
  const previewKind: PriorDoc["previewKind"] = isGh
    ? "github_repo"
    : pk === "html" || pk === "text" || pk === "markdown"
      ? pk
      : "markdown";
  const gh = d.github;
  return {
    id: d.id,
    name: d.name,
    folder: d.folder,
    sourceUrl: d.source_url || undefined,
    resolvedUrl: d.resolved_url || undefined,
    channel: d.channel || undefined,
    fetchMode: d.fetch_mode || undefined,
    tier: d.tier ?? null,
    kind: d.kind || undefined,
    relPath: d.rel_path || undefined,
    githubOwner: gh?.owner || undefined,
    githubRepo: gh?.repo || undefined,
    previewKind,
    body,
    contentSha256: d.content_sha256 || "",
    approved: d.approved !== false,
  };
}

export function mapApiFolders(
  folders: PriorLibraryPayload["folders"],
): PriorFolder[] {
  return (folders || []).map((f) => ({
    id: f.id,
    name: f.name,
    system: Boolean(f.system),
  }));
}

export async function fetchPriorStatus(
  projectId: string,
): Promise<Envelope<PriorStatus>> {
  return getJson<PriorStatus>(`${base(projectId)}/status`);
}

/** 爬虫引擎探活：up / down / starting。 */
export type CrawlerStatus = {
  enabled?: boolean;
  ready: boolean;
  status: "up" | "down" | "starting" | string;
  engine?: string;
  detail?: string | null;
  last_error?: string | null;
  message?: string;
};

export async function fetchCrawlerStatus(
  projectId: string,
): Promise<Envelope<CrawlerStatus>> {
  return getJson<CrawlerStatus>(`${base(projectId)}/crawler/status`);
}

/** 拉起/热身爬虫；成功 message=拉起成功。 */
export async function startCrawler(
  projectId: string,
): Promise<Envelope<CrawlerStatus & { ok?: boolean }>> {
  return postJson(`${base(projectId)}/crawler/start`, {});
}

export async function fetchPriorLibrary(
  projectId: string,
): Promise<Envelope<PriorLibraryPayload>> {
  return getJson<PriorLibraryPayload>(`${base(projectId)}/library`);
}

export async function fetchPriorDoc(
  projectId: string,
  docId: string,
): Promise<Envelope<{ enabled: boolean; doc: PriorLibraryPayload["docs"][number]; body: string }>> {
  return getJson(`${base(projectId)}/docs/${encodeURIComponent(docId)}`);
}

export async function uploadPriorFile(
  projectId: string,
  file: File | Blob,
  opts: {
    filename: string;
    folder: string;
    tier?: string | null;
    searchKeyword?: string | null;
  },
): Promise<Envelope<{ enabled: boolean; doc?: PriorLibraryPayload["docs"][number]; idempotent?: boolean }>> {
  const fd = new FormData();
  fd.append("file", file, opts.filename);
  fd.append("folder", opts.folder);
  if (opts.tier) fd.append("tier", opts.tier);
  if (opts.searchKeyword) fd.append("search_keyword", opts.searchKeyword);
  const res = await fetch(`${base(projectId)}/upload`, {
    method: "POST",
    headers: { "X-Actor-Id": getActorId() },
    body: fd,
  });
  const text = await res.text();
  try {
    return JSON.parse(text) as Envelope<{
      enabled: boolean;
      doc?: PriorLibraryPayload["docs"][number];
      idempotent?: boolean;
    }>;
  } catch {
    return {
      code: "ARW_INTERNAL_ERROR",
      message: text.slice(0, 200),
      data: { enabled: false },
      request_id: "",
    };
  }
}

export async function createPriorFolder(projectId: string, name: string) {
  return postJson<{ enabled: boolean; folders?: PriorFolder[] }>(
    `${base(projectId)}/folders`,
    { name },
  );
}

export async function patchPriorDoc(
  projectId: string,
  docId: string,
  body: { name?: string; folder?: string; body?: string },
) {
  return patchJson<{ enabled: boolean; doc?: PriorLibraryPayload["docs"][number] }>(
    `${base(projectId)}/docs/${encodeURIComponent(docId)}`,
    body,
  );
}

export async function deletePriorDoc(
  projectId: string,
  docId: string,
  opts?: { confirmSourceMissing?: boolean },
) {
  const q = opts?.confirmSourceMissing ? "?confirm_source_missing=true" : "";
  return deleteJson<{
    enabled: boolean;
    deleted?: string | false;
    source_missing?: boolean;
    warning?: string;
    refs?: Array<{ table?: string; id?: string }>;
    doc_id?: string;
  }>(`${base(projectId)}/docs/${encodeURIComponent(docId)}${q}`);
}

/** 确认后清空 library + 重置已批 inbox，供按勾选重新入库。 */
export async function clearLibraryForReingest(projectId: string) {
  return postJson<{
    enabled?: boolean;
    ok?: boolean;
    deleted_docs?: string[];
    reset_candidates?: string[];
  }>(`${base(projectId)}/library/clear-for-reingest?confirm=true`, {});
}

/** 资料库步核查：只读对账（缓存左轴 vs 已入库）。不写盘。 */
export type PriorReconcileRow = {
  key: string;
  channel?: string | null;
  folder?: string | null;
  title?: string;
  summary?: string;
  source_url?: string;
  cache?: {
    present?: boolean;
    type?: string | null;
    bytes?: number | null;
    brief?: string | null;
  };
  library?: {
    present?: boolean;
    doc_id?: string | null;
    type?: string | null;
    bytes?: number | null;
    brief?: string | null;
  };
  verdict?: "ingested" | "missing" | string;
};

export type PriorReconcileSidecarItem = {
  name: string;
  bytes?: number;
  suffix?: string;
};

export type PriorReconcileSidecarBlock = {
  dir?: string;
  count?: number;
  items?: PriorReconcileSidecarItem[];
};

export type PriorReconcilePayload = {
  ok?: boolean;
  enabled?: boolean;
  reason?: string | null;
  summary?: {
    cache_count?: number;
    ingested_count?: number;
    missing_count?: number;
    library_doc_count?: number;
    cache_bytes_total?: number;
    library_matched_bytes_total?: number;
    library_empty?: boolean;
    rule_docs_count?: number;
    supplement_docs_count?: number;
  };
  rows?: PriorReconcileRow[];
  skipped_cache_files?: number;
  /** 项目根旁路：系统规则文档/ 真实文件清单 */
  rule_docs?: PriorReconcileSidecarBlock;
  /** 项目根旁路：补充资料/ 真实文件清单 */
  supplement_docs?: PriorReconcileSidecarBlock;
};

export async function fetchPriorReconcile(projectId: string) {
  return getJson<PriorReconcilePayload>(`${base(projectId)}/library/reconcile`);
}

/** §7.1.6 人点选确认官网域（confirmOfficial）。 */
export async function confirmOfficial(
  projectId: string,
  body: { host: string; baseUrl?: string; candidateId?: string },
) {
  return postJson<{
    enabled: boolean;
    ok?: boolean;
    host?: string;
    base_url?: string;
    flipped?: number;
  }>(`${base(projectId)}/confirm-official`, {
    host: body.host,
    base_url: body.baseUrl || "",
    candidate_id: body.candidateId || null,
  });
}

export async function deletePriorFolder(
  projectId: string,
  folderId: string,
  confirmNonEmpty: boolean,
) {
  const q = confirmNonEmpty ? "?confirm_non_empty=true" : "";
  return deleteJson(
    `${base(projectId)}/folders/${encodeURIComponent(folderId)}${q}`,
  );
}

export async function runPriorSearch(
  projectId: string,
  keyword: string,
): Promise<
  Envelope<{
    enabled: boolean;
    ok?: boolean;
    reason?: string;
    candidates?: PriorInboxCandidate[];
    accepted?: number;
    dropped?: number;
    skipped_existing?: number;
    approved_kept?: number;
    channels_run?: string[];
    reasons?: string[];
  }>
> {
  return postJson(`${base(projectId)}/search`, { keyword });
}

/** 入库前预览：fetch-url 且不入库（commit_approved=false）。 */
export async function fetchPriorUrlPreview(
  projectId: string,
  url: string,
  opts?: {
    folder?: string;
    channel?: string | null;
    kind?: string | null;
    tier?: string | null;
    searchKeyword?: string | null;
    officialPending?: boolean;
    /** true=忽略磁盘缓存强制重抓（重新爬取） */
    forceRefresh?: boolean;
  },
): Promise<
  Envelope<{
    enabled: boolean;
    ok?: boolean;
    fetch_failed?: boolean;
    committed?: boolean;
    from_cache?: boolean;
    channel?: string;
    fetch_mode?: string;
    source_url?: string;
    resolved_url?: string;
    expand?: {
      followed_ok?: number;
      pages_extra?: number;
    };
    webapi_catalog?: {
      version?: number;
      style?: string;
      api_count?: number;
      apis?: Array<Record<string, unknown>>;
    } | null;
    github_bundle?: Record<string, unknown> | null;
    preview?: {
      body_excerpt?: string;
      name?: string;
      mime?: string;
      preview_kind?: string;
      source_url?: string;
      resolved_url?: string;
      channel?: string;
      fetch_mode?: string;
      expand_followed_ok?: number;
      github_bundle?: Record<string, unknown>;
      webapi_catalog?: {
        version?: number;
        style?: string;
        api_count?: number;
        apis?: Array<Record<string, unknown>>;
      };
    };
    error?: string;
    detail?: string;
  }>
> {
  return postJson(`${base(projectId)}/fetch-url`, {
    url,
    folder: opts?.folder || "笔记",
    channel: opts?.channel || null,
    kind: opts?.kind || null,
    tier: opts?.tier || null,
    search_keyword: opts?.searchKeyword || null,
    official_pending: Boolean(opts?.officialPending),
    commit_approved: false,
    force_refresh: Boolean(opts?.forceRefresh),
  });
}

/** 只读回填未入库预览缓存（刷新后恢复，不触发网络抓取）。 */
export async function fetchPriorPreviewCache(
  projectId: string,
  url: string,
  opts?: { channel?: string | null },
): Promise<
  Envelope<{
    enabled?: boolean;
    ok?: boolean;
    from_cache?: boolean;
    error?: string;
    channel?: string;
    fetch_mode?: string;
    resolved_url?: string;
    expand?: { followed_ok?: number };
    webapi_catalog?: {
      version?: number;
      style?: string;
      api_count?: number;
      apis?: Array<Record<string, unknown>>;
    } | null;
    github_bundle?: Record<string, unknown> | null;
    preview?: {
      body_excerpt?: string;
      channel?: string;
      fetch_mode?: string;
      resolved_url?: string;
      expand_followed_ok?: number;
      github_bundle?: Record<string, unknown>;
      webapi_catalog?: {
        version?: number;
        style?: string;
        api_count?: number;
        apis?: Array<Record<string, unknown>>;
      };
    };
  }>
> {
  const q = new URLSearchParams({ url });
  if (opts?.channel) q.set("channel", opts.channel);
  return getJson(`${base(projectId)}/preview-cache?${q.toString()}`);
}

/** 查找步改正文 → 写回 .cache/preview 原档（入库将迁此缓存）。 */
export async function savePriorPreviewCacheBody(
  projectId: string,
  body: { url: string; body: string; channel?: string | null },
) {
  return putJson<{
    enabled?: boolean;
    ok?: boolean;
    saved?: boolean;
    error?: string;
    from_cache?: boolean;
  }>(`${base(projectId)}/preview-cache`, {
    url: body.url,
    body: body.body,
    channel: body.channel || null,
  });
}

/** GitHub 仓点文件：读真实内容（物化 / zip / raw）。 */
export async function fetchGithubRepoFile(
  projectId: string,
  body: { owner: string; repo: string; path: string; ref?: string },
): Promise<
  Envelope<{
    ok?: boolean;
    path?: string;
    language?: string;
    content?: string;
    encoding?: string;
    content_type?: string;
    preview_kind?: string;
    truncated?: boolean;
    bytes?: number;
    source?: string;
    error?: string;
    detail?: string;
  }>
> {
  return postJson(`${base(projectId)}/github/file`, body);
}

/** 客户端启发：github/gitee 仓页主路径走 raw，通常无需浏览器热身。 */
export function previewLikelyNeedsBrowser(
  channel?: string | null,
  url?: string | null,
): boolean {
  const ch = String(channel || "").toLowerCase();
  const host = (() => {
    try {
      return new URL(String(url || "")).hostname.toLowerCase();
    } catch {
      return "";
    }
  })();
  // 内网 / 本机 → 走连接配置 WebAPI 鉴权，不需要 Playwright 热身
  if (
    host === "localhost" ||
    host === "127.0.0.1" ||
    host.endsWith(".local") ||
    /^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[0-1])\.)/.test(host)
  ) {
    return false;
  }
  if (ch === "official" || ch === "forum") return true;
  if (host.includes("raw.githubusercontent.com")) return false;
  if (ch === "github" || ch === "gitee" || ch === "openapi") return false;
  if (host === "github.com" || host === "gitee.com") return false;
  return true;
}

export type ConnectConfigStatus = {
  enabled?: boolean;
  present?: boolean;
  path_rel?: string;
  base_url?: string | null;
  keys_present?: string[];
  has_password?: boolean;
  has_app_secret?: boolean;
  acct_id_set?: boolean;
  username_set?: boolean;
  login_paths_set?: boolean;
  ok?: boolean;
  message?: string;
};

/** 连接配置探活（无密钥明文）。 */
export async function fetchConnectConfig(
  projectId: string,
): Promise<Envelope<ConnectConfigStatus>> {
  return getJson(`${base(projectId)}/connect-config`);
}

/** 上传 connect.env → 项目组/{项目}/连接配置/。 */
export async function uploadConnectConfig(
  projectId: string,
  file: File,
): Promise<Envelope<ConnectConfigStatus>> {
  const fd = new FormData();
  fd.append("file", file, file.name || "connect.env");
  const res = await fetch(`${base(projectId)}/connect-config`, {
    method: "POST",
    headers: { "X-Actor-Id": getActorId() },
    body: fd,
  });
  return res.json();
}

export async function deleteConnectConfig(
  projectId: string,
): Promise<Envelope<ConnectConfigStatus>> {
  const res = await fetch(`${base(projectId)}/connect-config`, {
    method: "DELETE",
    headers: { "X-Actor-Id": getActorId() },
  });
  return res.json();
}

export async function fetchPriorInbox(
  projectId: string,
): Promise<
  Envelope<{ enabled: boolean; candidates: PriorInboxCandidate[]; approvable_ids?: string[] }>
> {
  return getJson(`${base(projectId)}/inbox`);
}

/** 当前渠道 Tab 人手加爬取地址（URL 与 Tab 不符硬拦）。 */
export async function addManualPriorCandidate(
  projectId: string,
  body: { url: string; channel: string; title?: string; fromConnect?: boolean },
): Promise<
  Envelope<{
    enabled?: boolean;
    ok?: boolean;
    reused?: boolean;
    candidate?: PriorInboxCandidate;
    error?: string;
    detail?: string;
  }>
> {
  return postJson(`${base(projectId)}/inbox/manual`, {
    url: body.url,
    channel: body.channel,
    title: body.title,
    from_connect: Boolean(body.fromConnect),
  });
}

export async function approvePriorCandidate(
  projectId: string,
  candidateId: string,
  opts?: { bodyOverride?: string },
) {
  const payload: { body_override?: string } = {};
  if (opts?.bodyOverride != null && opts.bodyOverride !== "") {
    payload.body_override = opts.bodyOverride;
  }
  return postJson<{
    enabled?: boolean;
    ok?: boolean;
    fetch_fallback?: boolean;
    already?: boolean;
    doc?: PriorLibraryPayload["docs"][number];
  }>(`${base(projectId)}/inbox/${encodeURIComponent(candidateId)}/approve`, payload);
}

/** 系统规则文档列表。 */
export async function fetchRuleDocs(projectId: string) {
  return getJson<{
    enabled?: boolean;
    dir?: string;
    items?: Array<{ name: string; bytes: number; previewable?: boolean; suffix?: string }>;
  }>(`${base(projectId)}/rule-docs`);
}

export async function fetchRuleDocContent(projectId: string, name: string) {
  const q = new URLSearchParams({ name });
  return getJson<{
    enabled?: boolean;
    name?: string;
    previewable?: boolean;
    body?: string;
    detail?: string;
  }>(`${base(projectId)}/rule-docs/content?${q.toString()}`);
}

export async function uploadRuleDoc(projectId: string, file: File) {
  const fd = new FormData();
  fd.append("file", file, file.name);
  const res = await fetch(`${base(projectId)}/rule-docs/upload`, {
    method: "POST",
    headers: { "X-Actor-Id": getActorId() },
    body: fd,
  });
  const text = await res.text();
  try {
    return JSON.parse(text) as Envelope<{
      enabled?: boolean;
      ok?: boolean;
      name?: string;
      bytes?: number;
    }>;
  } catch {
    return {
      code: "ARW_INTERNAL_ERROR",
      message: text.slice(0, 200),
      data: { enabled: false },
      request_id: "",
    };
  }
}

export async function deleteRuleDoc(projectId: string, name: string) {
  const q = new URLSearchParams({ name });
  return deleteJson<{ enabled?: boolean; ok?: boolean; deleted?: string }>(
    `${base(projectId)}/rule-docs?${q.toString()}`,
  );
}

/** 补充资料列表（项目根旁路 · 不进 library）。 */
export async function fetchSupplementDocs(projectId: string) {
  return getJson<{
    enabled?: boolean;
    dir?: string;
    items?: Array<{ name: string; bytes: number; previewable?: boolean; suffix?: string }>;
  }>(`${base(projectId)}/supplement-docs`);
}

export async function fetchSupplementDocContent(projectId: string, name: string) {
  const q = new URLSearchParams({ name });
  return getJson<{
    enabled?: boolean;
    name?: string;
    previewable?: boolean;
    body?: string;
    detail?: string;
  }>(`${base(projectId)}/supplement-docs/content?${q.toString()}`);
}

export async function uploadSupplementDoc(projectId: string, file: File) {
  const fd = new FormData();
  fd.append("file", file, file.name);
  const res = await fetch(`${base(projectId)}/supplement-docs/upload`, {
    method: "POST",
    headers: { "X-Actor-Id": getActorId() },
    body: fd,
  });
  const text = await res.text();
  try {
    return JSON.parse(text) as Envelope<{
      enabled?: boolean;
      ok?: boolean;
      name?: string;
      bytes?: number;
    }>;
  } catch {
    return {
      code: "ARW_INTERNAL_ERROR",
      message: text.slice(0, 200),
      data: { enabled: false },
      request_id: "",
    };
  }
}

export async function deleteSupplementDoc(projectId: string, name: string) {
  const q = new URLSearchParams({ name });
  return deleteJson<{ enabled?: boolean; ok?: boolean; deleted?: string }>(
    `${base(projectId)}/supplement-docs?${q.toString()}`,
  );
}

export async function rejectPriorCandidate(
  projectId: string,
  candidateId: string,
  reason = "",
) {
  return postJson(`${base(projectId)}/inbox/${encodeURIComponent(candidateId)}/reject`, {
    reason,
  });
}

export { isOk };
