# 先验资料台 · 资料库步（入库 / 预览 / 规则）整改方案

**日期**：2026-11-04  
**状态**：**已落地**（P1–P4 编码合入；A3 跳过；回归 `test_prior_folder_and_rules` + prior 抽检绿）  
**范围真源**：PriorDesk **步骤「资料库 · 已入库文档」**（`stepId=library` / `LibraryPanel`）及相关 **批准入库** 回写路径  
**问题真源**：OpenAPI 勾选后库内空；「保存资料，下一步」无反馈像卡住；库内预览≠查找步；规则文档有盘无 Tab  
**上游步骤（红线）**：**查找资料**（搜 / Tab / 爬取 / `.cache` 回填 / 辅助勾选弹窗）**本刀不得改行为**  
**开修口令**：已执行（用户终审后「落地」）。  

**用户裁定（2026-11-04）**：**A3 不做**（查找步 Tab 过滤零改动）。资料库展示须正确、归类清晰——靠 **真实 `channel`→文件夹** + **入库 toast 写明落入哪一夹** + **自动切到该夹**（A1/A2），不靠改上一步列表。

---

## 0. 目标与非目标

### 0.1 目标合同（必须同时成立）

| ID | 合同 | 验收句 |
|----|------|--------|
| L1 | **OpenAPI 能入库可见** | live 下勾选 `channel=openapi` 候选 →「入库选中」成功后，资料库 **OpenAPI** Chip 下列出文档；`library/OpenAPI/` 或 index `folder=OpenAPI` 有对应条；失败须可读 toast，不得静默空夹 |
| L2 | **保存下一步有全屏 loading** | 点「保存资料，下一步」进入异步入库/跳转期间：全屏遮罩 + 明确文案；结束（成功进下一步 / 失败停本步）关闭 loading |
| L3 | **库内 GitHub 预览同构查找步** | 已入库 `kind=github_repo`（或 `fetch_mode=github_bundle`）文档：右侧预览使用与查找步相同的 `GitHubRepoPreview`（树 + 点文件真内容）；数据读 **library 已入库仓**，默认不重爬 |
| L4 | **规则文档可预览** | 资料库步有 **「规则文档」** 入口；列出项目 `系统规则文档/` 下可读文件；点选可预览正文（md/文本优先） |
| L5 | **Tab/Chip 与查找步对齐 + 规则** | 资料库主 Chip：**官网 / OpenAPI / GitHub / Gitee / 社区 / 辅助资料 / 笔记 / 规则文档**；`_assets` **默认隐藏**（系统夹，不删盘） |
| L6 | **不伤上一步与邻域** | 查找步回归（搜、Tab、预览缓存、手加、辅助弹窗）行为不变；不改地图 / REA / R5 / 默认旗 |

### 0.2 非目标（本刀不做）

| 不做 | 原因 |
|------|------|
| 改查找步搜索排序 / 渠道探测 / 爬取引擎 | 红线 |
| 新建「规则」搜索渠道进 Agent 四渠 | 规则是项目上传物，非联网搜 |
| 把规则写入 `先验资料数据/library/` | 真源已锁在 `系统规则文档/`（与 connect 同级隔离） |
| 强制官网/OpenAPI 也变成 GitHub 树 UI | 仅 GitHub 仓同构；其它渠道保持 Markdown / Fox（若已有） |
| 批量历史 OpenAPI 空夹自动回填 | 可提供「重新批准」提示；本刀以正向路径修通为准 |
| 替换全站所有 `window.confirm` | 仅本刀新增 loading / 必要库内确认；其余另案 |

### 0.3 步骤边界（防串改）

```text
① 上传规则（可前置） → ② 查找资料（上一步·冻结） → ③ 预览勾选·入库选中
                                                      ↓
                                              ④ 资料库（本刀主战场）
                                                      ↓
                                              ⑤ 保存资料，下一步 → 地图
```

- **本刀主改**：③ 的入库结果正确性反馈 + ④ 的展示/预览/规则 Tab + ⑤ 的 loading  
- **③ 的查找 UI / 预览缓存逻辑**：只允许 **修批准落盘夹名/失败提示/入库后切夹**，禁止动搜索与选中预览缓存回填主路径  

---

## 1. 现状核实（代码 + 磁盘 · 非猜测）

### 1.1 磁盘（金蝶项目样例 · 2026-11-04）

| 路径 | 事实 |
|------|------|
| `先验资料数据/library/OpenAPI/` | **空目录** |
| `library_index.json` docs | `官网:1` · `GitHub:5` · **无 OpenAPI** |
| `library/GitHub/314914080__openapi` | 存在（**GitHub 仓名含 openapi，夹在 GitHub，不是 OpenAPI 渠道夹**） |
| `系统规则文档/` | 已有多份 md（真文件）；现经 rule-docs API + 资料库「规则文档」Chip 可读可预览 |

### 1.2 批准入库路径（live）

