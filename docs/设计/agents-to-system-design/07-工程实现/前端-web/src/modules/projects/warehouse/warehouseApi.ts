/**
 * 资料仓库 · 只读 API 客户端（新通道）。
 *
 * 作用：调用 /warehouse/*；不碰 priorApi、不触发入库/爬取。
 * 上游：PriorHubPanel / PriorLibraryPanel / SideDocsPanel / WarehouseDownloadFab。
 * 下游：后端 app.features.warehouse。
 */
import { getActorId, getJson, postJson, type Envelope } from "../../../platform/apiClient";

export type WarehousePriorDocMeta = {
  id: string;
  name: string;
  folder?: string;
  source_url?: string | null;
  resolved_url?: string | null;
  channel?: string | null;
  fetch_mode?: string | null;
  mime?: string;
  bytes?: number;
  tier?: string | null;
  kind?: string | null;
  rel_path?: string | null;
  approved?: boolean;
  preview_kind?: string | null;
  github?: { owner?: string; repo?: string; default_branch?: string; commit_sha?: string } | null;
};

export type WarehousePriorLibraryCatalog = {
  channel: string;
  mode: string;
  enabled: boolean;
  reason?: string | null;
  folders: Array<{ id: string; name: string; system?: boolean }>; // system 夹（如 _assets）仓面不进 Tab，与资料台一致
  docs: WarehousePriorDocMeta[];
  doc_count: number;
  schema?: string;
};

export type WarehousePriorDocPayload = {
  channel: string;
  mode: string;
  enabled: boolean;
  reason?: string | null;
  doc: WarehousePriorDocMeta | null;
  body: string;
};

export type WarehouseSideDocItem = {
  name: string;
  /** file=文件 · dir=文件夹 */
  kind?: "file" | "dir";
  /** 相对旁路根的路径（含文件夹） */
  rel?: string;
  bytes?: number;
  child_count?: number;
  previewable?: boolean;
  suffix?: string;
};

export type WarehouseSideDocsCatalog = {
  channel: string;
  mode: string;
  enabled: boolean;
  dir?: string;
  /** 当前所在相对路径（空=根） */
  rel?: string;
  items: WarehouseSideDocItem[];
  item_count: number;
};

export type WarehouseSideDocContent = {
  channel: string;
  mode: string;
  enabled: boolean;
  name: string;
  previewable: boolean;
  body: string;
  detail?: string;
  bytes?: number;
};

function base(projectId: string): string {
  return `/api/v1/projects/${projectId}/warehouse`;
}

/** 网络材料（library 已入库）目录。 */
export async function fetchWarehousePriorLibrary(
  projectId: string,
): Promise<Envelope<WarehousePriorLibraryCatalog>> {
  return getJson<WarehousePriorLibraryCatalog>(`${base(projectId)}/prior-library`);
}

/** 网络材料单文档正文。 */
export async function fetchWarehousePriorDoc(
  projectId: string,
  docId: string,
): Promise<Envelope<WarehousePriorDocPayload>> {
  return getJson<WarehousePriorDocPayload>(
    `${base(projectId)}/prior-library/docs/${encodeURIComponent(docId)}`,
  );
}

/** 规则文档目录（可选 rel 进入子文件夹）。 */
export async function fetchWarehouseRuleDocs(
  projectId: string,
  rel?: string,
): Promise<Envelope<WarehouseSideDocsCatalog>> {
  const q = new URLSearchParams();
  if (rel) q.set("rel", rel);
  const suffix = q.toString() ? `?${q}` : "";
  return getJson<WarehouseSideDocsCatalog>(`${base(projectId)}/rule-docs${suffix}`);
}

/** 规则文档正文（name 可为相对路径）。 */
export async function fetchWarehouseRuleDocContent(
  projectId: string,
  name: string,
): Promise<Envelope<WarehouseSideDocContent>> {
  const q = new URLSearchParams({ name });
  return getJson<WarehouseSideDocContent>(`${base(projectId)}/rule-docs/content?${q}`);
}

/** 补充资料目录（可选 rel 进入子文件夹）。 */
export async function fetchWarehouseSupplementDocs(
  projectId: string,
  rel?: string,
): Promise<Envelope<WarehouseSideDocsCatalog>> {
  const q = new URLSearchParams();
  if (rel) q.set("rel", rel);
  const suffix = q.toString() ? `?${q}` : "";
  return getJson<WarehouseSideDocsCatalog>(`${base(projectId)}/supplement-docs${suffix}`);
}

/** 补充资料正文（name 可为相对路径）。 */
export async function fetchWarehouseSupplementDocContent(
  projectId: string,
  name: string,
): Promise<Envelope<WarehouseSideDocContent>> {
  const q = new URLSearchParams({ name });
  return getJson<WarehouseSideDocContent>(`${base(projectId)}/supplement-docs/content?${q}`);
}

