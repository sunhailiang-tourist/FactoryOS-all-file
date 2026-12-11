# 架构落地 · 优化步骤 — 先验资料台 S0b-API / S0c（E1 · 库真写盘 · 一次可切）

**登记日**：2026-11-02  
**修订日**：2026-11-03（一步到位：对照 T8/T9 复测 + 代码实态 + 锁定 §7.1 全量补强，达可一次性实现）  
**状态**：**落地蓝图终稿 · 未改业务码**；UI 合同已锁（含关键词弹窗）；**切码仍待关键字「界面流程确认」**  
**切片**：锁定 §8.2 **E1** = **S0b-API** + **S0c**（本文一次钉死，可同 PR 或连续两提交，禁止半截）  
**真源**：[`架构落地-锁定-系统先验知识与规则升格最强策略.md`](./架构落地-锁定-系统先验知识与规则升格最强策略.md)  
**预飞**：[`架构落地-透视-先验落地前全量功能测试用例.md`](./架构落地-透视-先验落地前全量功能测试用例.md) · 脚本 `07-工程实现/后端-api/scripts/prior_preflight_full_regression.sh`  
**不破坏样板**：Web-REA T7（`web_orchestrate` + `artifacts["web_rea_error"]` · 默认 off）

---

## 0. 真实数据基线（禁臆造）

### 0.1 回归数字

| ID | 来源 | 数据 |
|----|------|------|
| T2/T3 | 2026-10-28 Web-REA 后 | 聚焦 **46** / 核心 **95** |
| T8 | 2026-11-02 §8.4 原样 | 聚焦 **46** / 核心 **96**（+scaffold 测） |
| T9a | 2026-11-03 预飞初跑 `…/arw_prior_preflight_20261103_run1/` | MUST 全绿：46 · 96 · path2 · web_rea5 · tsc；HITL6 · landed3 · live1；**同目录内** GWT 仍 2 红（历史债，见 T9b） |
| T9b | 2026-11-03 GWT 清债后另跑 `/tmp/arw_gwt_debt_fix.txt` | `test_full_regression_gwt_smart.py` → **8 passed**（只改测；**非** T9a 同一 tee） |
| 代码 | 同日核对 | `controller` **零** `/prior`；无 `prior_*.py`；`PriorDeskPage` 有关键词弹窗；fixture **无** `tier`；`create_project` **未**调 `ensure_project_scaffold` |

**裁定**：E1 必须旁路 + 默认 off；首次 prior 访问自建脚手架；字段预留 `tier`/关键词以承接 E2/E6；切码后 MUST 预飞不得回退。

### 0.2 本刀不破坏合同（写死）

| 禁区 | 合同 |
|------|------|
| `reverse_jobs` / R2 / R5 / CT / 相位名 | **零改** |
| 叶路径 `系统模块/…/R1…R5` | **零改** |
| `tables/*` 三硬表 | **本刀禁止写** |
| 关旗 | `ARW_PRIOR_ENABLED` 或 library 旗 off → **HTTP 200 + `enabled:false` + 零写盘**（对齐 web_rea skipped，**不用 404**） |
| 结构 | 代码落 `app/features/projects/prior_*.py`；**禁止**新建 `app/features/prior/` 顶层包 |

---

## 1. 功能规划总览（清晰边界）

```text
【已锁 UI · 不改交互骨架】
  ① 查找（关键词弹窗→mock/真搜）→ ② 勾选入库 → ③ 资料库 → 地图
  结构化/分发/升格不串出口

【本刀 E1 真执行】
  旗 + PriorWriter + 库 CRUD/预览 + upload + fetch-url
  + meta index/approvals/fetch_log/flags
  + 脚手架确保 + 关键词审计字段（扩展位）
  + 单测 + 预飞 MUST

【明确后置 · 本刀只留扩展位不实现】
  E2 批准状态机全集 · E3 三表 · E4 R1 消费 · E5 升格/CT · E6 Agent 真搜/三档抓取
```

---

## 2. 模块与文件布局（扩展性根基）

全部在**已有** `app/features/projects/` 下（仿 `web_rea_config` 旁路风格）：