```text
FE ingestSelected (liveSearch)
  → POST approvePriorCandidate(candidate_id)
  → prior_inbox.approve_candidate
       folder = folder_for_channel(channel, tier)   # openapi→「OpenAPI」；aux→「辅助资料」
       → prior_library.fetch_url(..., commit_approved=True, channel=...)
         或 body_override → upload 摘要 md
  → FE fetchPriorLibrary 刷新 docs
  → setActiveStep(2) 进资料库
```

**已知风险点（整改须钉死）：**

| 风险 | 说明 |
|------|------|
| R-A | `onSaveAndNext` 在勾选步调用 `ingestSelected()` **未 await**，且无全屏 loading → 长批准像卡住 |
| R-B | `approve` 拉取失败会 **fallback 摘要 md**（`fetch_fallback`）仍 `ok:true`；若用户未注意 toast，以为「OpenAPI 正文已入」但夹内仅摘要或仍空感 |
| R-C | OpenAPI Tab 上的候选若实际 `channel=github`（仓名含 openapi），会入 **GitHub** 夹 → 用户点 OpenAPI Chip 为空（与实盘 `314914080__openapi` 一致） |
| R-D | 入库成功后 **未强制 `setActiveFolder` 到本次入库夹** → 仍停在上次 Chip（如 OpenAPI）更易误判「没带进来」 |
| R-E | `LibraryPanel` 预览仅为 `TextField` 正文；**未**接 `GitHubRepoPreview` |
| R-F | 规则：`ruleDocs` 仅内存登记；**无** list API / 库步 Tab |

### 1.3 查找步 Tab vs 资料库 Chip（应对齐）

| 查找资料 | 资料库（现状） | 资料库（目标） |
|----------|----------------|----------------|
| 全部 / 官网 / OpenAPI / GitHub / Gitee / 辅助资料 | 官网 OpenAPI GitHub Gitee 社区 辅助 笔记 `_assets` | 同左渠道名 + 笔记 + **规则文档**；藏 `_assets` |
| 无「规则文档」 | 无 | **有**（读 `系统规则文档/`） |

---

## 2. 整改策略分册

### 2.1 L1 · OpenAPI 入库可见（诊断 + 修）

**诊断顺序（编码前先用现网复现一次并记入 verify 落盘）：**

1. 打开 inbox 中「OpenAPI」Tab 勾选的候选：记录 `id / channel / tier / url`  
2. 调 `approve` 响应：`doc.folder`、`doc.channel`、`fetch_failed`、`fetch_fallback`  
3. 对账 `library_index` 与 `library/OpenAPI/`  

**修复动作：**

| # | 动作 | 文件（预期） |
|---|------|----------------|
| A1 | 批准成功 toast **带文件夹名**：`已入库 → OpenAPI`；若 `fetch_fallback` 明确「拉取失败，已落摘要笔记」 | `PriorDeskPage.tsx` · 必要时 expose fallback 字段 |
| A2 | 本批入库成功后 `setActiveFolder` = **本批主渠道对应夹**（多渠时取数量最多或末条） | `PriorDeskPage.tsx` |
| A3 | ~~查找步 OpenAPI Tab 过滤/角标~~ | **已裁定跳过**（上一步零 diff） |
| A4 | `approve_candidate`：当 `channel=openapi` 时 `folder` 必须为 `OpenAPI`；`channel=github` → `GitHub`；单测钉死映射；禁止静默写错夹 | `test_prior_*` |
| A5 | FE：approve 返回无 `doc` 或 `ok=false` **不得**只靠「无新增」糊弄；逐条失败汇总；成功汇总「各夹各几份」 | `ingestSelected` |

**验收：** 勾选真 `channel=openapi` 公开规范 URL（或可鉴权 OpenAPI）批准后，OpenAPI Chip 非空。

### 2.2 L2 · 全屏 loading

| # | 动作 |
|---|------|
| B1 | 增加 `saveBusy` / `busyLabel` 状态；`onSaveAndNext` 与「入库选中」共用 |
| B2 | `await ingestSelected()`；全程 `Backdrop` + `CircularProgress` + 文案（如「正在批准入库…」「正在进入资料库…」） |
| B3 | 失败：关 loading、toast、**留在当前步** |
| B4 | 资料库步点「保存资料，下一步」：短 loading「正在进入功能地图…」再 `exitToMap` |

**红线：** loading 组件不得挂到查找步爬取逻辑上（查找步已有抓取中 Chip / PriorFetchProgress，不复用错位）。

### 2.3 L3 · 库内 GitHub 预览同构

| # | 动作 |
|---|------|
| C1 | `PriorDoc` / `mapApiDoc` 保留 `kind` · `fetchMode` · `sourceUrl` · 入库相对路径（若缺则从 index `rel_path` 补） |
| C2 | `LibraryPanel`：当 `kind===github_repo` 或 `fetchMode===github_bundle` 或 folder+路径像 GitHub 仓目录 → 渲染 **`GitHubRepoPreview`** |
| C3 | 数据源：优先读库内 `_meta.json` / 已物化树；点文件走现有 `fetchGithubRepoFile` **或** 库内相对路径读盘 API（若仅 cache 有、library 无 zip，则提示「仅预览缓存」或引导重新批准） |
| C4 | **禁止**在库内预览默认 `force_refresh` 重下 zip |

