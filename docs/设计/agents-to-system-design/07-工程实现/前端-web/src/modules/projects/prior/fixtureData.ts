/**
 * 先验资料台 · 界面阶段假数据（S0b-UI）。
 * 作用：不接真搜索/真落盘，仅驱动可点流程供人确认习惯。
 * 业务关联：架构落地-锁定-系统先验知识与规则升格最强策略.md §8.1 外到内。
 */

export type PriorStepId =
  | "inbox"
  | "approve"
  | "library"
  | "structure"
  | "dispatch"
  | "promote";

/**
 * 先验资料台主流程（进功能地图前）：仅到资料库确认。
 * 结构化 / 分发 / 升格属后续切片，不串在「保存资料，下一步」出口上。
 */
export const PRIOR_STEPS: { id: PriorStepId; label: string; hint: string }[] = [
  { id: "inbox", label: "① 查找资料", hint: "确认关键词 → Agent 四渠道搜（mock）" },
  { id: "approve", label: "② 预览勾选", hint: "预览 → 勾选 → 入库" },
  { id: "library", label: "③ 资料库", hint: "确认无误 → 进入功能地图" },
];

export type CandidateKind = "api_doc" | "domain_model" | "sdk" | "noise";

export type PriorCandidate = {
  id: string;
  title: string;
  url: string;
  domain: string;
  kind: CandidateKind;
  versionHint: string;
  summary: string;
  /** live inbox：是否默认可批；fixture 可省略。 */
  approvable?: boolean;
  /** §7.1.6 官网探测待人 confirmOfficial。 */
  officialPending?: boolean;
  /** live：core|secondary|aux。 */
  tier?: string;
  /** live：github|gitee|official|openapi|forum。 */
  channel?: string;
  /** live：manual=人手加，搜索不冲掉。 */
  source?: string;
  /** inbox 状态：已入库显示缓存并默认勾选。 */
  inboxStatus?: "pending" | "approved" | "rejected";
  /** 已入库对应 library doc id（预览可回填）。 */
  docId?: string;
};

export type PriorDoc = {
  id: string;
  name: string;
  folder: string;
  sourceUrl?: string;
  /** Resolve 实抓链（raw/API 等）。 */
  resolvedUrl?: string;
  channel?: string;
  fetchMode?: string;
  tier?: string | null;
  /** 入库 kind：github_repo 等。 */
  kind?: string;
  relPath?: string;
  githubOwner?: string;
  githubRepo?: string;
  previewKind: "markdown" | "text" | "html" | "github_repo";
  body: string;
  contentSha256: string;
  approved: boolean;
};

/** 资料库 Tab 展示序（与查找步渠道 Tab 同款样式；藏 _assets；末两项为旁路虚拟夹）。 */
export const LIBRARY_CHIP_ORDER = [
  "官网",
  "OpenAPI",
  "GitHub",
  "Gitee",
  "社区",
  "辅助资料",
  "笔记",
  "规则文档",
  "补充资料",
] as const;

export const RULES_FOLDER_LABEL = "规则文档";
/** 项目根旁路夹 · 与「辅助资料」渠道夹不同。 */
export const SUPPLEMENT_FOLDER_LABEL = "补充资料";

export type PriorFolder = {
  id: string;
  name: string;
  system?: boolean;
};

export const INITIAL_CANDIDATES: PriorCandidate[] = [
  {
    id: "c1",
    title: "示例产品 · WebAPI 开放平台（示例）",
    url: "https://open.example.com/example/webapi",
    domain: "open.example.com",
    kind: "api_doc",
    versionHint: "示例·非现场版本",
    summary: "官方开放接口说明候选（mock）。含单据查询、保存等操作描述。",
  },
  {
    id: "c2",
    title: "业务员 / BD_OPERATOR 对象说明（示例）",
    url: "https://docs.example.local/bd-operator",
    domain: "docs.example.local",
    kind: "domain_model",
    versionHint: "v假",
    summary: "主数据对象字段与状态候选，供对照易混 FormId。",
  },
  {
    id: "c3",
    title: "官方 SDK 仓库 README（示例）",
    url: "https://github.com/example-org/product-sdk",
    domain: "github.com",
    kind: "sdk",
    versionHint: "tag 假",
    summary: "官方 org 仓库文档入口（mock）。",
  },
  {
    id: "c4",
    title: "某论坛转载帖（应默认不入库）",
    url: "https://bbs.example.net/thread/999",
    domain: "bbs.example.net",
    kind: "noise",
    versionHint: "未知",
    summary: "散帖噪声示例：默认可拒绝，勿当权威。",
  },
];

