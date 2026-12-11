# 架构落地 · 优化步骤 — 先验 Agent 渠道/分类 × 爬虫结合方案

**登记日**：2026-11-03  
**状态**：**R0–R4 已编码落地（2026-11-03）** · Resolve/raw_http/预览官网闸/跨渠去重/bm25 · index/FE 展示 channel·resolved·fetch_mode  
**意图真源**：[`架构落地-锁定-系统先验知识与规则升格最强策略.md`](./架构落地-锁定-系统先验知识与规则升格最强策略.md) §7.1–§7.3  
**工程真源**：`07-工程实现/后端-api/.../prior_agent_search.py` · `prior_inbox.py` · `prior_library.py` · `07-工程实现/爬虫/arw_crawler/`  
**绝对门禁**：本方案结论全部来自 **全量代码识别 + 本机真抓探针 + 公开文档交叉**；禁止抽检业务候选、禁止「随机 URL」当策略依据。

---

## 0. 结论先读（客观裁定）

| # | 裁定 | 依据摘要 |
|---|------|----------|
| **C1** | **必须新增「渠道感知 Resolve 层」**，夹在 Agent 候选与爬虫之间；**禁止**把渠道/三档逻辑写进 Crawl4AI 内核 | Agent 已全量写死四渠道+三档；爬虫合同只认 URL→Markdown；职责分裂才不破坏 §7.1 / 落地方案非目标 |
| **C2** | **GitHub/Gitee 主路径禁止以仓页 `html_url` 当抓取目标**；须先解析到 **raw / Contents API README / blob raw** | 本机探针：仓页 Playwright 45s 超时失败；同仓 `raw.githubusercontent.com/.../README.md` HTTP 2.1s / 爬虫 4.0s 成功拿纯 Markdown |
| **C3** | **官网渠道**继续「人 confirm 后浏览器抓」；爬虫侧用 **BM25(user_query=search_keyword) + 等待渲染**，不做全站爬 | §7.1.6 + Crawl4AI 官方 Markdown/BM25 文档；金蝶类入口为 SPA/跳转壳，裸 GET 已证失败 |
| **C4** | **OpenAPI 渠道**优先解析规范文件（`openapi.yaml`/`swagger.json`）或 README 中的规范链；失败再浏览器 | Agent `_openapi_search` 产出的仍是 GitHub `html_url`；与 C2 同构缺口 |
| **C5** | **分类归档**继续以 `kind→folder` 为主表，**补齐 channel/tier/resolved_url/fetch_mode 进 library_index**；不得靠爬虫猜文件夹 | `prior_inbox.approve` 与 FE `folderForCandidate` 已映射；`PriorFetchUrlBody` 现有 tier/kind **无 channel** |
| **C6** | 最佳策略名：**Resolve-then-Fetch（按渠道定抓取合同）**，不是「爬虫内嵌 Agent」 | 见 §3；对齐业界对 GitHub 的 native raw routing 实践（公开 issue/官方 Contents API） |

**一句话**：Agent 负责「在哪搜、算哪类」；Resolve 负责「这条候选该抓哪份真文件」；爬虫负责「把已解析 URL 变成可读 Markdown」；归档负责「按 kind/tier 落哪」。

---

## 1. 印证依据（全量 · 可复核）

### 1.1 Agent 现状全量识别（`prior_agent_search.py` · 非抽样）

| 能力块 | 事实 |
|--------|------|
| 渠道集合 | 硬编码跑齐：`github` → `gitee` → `official` → `openapi`；论坛默认不跑（`include_forum_aux` 仅记 skipped） |
| 搜索产出 URL | GitHub/Gitee：**仓库 `html_url`**；OpenAPI：仍是 GitHub **仓库 `html_url`**；官网：`sources.base_url` 或 hint 如 `https://open.kingdee.com/` |
| 分类 | `classify_candidate` 全量规则：exploit→noise；official/openapi→core；白名单 org→core/secondary；个人仓 github/gitee→aux 不可批 |
| 官网闸 | 探测 → `official_pending=True`；`confirm_official` 写 `sources.json` 并翻可批 |
| org 白名单 | `_KNOWN_OFFICIAL_ORGS` ∪ `sources` 中 github/gitee 的 `org` |
| 旗 | `ARW_PRIOR_*` + `search_fixture_mode`；fixture 含 noise/RCE 用例 |