| 文件 | 职责 |
|------|------|
| `prior_config.py` | 解析 `ARW_PRIOR_*` + 可选 `先验资料数据/meta/flags.json`；默认全 off |
| `prior_paths.py` | 解析项目→`system_label`→`prior_data_dir`；**ensure scaffold**（目录 + 首次 index 种子文件夹，见 §4.1） |
| `prior_writer.py` | 进程内锁单写者；写 library / index / approvals / fetch_log |
| `prior_library.py` | 纯领域：list/get/upload/mkdir/move/delete/fetch_url；无 FastAPI |
| `prior_schemas.py` | Pydantic 请求/响应（含 `tier` 可选、`search_keyword` 审计） |
| `controller.py` | **仅增加** `/prior/*` 路由委托；不改既有 27 路由语义 |

前端（E1-d，旗 on 才接线）：`PriorDeskPage` 库/上传/预览改打真 API；旗 off **整页保持 fixture**（含关键词弹窗 mock）。

---

## 3. 配置旗（一能力一旗 · 默认 off）

| 旗 | 默认 | E1 行为 |
|----|------|---------|
| `ARW_PRIOR_ENABLED` | off | off → 全部 prior 路由返回 `enabled:false`，零写盘 |
| `ARW_PRIOR_LIBRARY` | off | 与总开关：任一 off 则 library API 同上；**不影响** map/reverse |
| `ARW_PRIOR_AGENT_SEARCH` | off | E1 **忽略**（不实现搜） |
| `ARW_PRIOR_R1_CONSUME` / `ARW_PRIOR_CT_INJECT` | off | E1 禁止触碰 |

优先级：env 显式真/假 → 项目 `meta/flags.json` → 默认 false（对齐 `web_rea_config`）。

Kill switch：关 `ARW_PRIOR_ENABLED` 即回 T9a MUST 行为。

---

## 4. 落盘合同

### 4.1 目录（首次 prior API 必 ensure，不依赖 create_project）

```text
项目组/{system_label}/先验资料数据/
  library/
    _assets/                 # system；禁删
    开放API/ · 对象模型/ · 笔记/   # 与 fixture INITIAL_FOLDERS 对齐（见下）
    {folder}/…
  meta/
    library_index.json       # 真源索引
    approvals.jsonl          # 追加
    fetch_log.jsonl          # 追加
    flags.json               # 可选
    sources.json             # E1 可写空对象 {}；schema 见锁定 §7.1.5
  inbox/
    candidates.json          # E1 初始化 []；E6 再填
  tables/                    # E1 可 mkdir 空；禁止写内容
```

解析项目名：DB `projects.system_label` 优先，否则 `name`（与 PriorDesk 拉项目一致）。

**首次种子（增强 · 防旗 on 后空树）**：仅当 `library_index.json` **尚不存在**时写入默认 `folders`（对齐 fixture）：`开放API` · `对象模型` · `笔记` · `_assets(system=true)`，并 mkdir 对应目录。  
**已有 index**：只补缺目录（如缺 `_assets`），**禁止**覆盖用户已改的 folders/docs。

### 4.2 `library_index.json` 文档条目（机读 · E1 必写字段）

```json
{
  "schema": "arw.prior.library_index.v1",
  "folders": [
    {"id": "f_api", "name": "开放API", "system": false},
    {"id": "f_model", "name": "对象模型", "system": false},
    {"id": "f_notes", "name": "笔记", "system": false},
    {"id": "f_assets", "name": "_assets", "system": true}
  ],
  "docs": [{
    "id": "doc_…",
    "name": "….md",
    "folder": "笔记",
    "rel_path": "library/笔记/….md",
    "source_url": null,
    "preview_kind": "markdown",
    "mime": "text/markdown",
    "bytes": 0,
    "content_sha256": "…",
    "approved": true,
    "tier": null,
    "kind": null,
    "search_keyword": null,
    "created_at": "ISO-8601",
    "updated_at": "ISO-8601"
  }]
}
```