/** 与候选渠道 Tab 同名：界面分类 = library/ 子目录。 */
export const INITIAL_FOLDERS: PriorFolder[] = [
  { id: "f_official", name: "官网" },
  { id: "f_openapi", name: "OpenAPI" },
  { id: "f_github", name: "GitHub" },
  { id: "f_gitee", name: "Gitee" },
  { id: "f_forum", name: "社区" },
  { id: "f_aux", name: "辅助资料" },
  { id: "f_notes", name: "笔记" },
  { id: "f_assets", name: "_assets", system: true },
];

/** 入库夹 = 渠道 Tab 1:1；tier 不改夹（仅 channel=aux 进辅助资料）。 */
export function folderForChannel(
  channel?: string | null,
  _tier?: string | null,
): string {
  switch (String(channel || "").toLowerCase()) {
    case "github":
      return "GitHub";
    case "gitee":
      return "Gitee";
    case "official":
      return "官网";
    case "openapi":
      return "OpenAPI";
    case "forum":
      return "社区";
    case "aux":
      return "辅助资料";
    default:
      return "官网";
  }
}

/** 初始为空：资料库只展示用户入库的文档（正常流程）。 */
export const INITIAL_DOCS: PriorDoc[] = [];

export function kindLabel(k: CandidateKind): string {
  switch (k) {
    case "api_doc":
      return "接口文档";
    case "domain_model":
      return "对象模型";
    case "sdk":
      return "SDK/仓库";
    case "noise":
      return "噪声/散帖";
    default:
      return k;
  }
}

/** 四渠道展示名（与锁定 §7.1.1 对齐）。 */
export function channelLabel(ch?: string | null): string {
  switch (String(ch || "").toLowerCase()) {
    case "github":
      return "GitHub";
    case "gitee":
      return "Gitee";
    case "official":
      return "官网";
    case "openapi":
      return "OpenAPI";
    case "forum":
      return "社区";
    case "aux":
      return "辅助资料";
    default:
      return ch ? String(ch) : "未分渠";
  }
}

/**
 * 补全缺失 channel（旧 inbox / 官网待确认条目）。
 * 业务含义：列表 Tab 按渠道分布，禁止「未分渠」占位。
 */
export function inferCandidateChannel(c: {
  channel?: string | null;
  officialPending?: boolean;
  domain?: string | null;
  url?: string | null;
}): string {
  const ch = String(c.channel || "").trim().toLowerCase();
  if (ch && ch !== "unknown") return ch;
  if (c.officialPending) return "official";
  const host = String(c.domain || "")
    .toLowerCase()
    .replace(/^www\./, "");
  const url = String(c.url || "").toLowerCase();
  if (host.includes("github") || url.includes("github.com")) return "github";
  if (host.includes("gitee") || url.includes("gitee.com")) return "gitee";
  if (host.includes("openapi") || url.includes("openapi.")) return "openapi";
  if (host.includes("vip.") || host.includes("bbs") || url.includes("community")) return "forum";
  if (host || url.startsWith("http")) return "official";
  return "official";
}

/**
 * URL → 假文档正文（仅 fixture / 关旗）。
 * 门禁：liveSearch 预览禁止回退本函数正文（见 PriorDeskPage · HP-02）。
 */
export function mockFetchToDoc(c: PriorCandidate, folder: string): PriorDoc {
  const failed = c.kind === "noise" && c.domain.includes("bbs");
  if (failed) {
    return {
      id: `doc-${c.id}-fail`,
      name: `${c.title}.fetch_failed.txt`,
      folder,
      sourceUrl: c.url,
      previewKind: "text",
      contentSha256: `fixture-fail-${c.id}`,
      approved: false,
      body: `fetch_failed（演示）\n无法将散帖可靠转为文档。\nurl=${c.url}\n请拒绝或换官方源。`,
    };
  }
  return {
    id: `doc-${c.id}`,
    name: `${c.title.replace(/[\\/]/g, "_")}.md`,
    folder,
    sourceUrl: c.url,
    previewKind: "markdown",
    contentSha256: `fixture-sha-${c.id}`,
    approved: true,
    body: `# ${c.title}

- 来源 URL：${c.url}
- 域名：${c.domain}
- 分类：${kindLabel(c.kind)}
- 版本线索：${c.versionHint}

## 摘要

${c.summary}

## Agent 整理稿（mock）

1. 识别为「${kindLabel(c.kind)}」类资料  
2. 抽取关键操作/对象名线索，供后续对照 FormId  
3. **尚未入库**：请人预览后勾选，点「入库选中」才写入 \`先验资料数据/\`

### 示例片段

\`\`\`
# 演示段落
本段模拟 Agent 把游泳池（白名单渠道）原文整理成的可预览文档。
真阶段将替换为 URL 抓取 + 转文档结果。
\`\`\`

---
（此正文由界面阶段 **mock 转换**，非真实抓取。）
`,
  };
}