**红线：** 不修改查找步 `GitHubRepoPreview` 的交互合同；仅复用组件。

### 2.4 L4 · 规则文档 Tab + 预览

| # | 动作 |
|---|------|
| D1 | 后端：`GET .../prior/rule-docs`（或 `projects/{id}/rule-docs`）列出 `系统规则文档/` 下安全文件名；`GET .../content?name=` 读文本（拒路径穿越；二进制给「不可预览」） |
| D2 | 上传：现有「添加规则文档」改为 **真上传** 到 `系统规则文档/`（替换「仅 UI 登记」） |
| D3 | `LibraryPanel`：Chip **规则文档**；列表来自 D1；预览 md/文本 |
| D4 | 规则 **不进** `library_index`（保持隔离）；Chip 计数可单独显示 |

**红线：** 不把规则搜进 Agent 四渠；不改 connect.env 路径。

### 2.5 L5 · Chip 对齐

| # | 动作 |
|---|------|
| E1 | 展示顺序固定：官网 → OpenAPI → GitHub → Gitee → 社区 → 辅助资料 → 笔记 → **规则文档** |
| E2 | `_assets`：`system===true` **不渲染** Chip（目录保留） |
| E3 | 空态文案区分：「本渠道暂无入库文档」vs「规则目录为空，请到上步上传」 |

---

## 3. 实施阶段（可停机 · 每阶段可回归）

| 阶段 | 内容 | 停机条件 |
|------|------|----------|
| **P0** | 复现 OpenAPI 空夹：抓 1 次 approve 请求/响应 + index 对账，写入本节「核实附录」 | 根因写成 R-C/R-D/… 之一或组合 |
| **P1** | L2 loading + `await ingestSelected` + 失败不跳步 | 手动：入库中可见遮罩；断网/失败停本步 |
| **P2** | L1 A1–A5 入库可见 + 切夹 + toast | OpenAPI 真入夹；GitHub 仓不再被当成「OpenAPI 夹空」的唯一解释时有角标 |
| **P3** | L3 库内 GitHubRepoPreview | 点已入库 GitHub 文档 ≡ 查找步树预览（只读） |
| **P4** | L4+L5 规则 API + Chip + 真上传 | 规则 Tab 可见可预览；与查找 Tab 名对齐 |

每阶段后跑：

```bash
cd 07-工程实现/后端-api
.venv/bin/python -m pytest -q \
  tests/test_prior_library.py \
  tests/test_prior_manual_add.py \
  tests/test_prior_agent_search.py \
  tests/test_prior_preview_cache.py \
  tests/test_fetch_dual_track.py
```

（P2/P4 追加本刀新增单测文件名写入附录。）

---

## 4. 不伤「上一步」检查清单（编码中逐项勾）

- [ ] 未改 `runPriorSearch` / Agent 搜索查询语义  
- [ ] 未改选中条目 → `fetchPriorPreviewCache` 回填逻辑  
- [ ] 未改 `arw_github` / 双轨 `fetch_url` 公开·鉴权分支（除非 approve 落盘夹名 bug 必须动，且单测证明查找预览不变）  
- [ ] 未改辅助勾选 MUI 弹窗文案与行为  
- [ ] 查找步 Tab 集合未被改成「规则文档」搜索渠道  
- [ ] 地图 / REA / R5 / connect 探针无 diff  

---

## 5. 回滚

| 项 | 回滚方式 |
|----|----------|
| FE LibraryPanel / loading | 还原 `PriorDeskPage.tsx` 本刀 diff |
| 规则 API | 删除路由；上传退回仅 UI 不影响 library |
| 批准 toast/切夹 | 不影响已落盘文件 |

数据：已入 `library/` 与 `系统规则文档/` **不因回滚删除**。

---

## 6. 核实附录（P0 · 已填）

| 项 | 记录 |
|----|------|
| 复现项目 | 金蝶云星空工作区样例 |
| 勾选候选 / channel / url | 名称含 openapi 的 GitHub 仓（如 `314914080/openapi`）常为 `channel=github` |
| approve / index | `folder=GitHub` · `channel=github`；`library/OpenAPI/` 空 |
| 根因归类 | **R-C + R-D**（归 GitHub 夹 + 未自动切夹）；**R-A** loading；**R-E/R-F** 预览与规则 |
| 裁定 | A3 不做；以 A1/A2 + 库内 Chip/预览/规则 API 落地 |

---

## 7. 文档链接

- 查找/双轨（已落地·只读参考）：[`PRIOR-WEBAPI-双轨通用性-落地方案.md`](./PRIOR-WEBAPI-双轨通用性-落地方案.md)  
- GitHub 仓资产：[`../../../爬虫/GITHUB-仓资产全量落地方案.md`](../../../爬虫/GITHUB-仓资产全量落地方案.md)  
- 锁定策略 §7.1：`02-技术架构/架构落地-锁定-系统先验知识与规则升格最强策略.md`  

---

**一句话**：已落地——入库 toast/切夹/loading、库内 GitHub 同构预览、规则 Chip+真上传；查找步零改（A3 跳过）。