### 1.2 Inbox / 归档现状（`prior_inbox.py` · `prior_paths.py` · FE）

| 项 | 事实 |
|----|------|
| 默认可批 | `approvable ∧ ¬noise ∧ ¬official_pending`；排序 core→secondary→aux |
| approve 抓取 | 有 URL → `prior_library.fetch_url(..., folder, tier, kind, search_keyword)`；**不传 channel** |
| folder 映射 | `api_doc|sdk → 开放API`；`domain_model → 对象模型`；其它 → 笔记（后端与 FE 一致） |
| 默认夹 | `开放API` / `对象模型` / `笔记` / `_assets` |
| fetch 失败 | 人已批则可落 **摘要 md**（防卡死）；属降级，不是精准正文 |

### 1.3 爬虫现状全量识别（`arw_crawler`）

| 项 | 事实 |
|----|------|
| 入口 | `fetch_markdown(url)` · `get_status` / `start_service`（热身） |
| 能力 | Crawl4AI + Playwright；`fit_markdown` 优先；`shell_detect` 拒壳/过短 |
| **不读** | `channel` / `tier` / `kind` / `sources` / `search_keyword` |
| 对接 | `prior_library._crawl_fetch_markdown(url)` **仅传 url+timeout** |
| 探活 UX | FE `ensureCrawlerReady` 在真搜/预览前；与渠道分类无关 |

### 1.4 项目意图合同（锁定 §7.1–§7.3 · 摘录对齐）

- 四渠道写死；空 `sources` ≡ 仍走默认四渠道。  
- 三档硬约束；noise 不进默认可批。  
- 官网须人确认后才可稳定抓。  
- URL → 识别 → 拉取 → 转 MD 归档；失败 `fetch_failed`。  
- **「强制分类抓取」** = Agent 分档 + 人批；**不是**爬虫自己分类。

### 1.5 本机真抓探针（2026-11-03 · 渠道 URL **形态全表**对照，非业务候选抽检）

对照对象固定为公开规范仓（与金蝶业务无关），用于验证 **Agent 当前产出的 URL 形态** vs **可精准正文形态**：

| case | URL 形态 | 结果 | 耗时 |
|------|----------|------|------|
| `github_raw_readme` | `raw.githubusercontent.com/.../README.md` | HTTP **200** · `text/plain` · **5875 B** · 正文以 `# The OpenAPI Specification` 开头 | **2097 ms** |
| `github_api_readme` | `api.github.com/repos/.../readme` | HTTP **200** · JSON（含 `download_url` / base64） | **14692 ms** |
| `github_repo_html` | `github.com/OAI/OpenAPI-Specification`（≡ Agent `html_url` 形态） | 爬虫 **`ok=false` · `crawl_failed`**（Playwright `Page.goto` **45s 超时**） | **46469 ms** |
| `github_raw_via_crawler` | 同上 raw URL 走现网爬虫 | 爬虫 **`ok=true` · chars=5879** | **4010 ms** |

**探针客观结论**：在现网爬虫能力下，**Agent 默认给出的 GitHub 仓页 URL 不能作为精准抓取入口**；**同一文档的 raw 入口可稳定成功**。因此结合缺口不在「缺爬虫」，而在「缺渠道 Resolve」。

### 1.6 联网交叉（能力边界 · 非营销摘抄）