/** GitHub 树点文件读内容（只读）。 */
export async function fetchWarehouseGithubFile(
  projectId: string,
  body: { owner: string; repo: string; path: string; ref?: string },
): Promise<Envelope<Record<string, unknown>>> {
  return postJson(`${base(projectId)}/github/file`, body);
}

export type WarehouseSqlMaterialMeta = {
  id: string;
  name: string;
  kind: string;
  summary: string;
  ceiling: string;
  present: boolean;
  stats?: Record<string, number>;
  bytes?: number;
  source?: string;
};

export type WarehouseSqlRecognitionCatalog = {
  channel: string;
  mode: string;
  ceiling: string;
  materials: WarehouseSqlMaterialMeta[];
  material_count: number;
};

export type WarehouseSqlMaterialPayload = {
  channel: string;
  mode: string;
  material_id: string;
  name: string;
  kind: string;
  previewable: boolean;
  present: boolean;
  body: string;
  detail?: string;
  stats?: Record<string, number>;
  bytes?: number;
};

/** SQL识库：默认两份素材清单。 */
export async function fetchWarehouseSqlRecognition(
  projectId: string,
): Promise<Envelope<WarehouseSqlRecognitionCatalog>> {
  return getJson<WarehouseSqlRecognitionCatalog>(`${base(projectId)}/sql-recognition`);
}

/** SQL识库：单份素材正文。 */
export async function fetchWarehouseSqlMaterial(
  projectId: string,
  materialId: string,
): Promise<Envelope<WarehouseSqlMaterialPayload>> {
  return getJson<WarehouseSqlMaterialPayload>(
    `${base(projectId)}/sql-recognition/materials/${encodeURIComponent(materialId)}`,
  );
}

export type WarehouseSqlSchemaCatalog = {
  channel: string;
  mode: string;
  dir: string;
  path?: string;
  empty: boolean;
  items: Array<{ name: string; bytes?: number; previewable?: boolean }>;
  item_count: number;
  ceiling?: string;
};

export type WarehouseSqlSchemaFile = {
  channel: string;
  mode: string;
  name: string;
  previewable: boolean;
  body: string;
  detail?: string;
  bytes?: number;
};

export type WarehouseSqlSchemaExportResult = {
  channel: string;
  mode: string;
  ok: boolean;
  dir: string;
  path?: string;
  table_count?: number;
  column_count?: number;
  constraint_row_count?: number;
  exported_at?: string;
};

export type WarehouseSopPrecheckLeafMeta = {
  id: string;
  parent_id?: string | null;
  module_id?: string | null;
  module_name?: string;
  module_path?: string;
  name: string;
  path?: string;
  status?: string;
  lifecycle?: string;
  sop_grade: string;
  form_id?: string;
  has_structure?: boolean;
  structure_bytes?: number;
  updated_at?: string;
  source?: string;
};

export type WarehouseSopPrecheckModuleMeta = {
  id: string;
  name: string;
  path?: string;
  leaf_total: number;
  sop_ready?: number;
  blocked?: number;
  rea_reachable?: number;
  source?: string;
  level?: string;
};

export type WarehouseSopPrecheckCatalog = {
  channel: string;
  mode: string;
  ceiling: string;
  empty?: boolean;
  mapping?: Record<string, string>;
  summary?: Record<string, unknown>;
  materials: WarehouseSqlMaterialMeta[];
  material_count: number;
  shells?: WarehouseSqlMaterialMeta[];
  modules?: WarehouseSopPrecheckModuleMeta[];
  module_count?: number;
  module_total?: number;
  leaves?: WarehouseSopPrecheckLeafMeta[];
  leaf_count?: number;
  leaf_total?: number;
};

export type WarehouseSopPrecheckModulePage = {
  channel: string;
  mode: string;
  mapping?: Record<string, string>;
  filter?: Record<string, unknown>;
  module_total: number;
  module_count: number;
  modules: WarehouseSopPrecheckModuleMeta[];
  page_size?: number;
  offset?: number;
  has_more?: boolean;
  empty: boolean;
};

export type WarehouseSopPrecheckLeafPage = {
  channel: string;
  mode: string;
  mapping?: Record<string, string>;
  filter?: Record<string, unknown>;
  leaf_total: number;
  leaf_count: number;
  leaves: WarehouseSopPrecheckLeafMeta[];
  page_size?: number;
  offset?: number;
  has_more?: boolean;
  empty: boolean;
};

export type WarehouseSopPrecheckLeafPayload = {
  channel: string;
  mode: string;
  kind?: string;
  leaf_id: string;
  name: string;
  path?: string;
  sop_grade: string;
  form_id?: string;
  present: boolean;
  previewable: boolean;
  body: string;
  detail?: string | null;
  bytes?: number;
  source?: string;
  mapping?: Record<string, string>;
};

/** SOP功能预核：总览（映射 + 汇总壳 + 叶列表首页）。 */
export async function fetchWarehouseSopPrecheck(
  projectId: string,
): Promise<Envelope<WarehouseSopPrecheckCatalog>> {
  return getJson<WarehouseSopPrecheckCatalog>(`${base(projectId)}/sop-precheck`);
}