| 字段 | 规则 |
|------|------|
| `tier` | `core\|secondary\|aux\|null`；人工未选 → **null**，**禁止默认 core**（锁定 §7.1.4） |
| `preview_kind`（E1 MVP） | **仅** `markdown` \| `text` \| `html`（映射锁定的 markdown/text/html_iframe 子集）；`pdf_embed`/`openapi_viewer` **本刀不做** |
| `approved` | library 内恒 true；fetch 失败不得入 docs |
| `search_keyword` | 若本次写入来自「查找确认后的入库」，记录弹窗确认词；upload 可 null |

### 4.3 体积 / MIME（锁定 §7.3 数字写死）

| 类 | 上限 | 允许 MIME（白名单） |
|----|------|---------------------|
| 文本/MD/HTML | **2MB** | `text/plain`, `text/markdown`, `text/html` |
| 其它 | 拒 | — |
| PDF/Office | E1 **拒收**（10MB 合同留给后续适配器） | — |

超限 / 非白名单 → 4xx，不写半文件。

---

## 5. HTTP 合同（挂 `/api/v1/projects`）

统一信封：`json_ok` / `from_arw`。  
**鉴权（对齐现网 projects）**：所有 **写** 路由 `Depends(require_actor)`（upload / folders / PATCH / DELETE / fetch-url）；**读**路由（status / library / docs GET）可与 `get_map` 一样不强制 actor（前端仍可带 `X-Actor-Id`）。  
**关旗响应（所有下列路由）**：

```json
{ "enabled": false, "reason": "prior_disabled", "docs": [], "folders": [] }
```

HTTP **200**（或业务码 ARW_OK）；**禁止**写盘；**禁止**用 404 表示关旗。

| 方法 | 路径 | 行为 |
|------|------|------|
| GET | `/{pid}/prior/status` | enabled 旗解析结果 + 根路径是否已 scaffold |
| GET | `/{pid}/prior/library` | folders + docs（来自 index） |
| GET | `/{pid}/prior/docs/{doc_id}` | 元数据 + body 文本（path 安全：`rel_path` 必须在 `library/` 下，禁 `..`） |
| POST | `/{pid}/prior/upload` | multipart 文件 + folder + 可选 tier/kind；**人发起=批准写入**；写 file+index+approvals 一行 |
| POST | `/{pid}/prior/folders` | `{name}`；禁名 `_assets` |
| PATCH | `/{pid}/prior/docs/{doc_id}` | 改名 / 改 folder（拖拽） |
| DELETE | `/{pid}/prior/docs/{doc_id}` | 删文件+index；本刀无三表引用则无需 source_missing |
| DELETE | `/{pid}/prior/folders/{folder_id}` | 要求 `confirm_non_empty=true` 若非空；禁删 `_assets` |
| POST | `/{pid}/prior/fetch-url`（S0c） | `{url, folder, tier?}` → 拉取转 md/text；**超时 30s**；成功可 pending 预览或 `commit_approved=true` 写入；失败只 `fetch_log` + `fetch_failed`，**approved 永假** |

### 5.1 批准语义（消歧 · 防伤红线）

- **Upload / 人在资料台点的入库**：视为人已批准 → 可写 `library` + `approvals.jsonl`（action=`approve_upload` 或 `approve_ingest`）。  
- **Agent 路径（E6）**：禁止直接调 upload；必须先 inbox → 人批 → 再写 library（E2）。  
- **fetch-url**：默认返回 `{ok, fetch_failed?, preview?}`；**仅当**请求带 `commit_approved=true`（UI 勾选确认后）才写入 library；否则只记 fetch_log / 返回预览。

### 5.2 安全

- 所有写路径经 `PriorWriter` 锁。  
- `doc_id` / folder 名 strip 路径分隔符。  
- 读文件：resolve 后必须 `relative_to(library_root)` 成功。

---

## 6. 与 UI 字段对齐（fixture → API）

| fixture | API |
|---------|-----|
| PriorDoc | library docs 条目 + GET body |
| PriorFolder | folders；`system` ↔ `_assets` |
| PriorCandidate | E1 不实现列表真源；inbox 空数组 |
| 关键词弹窗 | 入库请求可带 `search_keyword`；**不** PATCH 项目 `system_label` |

E1-d：`ARW_PRIOR_LIBRARY`（或总开关）on 且 status.enabled 时，LibraryPanel/upload 走真 API；否则 fixture。