| 来源 | 采纳点 |
|------|--------|
| [Crawl4AI Markdown Generation](https://docs.crawl4ai.com/core/markdown-generation/) | `fit_markdown` + `PruningContentFilterLXML`；有 query 时用 **BM25ContentFilter(user_query=...)** |
| [Crawl4AI Content Selection](https://docs.crawl4ai.com/core/content-selection/) | `target_elements` 可收窄正文；官网门户适用 |
| [GitHub Contents / README API](https://docs.github.com/en/rest/repos/contents) | `GET /repos/{owner}/{repo}/readme` → `download_url`（raw）；避免 SPA |
| 业界 scrape 实践（web-researcher-mcp #395 等） | 对 GitHub **必须 native raw/API routing**，通用 HTML 刮仓页会丢正文、吃 chrome |

### 1.7 实盘 sources 现状

`工作区-workspace/项目组/金蝶云星空/先验资料数据/meta/sources.json`：**项目侧**已登记 `official_orgs` / `portal_root_paths` / official `entries`（平台无内置厂商种子）。  
**新项目 / 空 `sources`**：合同上仍走默认四渠道（§7.1.1）；官网 host 升格靠 PriorDesk `confirm_official`（人确认写入），**不要求手改 JSON**。新建页自动种 sources **延期**。

---

## 2. 缺口矩阵（结合前 vs 意图 · 全量）

| ID | 意图要求 | 现状 | 缺口等级 |
|----|----------|------|----------|
| G-01 | §7.1.4「强制分类**抓取**」→ 抓到的是**档位对应真文档** | 抓的是候选 `url` 原文；GitHub 常为仓壳页 | **P0** |
| G-02 | 渠道指定明确 | 搜有 channel；**fetch/爬虫无 channel** | **P0** |
| G-03 | 数据清晰（正文可读、可溯源） | 有 `source_url`；无 `resolved_url` / `fetch_mode` | **P0** |
| G-04 | 分类归档明确 | kind→folder 已有；index 缺 channel 字段贯通 | **P1** |
| G-05 | 官网未确认禁抓 | approve + Resolve `official_pending` + FE 预览跳过抓取 | **已补齐（2026-11-03）** |
| G-06 | OpenAPI 真规范文件 | 搜到仓 ≠ 抓到 yaml/json | **P0** |
| G-07 | 爬虫热身 | status/start 已落地 | 满足 · 非本刀焦点 |
| G-08 | 不把分类写进爬虫内核 | 现状符合；方案必须保持 | 红线 |

---

## 3. 最佳策略：Resolve-then-Fetch

### 3.1 总览

```text
关键词确认
  → Agent 四渠道搜 + classify（已有 · 不动三档矩阵）
  → inbox（channel, tier, kind, url, official_pending, search_keyword）
  → 人：confirm_official / 勾选
  → 【新增】prior_fetch_plan.resolve(candidate | fetch-url body)
        ├─ 校验闸：noise / official_pending / sources host / http(s)
        ├─ 按 channel 生成 FetchPlan（见 §4）
        └─ 产出 resolved_urls[] + fetch_mode + folder + meta
  → 按 FetchPlan 执行：
        ├─ mode=raw_http     → 轻量 GET 文本（无需浏览器）
        ├─ mode=api_json     → GitHub/Gitee Contents API → 取 download_url/正文
        └─ mode=browser_md   → arw_crawler（可带 profile：prune | bm25 | wait）
  → shell/合同校验 → preview 或 library 归档（folder + index 元数据）
```

**定死**：爬虫 **仍然不认识渠道**；它只执行 `browser_md` 剖面。渠道智慧全部在 Resolve。

### 3.2 为何是最佳（对照否决项）

| 备选 | 否决理由 |
|------|----------|
| A. 爬虫内 `if channel==github` | 破坏爬虫单一合同；与落地方案「非搜索引擎」冲突；难测 |
| B. Agent 搜阶段直接改写为 raw URL | 搜结果应保留人眼可点的 `html_url`；raw 是抓取解析产物 |
| C. 一律浏览器硬刮 | 探针证明仓页超时失败且慢；浪费热身浏览器 |
| D. 维持现状只热身爬虫 | **不达**「渠道指定明确 / 数据清晰 / 精准获取」 |

---

## 4. 渠道抓取合同（全量四渠道 + 论坛）

> 每条合同：**输入形态 → Resolve 规则 → 抓取模式 → 成功数据定义 → 失败语义 → 归档**。

### 4.1 `channel=github`

| 项 | 合同 |
|----|------|
| Agent 输入 | `https://github.com/{owner}/{repo}` 或 `/blob/{ref}/{path}` |
| Resolve | ① blob → `raw.githubusercontent.com/{owner}/{repo}/{ref}/{path}`；② 仓根 → `GET /repos/{o}/{r}/readme` → `download_url`；③ 可选二次：仓库树中命中 `**/openapi*.{yaml,yml,json}`（仅当 kind=api_doc 或 channel 来自 openapi 交叉） |
| fetch_mode | 优先 `raw_http`；API 解析用 `api_json`；仅当 raw/API 皆失败才 `browser_md` 打 blob 页（最后手段） |
| 成功数据 | Markdown/纯文本；`chars≥80`；无 HTML doctype；保留标题 |
| 失败 | `resolve_failed` / `fetch_failed` / `shell_rejected`；**禁止**把仓页导航 chrome 当成功 |
| 归档 | `kind=api_doc|sdk`→`开放API`；`domain_model`→`对象模型`；index 记 `channel=github` |

### 4.2 `channel=gitee`

| 项 | 合同 |
|----|------|
| Agent 输入 | `https://gitee.com/{owner}/{repo}` 等 |
| Resolve | 对齐 GitHub：优先 raw / 仓库 README API（Gitee v5 contents）；仓页 HTML **非**首选 |
| fetch_mode | 同 github |
| 成功/失败/归档 | 同 github；`channel=gitee` |

### 4.3 `channel=official`

| 项 | 合同 |
|----|------|
| Agent 输入 | `base_url` / 探测 hint |
| 前置闸 | `official_pending` 必须 false（人已 `confirm_official`）；sources 有 host 时 fetch host 须匹配 |
| Resolve | 不改写域；可选：若 sources 带 `docs_path` 则拼深链（schema 扩展见 §6） |
| fetch_mode | **必须** `browser_md`；profile=`bm25`（`user_query=search_keyword`）+ 合理 `page_timeout`；可配 `wait_for`/`target_elements`（项目 sources 可选） |
| 成功数据 | 可读中文/接口章节 Markdown；过壳检 |
| 失败 | 壳/超时 → `fetch_failed`；人批时允许摘要降级（现逻辑保留） |
| 归档 | 默认 `开放API`（kind=api_doc）；对象模型页若 kind=domain_model → `对象模型` |

### 4.4 `channel=openapi`

| 项 | 合同 |
|----|------|
| Agent 输入 | 现多为 GitHub 仓 `html_url`（全量代码事实） |
| Resolve | ① 走 github Resolve 拿 README；② **额外**在默认分支树/README 链接中解析 `openapi.yaml` / `swagger.json`；③ 命中则 **优先抓规范文件**（文本），README 作 secondary 附件可选（本刀默认：规范优先单文件） |
| fetch_mode | 规范文件 → `raw_http`；仅门户站 → `browser_md` |
| 成功数据 | 可识别 OpenAPI/Swagger 结构或清晰接口 Markdown；不得空壳 |
| 归档 | folder=`开放API`；`kind=api_doc`；`tier=core`（与 classify 强制一致） |

### 4.5 `channel=forum` / noise（非默认）

| 项 | 合同 |
|----|------|
| 抓取 | **默认不自动 browser 抓全文**；若人显式批准 aux，可 `browser_md`+强 BM25，仍 folder=`笔记` |
| 红线 | noise **禁止** approve；论坛不得默认可批 |

---

## 5. 分类 × 归档矩阵（钉死）

| tier | kind | 默认可批 | 默认 folder | P1 source_ref |
|------|------|----------|-------------|---------------|
| core | api_doc | 是（须人批） | 开放API | 允许 |
| core | domain_model | 是 | 对象模型 | 允许 |
| secondary | sdk / api_doc | 是 | 开放API | 允许 |
| aux | * | 否（可显式批） | 按 kind；缺省笔记 | **禁止**作主权威 |
| * | noise | 否 | — | 禁止 |

**index 必写字段（结合后）**：

```text
channel, tier, kind, search_keyword,
source_url,          # Agent/人看到的原链（html_url）
resolved_url,        # 实际抓取 URL
fetch_mode,          # raw_http | api_json | browser_md
content_sha256, folder, preview_kind
```

---

## 6. 数据与 API 合同（设计态）

### 6.1 新增模块（建议路径 · 确认编码后）

`后端-api/app/features/projects/prior_fetch_plan.py`

```text
resolve_fetch_plan(
  *,
  url, channel, tier, kind, search_keyword,
  official_pending, prior_root
) -> FetchPlan
```

### 6.2 `PriorFetchUrlBody` / approve 扩展

| 字段 | 变更 |
|------|------|
| `channel` | **新增**可选；缺省时由 URL host 推断（github.com→github …），推断失败 → `browser_md` 兜底并记 `channel=unknown` |
| `tier`/`kind`/`search_keyword` | 保留 |
| 响应 | 增加 `resolved_url` / `fetch_mode` / `channel` |

### 6.3 爬虫剖面（`arw_crawler` 可选扩展 · 仍无渠道枚举）

```text
fetch_markdown(url, *, timeout_sec, profile="prune"|"bm25"|"wait", query=None)
```

- `prune`：现网 DefaultMarkdownGenerator+Pruning  
- `bm25`：官方 BM25ContentFilter(user_query=query)  
- `wait`：拉长 timeout / 可选 wait_for（官网）  

**禁止** profile 名出现 `github|official` 等渠道词。

### 6.4 `sources.json` 可选增强（兼容空 `{}`）

在 §7.1.5 上可增（非破坏）：

```json
{
  "docs_path": "/docs/api",
  "css_content": "article.main, .doc-content",
  "wait_for": "css:.doc-content"
}
```

空 entries 行为不变。

---

## 7. 端到端抓取思路（人眼路径）

```text
1. 人确认关键词 → Agent 四渠道搜 → inbox（带 channel/tier/kind）
2. 官网 pending → 人点确认 → sources 写入
3. 人点预览 / 批准：
     a. ensureCrawlerReady（仅当计划含 browser_md）
     b. Resolve → FetchPlan
     c. 执行抓取 → Markdown
     d. 预览展示 body_excerpt；批准则写入 folder + index 全字段
4. 库内：按开放API/对象模型/笔记浏览；P1 只用 core/secondary
```

**数据清晰检查清单（验收必勾）**：

- [x] 每条入库文档能回答：来自哪渠道、哪一档、原链、实抓链、用何模式抓到（index + FE Chip）  
- [x] GitHub/Gitee 成功正文 **不是**站点 chrome（主路径 raw_http）  
- [x] OpenAPI 优先规范文件或等价接口正文（Resolve）  
- [x] 官网未经确认 **零** browser 抓取（Resolve + FE）  
- [x] noise / aux 默认不进权威集（classify + inbox + approve）

---

## 8. 实施切片（确认编码后才动码）

| 刀 | 内容 | 验收 |
|----|------|------|
| **R0** | 本文确认 | 用户「确认结合方案，可以编码」 |
| **R1** | `prior_fetch_plan` + 单测：四渠道 URL 形态全表 Resolve（固定公开 URL，禁业务抽检） | Resolve 单测全绿 |
| **R2** | `fetch_url` / approve / preview 走 FetchPlan；响应带 resolved 字段 | library/oneshot/HP 不回退 |
| **R3** | 爬虫 `profile=bm25|wait`（可选） | official 探针可读；仓页不再作为 github 主路径 |
| **R4** | index/FE 展示 channel·resolved | **已落地**：库列表/预览 Chip · 原链/实抓 · 落地方案 §6.1 |

**红线**：不改 classify 三档已绿矩阵；不改 reverse/map；默认旗 off；空 sources 仍可搜。

---

## 9. 验收用例 ID（设计登记）

| ID | 断言 |
|----|------|
| CF-GH-01 | 仓根 `html_url` → Resolve 到 raw/API README → 抓取 ok |
| CF-GH-02 | 直抓仓根 html（旧路径）**不得**作为唯一策略；回归可保留负例 |
| CF-GT-01 | Gitee 仓根同构 Resolve |
| CF-OF-01 | `official_pending=true` → Resolve/Fetch 拒绝 |
| CF-OF-02 | 已确认 official → browser_md(+bm25) |
| CF-OA-01 | openapi 渠道优先规范文件或 README 真正文 |
| CF-AR-01 | kind→folder 与 channel/tier 写入 index |
| CF-NZ-01 | noise 仍禁止 approve |

---

## 10. 文档联动

| 文档 | 动作 |
|------|------|
| 本文件 | **结合方案真源** |
| `07-工程实现/爬虫/README.md` | 增加「与 Agent 结合：Resolve-then-Fetch；爬虫不认渠道」指针 |
| `爬虫/落地方案.md` | 编码阶段增补 profile 节（R0 后） |
| 锁定策略 §7.1 | **不改合同**；本方案是落地解释与工程拆分 |

---

## 11. 开修口令

**已执行**：用户确认落地后完成 R1–R4 编码。后续改动须保持：爬虫无渠道枚举；空 sources 可搜；三档 classify 不回退。