/** SOP功能预核：模块分页（二级第 1 级）。 */
export async function fetchWarehouseSopPrecheckModules(
  projectId: string,
  opts?: { grade?: string; q?: string; limit?: number; offset?: number },
): Promise<Envelope<WarehouseSopPrecheckModulePage>> {
  const q = new URLSearchParams();
  if (opts?.grade) q.set("grade", opts.grade);
  if (opts?.q) q.set("q", opts.q);
  if (opts?.limit != null) q.set("limit", String(opts.limit));
  if (opts?.offset != null) q.set("offset", String(opts.offset));
  const qs = q.toString();
  return getJson<WarehouseSopPrecheckModulePage>(
    `${base(projectId)}/sop-precheck/modules${qs ? `?${qs}` : ""}`,
  );
}

/** SOP功能预核：功能叶分页（二级第 2 级 · 建议 module_id）。 */
export async function fetchWarehouseSopPrecheckLeaves(
  projectId: string,
  opts?: {
    grade?: string;
    q?: string;
    module_id?: string;
    limit?: number;
    offset?: number;
  },
): Promise<Envelope<WarehouseSopPrecheckLeafPage>> {
  const q = new URLSearchParams();
  if (opts?.grade) q.set("grade", opts.grade);
  if (opts?.q) q.set("q", opts.q);
  if (opts?.module_id) q.set("module_id", opts.module_id);
  if (opts?.limit != null) q.set("limit", String(opts.limit));
  if (opts?.offset != null) q.set("offset", String(opts.offset));
  const qs = q.toString();
  return getJson<WarehouseSopPrecheckLeafPage>(
    `${base(projectId)}/sop-precheck/leaves${qs ? `?${qs}` : ""}`,
  );
}

/** SOP功能预核：单叶 structure_json。 */
export async function fetchWarehouseSopPrecheckLeaf(
  projectId: string,
  leafId: string,
): Promise<Envelope<WarehouseSopPrecheckLeafPayload>> {
  return getJson<WarehouseSopPrecheckLeafPayload>(
    `${base(projectId)}/sop-precheck/leaves/${encodeURIComponent(leafId)}`,
  );
}

/** SOP功能预核：汇总壳正文（兼容）。 */
export async function fetchWarehouseSopPrecheckMaterial(
  projectId: string,
  materialId: string,
): Promise<Envelope<WarehouseSqlMaterialPayload>> {
  return getJson<WarehouseSqlMaterialPayload>(
    `${base(projectId)}/sop-precheck/materials/${encodeURIComponent(materialId)}`,
  );
}

/** 完整sql结构：目录清单。 */
export async function fetchWarehouseSqlSchema(
  projectId: string,
): Promise<Envelope<WarehouseSqlSchemaCatalog>> {
  return getJson<WarehouseSqlSchemaCatalog>(`${base(projectId)}/sql-schema`);
}

/** 完整sql结构：读文件。 */
export async function fetchWarehouseSqlSchemaFile(
  projectId: string,
  name: string,
): Promise<Envelope<WarehouseSqlSchemaFile>> {
  const q = new URLSearchParams({ name });
  return getJson<WarehouseSqlSchemaFile>(`${base(projectId)}/sql-schema/content?${q}`);
}

/** 独立能力：导出全库表结构（无行数据）。 */
export async function exportWarehouseSqlSchema(
  projectId: string,
): Promise<Envelope<WarehouseSqlSchemaExportResult>> {
  return postJson(`${base(projectId)}/sql-schema/export`, {});
}

export type WarehouseBundleStatus = {
  channel: string;
  mode: string;
  has_content: boolean;
  file_count: number;
  bytes_est: number;
  sections: Array<{ name: string; file_count: number }>;
};

/** 独立可复用：整仓是否有可打包资料（空仓置灰）。 */
export async function fetchWarehouseBundleStatus(
  projectId: string,
): Promise<Envelope<WarehouseBundleStatus>> {
  return getJson<WarehouseBundleStatus>(`${base(projectId)}/bundle/status`);
}

/**
 * 独立可复用：下载整仓 zip（blob）。
 * 空仓或业务失败时抛 Error（不返回空包）。
 */
export async function downloadWarehouseBundle(
  projectId: string,
): Promise<{ blob: Blob; filename: string }> {
  const res = await fetch(`${base(projectId)}/bundle/download`, {
    headers: { "X-Actor-Id": getActorId() },
  });
  const cd = res.headers.get("Content-Disposition") || "";
  const m = /filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i.exec(cd);
  const rawName = decodeURIComponent((m?.[1] || m?.[2] || "").trim());
  const filename = rawName || `warehouse-bundle-${projectId}.zip`;

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const j = (await res.json()) as { message?: string; code?: string };
      detail = j.message || j.code || detail;
    } catch {
      /* 非 JSON */
    }
    throw new Error(detail);
  }
  const blob = await res.blob();
  return { blob, filename };
}