---

## 7. 健壮性 / 扩展性（一次写对）

### 7.1 健壮

- 关旗字节级无副作用（单测强制）。  
- fetch：**超时 30s**（与同仓 REA CLI `timeout=30` 同量级）/ 非 2xx / 超 MIME → `fetch_failed`，不残留半文件。  
- 同 `content_sha256` + 同 folder+name → 幂等跳过或更新 index（策略：**同 sha 不重复写文件**，返回已有 doc_id）。  
- 单测不 import/patch `reverse_jobs`。

### 7.2 扩展预留（供 E2/E6 无重构）

- index 已含 `tier`/`kind`/`search_keyword`。  
- `inbox/candidates.json` 数组元素未来形状（E6 必填 `tier`）：

```json
{
  "id": "c1", "title": "", "url": "", "domain": "",
  "kind": "api_doc", "tier": "core",
  "version_hint": "", "summary": "",
  "search_keyword": "", "channel": "github|gitee|official|openapi|forum"
}
```

- `sources.json` 最小 schema → 锁定 §7.1.5。  
- 配置模块与 Web-REA 并列，禁耦合。

---

## 8. 实现序（一次切完 E1）

```text
1 prior_config + prior_paths.ensure（含空 index/candidates）
2 PriorWriter + library GET/upload + approvals
3 docs GET/PATCH/DELETE + folders
4 fetch-url + fetch_log（commit_approved 闸）
5 controller 挂路由 + 单测
6（可选同 PR）前端旗 on 接线；off 保持 fixture
7 ./scripts/prior_preflight_full_regression.sh  → MUST 全绿
```

**禁止**：只上半截 upload 无关旗测；禁止顺手改 HITL/GWT/主链。

---

## 9. 单测清单（E1 必绿 · 新建 tests/test_prior_library.py）

| ID | 断言 |
|----|------|
| TP-01 | 默认旗 off → status.enabled=false；upload 不落盘 |
| TP-02 | on + upload → 文件在 library；index 有 sha；approvals 多一行 |
| TP-03 | path traversal GET 拒 |
| TP-04 | 超 2MB 拒 |
| TP-05 | fetch-url 失败 → fetch_log 有记录；library 无新 approved |
| TP-06 | fetch-url 成功但 commit_approved=false → 无 library 写入 |
| TP-07 | 禁删 `_assets` |
| TP-08 | 同 sha 幂等 |
| TP-09 | ensure scaffold：无目录时自动建齐；**首次** index 含四默认文件夹；二次 ensure 不覆盖已有 folders |
| TP-10 | tier 省略 → index.tier is null（非 core） |
| TP-11 | 无 `X-Actor-Id` 调 upload → ARW_UNAUTHORIZED |
| TP-12 | fetch 超过 30s（monkeypatch）→ fetch_failed，无 library 写入 |

另：预飞 MUST 批（脚本）切码后必跑。

---

## 10. 切码后不破坏验收勾选

- [ ] 未改 reverse_jobs / 相位 / R5 硬闸  
- [ ] 关旗 ≡ 无写盘  
- [ ] 无 `tables/` 写入  
- [ ] 聚焦 ≥46 · 核心 ≥95（现基线 96）  
- [ ] web_rea default_off 绿  
- [ ] path scaffold 绿  
- [ ] GWT smart 8 绿（清债后）  
- [ ] 预飞脚本 `preflight_gate_green=True`  
- [ ] 无 `app/features/prior/` 新顶层包  

---

## 11. 停机

**「界面流程确认」已下达 · E1 已落地（S0b-API + S0c + E1-d）。**

落点：`app/features/projects/prior_*.py` · `controller` `/prior/*` · `tests/test_prior_library.py`（TP-01…12）· 前端 `priorApi.ts` + `PriorDeskPage` 旗 on 真库。

验收摘录：prior 13 绿 · 聚焦 46 · 核心 109（原 96+13）· path 2 · GWT 8。

关联：锁定总纲 · 预飞透视 · Web-REA §11 · `workspace.py` · `PriorDeskPage` / `fixtureData.ts` · 平台线。
