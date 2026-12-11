# 架构落地 · 优化步骤 · 先验「补充资料」旁路上传与资料库 Tab

> **状态**：通用能力已按文档落地 · 规则文档链路零改语义（仅加法旁路）  

> **定位**：任意项目可复用；**禁止**项目/品牌/域名/仓名特判  
> **对标**：现网「系统规则文档 / 规则文档」旁路（独立模块 + 独立路由 + 项目根目录）  
> **原则**：单开一路；**零改** `prior_rule_docs` / `rule-docs*` 行为与语义

---

## 0. 背景与问题

先验资料台已有「添加规则文档」：

- 落盘：`项目组/{项目名}/系统规则文档/`
- API：`/prior/rule-docs*`（与 `/prior/library` 隔离）
- UI：查找/勾选步上传区 + 资料库 Tab「规则文档」列表/预览

现需**平行**增加「补充资料」：界面与业务机制与规则文档一致，但目录、模块、路由、状态全部独立，避免纠结或改坏规则文档。

**易混名（必须区分）**

| 名称 | 含义 | 落点 |
|------|------|------|
| **辅助资料** | 爬取渠道 / library 夹（已有） | `先验资料数据/library/辅助资料/` |
| **补充资料** | 本需求 · 人工旁路上传（新增） | `项目组/{项目名}/补充资料/` |
| **规则文档** | 已有旁路 | `项目组/{项目名}/系统规则文档/` |

---

## 1. 产品定稿

1. 新增模块名：**补充资料**（UI 文案、目录名、Tab 名一致）。  
2. 上传区：与「添加规则文档」同布局（标题/说明/虚线框/选择文件/拖拽/多选/列表回显/移除）。  
3. 支持类型文案对齐规则文档：`md / pdf / doc / rar / zip`（可多选）；预览能力对齐规则文档（文本可预览，二进制提示不可预览）。  
4. 落盘：`工作区/项目组/{项目名}/补充资料/`（跟项目走；**不进** `先验资料数据/library`，**不写** `library_index`）。  
5. 资料库：在「规则文档」**之后**新增 Tab「补充资料」；列表回显 + 右侧预览机制与规则文档 Tab 相同。  
6. live 真下盘；fixture 仅内存回显（对齐规则文档 fixture 习惯）。  
7. **不得**改规则文档既有逻辑；**不得**把补充资料塞进 `rule-docs` 接口用参数区分。

---

## 2. 影响面（只增不改既有语义）

### 2.1 允许改动（加法）

| 层 | 变更 |
|----|------|
| `workspace.py` | 新增常量 `SUPPLEMENT_DOCS_DIRNAME = "补充资料"`；`supplement_docs_dir()`；`ensure_project_scaffold` **追加**该目录（不删、不改旧四夹） |
| 新模块 | 如 `prior_supplement_docs.py`（list / content / upload / delete） |
| `controller.py` | **仅新增** `/prior/supplement-docs*` 四路由（镜像 rule-docs，不改 rule-docs 函数体） |
| `priorApi.ts` | 新增 `fetchSupplementDocs` / content / upload / delete |
| `fixtureData.ts` | `LIBRARY_CHIP_ORDER` 在 `"规则文档"` 后追加 `"补充资料"`；新增 `SUPPLEMENT_FOLDER_LABEL` |
| `PriorDeskPage` | 新 Dropzone 组件 + 新 state；LibraryPanel 增加补充资料 Tab 分支（**复制结构，不改规则分支语义**） |
| 测试 | 新 `test_prior_supplement_docs.py`；**加法更新** `test_project_scaffold_has_fixed_dirs` 断言含 `补充资料/`（现网只断言四夹，不更新会红） |

### 2.2 明确不改

| 项 | 说明 |
|----|------|
| `prior_rule_docs.py` 与 `/prior/rule-docs*` | 行为、路径、校验保持原样 |
| `system_rules_dir` / `SYSTEM_RULES_DIRNAME` | 不改名、不改指向 |
| `/prior/library*`、入库、爬取、对账 | 不把补充资料纳入 library / reconcile 左轴 |
| 渠道夹「辅助资料」 | 不改名、不改映射、不共用 Label |
| 清库 `clear-for-reingest` | 继续不碰规则文档；同样**不删**补充资料（旁路人工资产） |

---

## 3. 技术契约

### 3.1 目录与脚手架

```
项目组/{项目名}/
  系统模块/
  先验资料数据/          # 既有 · 不动语义
  系统规则文档/          # 既有旁路
  连接配置/              # 既有
  补充资料/              # 新增旁路（本需求）
```

- `ensure_project_scaffold`：在现有 tuple **末尾追加** `"补充资料"`，注释改为含五类固定子目录。  
- 已有项目：下次 ensure / 首次调用 `supplement_docs_dir` 时 `mkdir` 即可；**不迁移、不覆盖**既有文件。

### 3.2 后端模块（镜像规则文档 · 独立文件）

建议文件：`app/features/projects/prior_supplement_docs.py`

| 函数 | 行为（对齐 rule_docs） |
|------|------------------------|
| `list_supplement_docs` | 列 `补充资料/` 下非隐藏文件；跳过 README.MD；返回 name/bytes/previewable/suffix |
| `get_supplement_doc_content` | 安全文件名；文本后缀可读；过大/二进制 → previewable=false |
| `upload_supplement_doc` | 写入/覆盖；返回 ok/name/bytes/dir=`补充资料` |
| `delete_supplement_doc` | 删除单文件 |

约束：

- 根路径仅经 `supplement_docs_dir(project_name=label)`，禁止拼到 `系统规则文档` 或 `library/`。  
- 文件名校验可**复制**规则文档的安全正则策略（独立常量，不 import 改 rule 模块内部私有逻辑；允许复制常量文本）。  
- 文本预览后缀集合与规则文档对齐（独立定义，避免改 rule 模块导出）。

### 3.3 HTTP 路由（独立 · 对等）

前缀：`/api/v1/projects/{project_id}/prior`

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/supplement-docs` | 列表 |
| GET | `/supplement-docs/content?name=` | 正文 |
| POST | `/supplement-docs/upload` | multipart 上传 |
| DELETE | `/supplement-docs?name=` | 删除 |

对照既有（**不改**）：

| 方法 | 路径 |
|------|------|
| GET/POST/DELETE | `/rule-docs` · `/rule-docs/content` · `/rule-docs/upload` |

响应字段风格对齐 rule-docs：`enabled`、`dir`、`items[]` / `body` / `previewable` 等。

### 3.4 前端

**常量**

- `SUPPLEMENT_FOLDER_LABEL = "补充资料"`  
- `LIBRARY_CHIP_ORDER = […, "规则文档", "补充资料"]`

**API 客户端**（`priorApi.ts` 新增，不改 rule 函数）

- `fetchSupplementDocs` / `fetchSupplementDocContent` / `uploadSupplementDoc` / `deleteSupplementDoc`

**页面**

1. **查找/勾选步**：在 `RuleDocsDropzone` **旁或下方**增加 `SupplementDocsDropzone`（新组件；文案「添加补充资料」· 落点 `补充资料/`）。  
2. **State**：`supplementDocs` 与 `ruleDocs` 分立；refresh/upload/remove 各走各 API。  
3. **资料库 LibraryPanel**（现网对 `RULES_FOLDER_LABEL` 有多处特判，补充资料须**对称追加**，禁止删改规则特判）：  
   - `isSupplementTab = activeFolder === SUPPLEMENT_FOLDER_LABEL`  
   - `visibleTabs` / `LIBRARY_CHIP_ORDER` 插入虚拟夹（紧随规则文档之后）  
   - Tab 计数、`counts[...]`、列表、预览（独立 `supplementPreview` state，勿复用 `rulePreview`）  
   - secondary 文案前缀 `补充资料/`  
   - 与规则文档相同：不可作为拖拽改夹目标；「全部」过滤逻辑对旁路夹对称处理  
   - 工具条「新建文件夹/笔记」：旁路 Tab 下隐藏（与 `!isRulesTab` 同模式，改为旁路均隐藏）

**挂载点（现网实测）**：`RuleDocsDropzone` 在 `stepId === "inbox" || stepId === "approve"`；补充资料 Dropzone **同条件并列**，不挂到 library 步。

**fixture**：关旗时内存列表，不调用真上传（对齐规则文档）。

---

## 4. 交互与文案（通用）

### 4.1 上传区

- 标题：添加补充资料  
- 说明：独立落点：`补充资料/`（跟项目走）。拖拽或点击选择；live 下真上传。资料库「补充资料」Chip 可预览。  
- 按钮：选择文件  
- 提示：也可拖拽到此区域 · 支持 md / pdf / doc / rar / zip（可多选）  
- 列表 secondary：`补充资料/{name} · {size} KB`  
- 空态：尚未添加。添加后显示在本列表；真落盘写入项目下「补充资料/」。  
- 操作：移除（调 delete API / fixture 删内存）

### 4.2 资料库 Tab

- Chip 文案：补充资料（N）  
- 列表 + 右侧预览：行为同规则文档（读 content；不可预览显示说明）  
- 空态：补充资料目录为空。请到上一步「添加补充资料」上传。

---

## 5. 边界与非目标

| 属于本需求 | 不属于本需求 |
|------------|--------------|
| 旁路上传/列表/预览/删除 | 把补充资料写入 library_index |
| 资料库 Tab（规则文档后） | 改名或合并「辅助资料」渠道夹 |
| 脚手架追加目录 | 改 rule-docs API / 改系统规则文档路径 |
| 与规则文档 UI 同构 | 抽共用导致改坏 RuleDocsDropzone 行为（若抽，必须规则侧零行为差；**默认不抽，复制组件**） |
| | 对账 reconcile 左轴纳入补充资料 |
| | 清库时删除补充资料 |

**默认实现策略：复制组件与模块，禁止为「少几行」去改规则文档实现。**

---

## 6. 验收要点

1. 新项目脚手架出现 `补充资料/`；旧项目首次上传/ensure 后出现，既有四夹与规则文件数量不变。  
2. 上传文件仅出现在 `补充资料/`，**不出现**在 `系统规则文档/` 与 `library/`。  
3. `GET /rule-docs` 与 `GET /supplement-docs` 互不影响；规则列表不因补充上传而变。  
4. 资料库 Tab 顺序：… → 规则文档 → **补充资料**。  
5. 文本可预览；rar/zip 等不可预览提示与规则文档一致。  
6. 移除/删除只删补充资料文件。  
7. 关旗 fixture：内存回显，不写盘。  
8. 回归：规则文档上传/预览/删除；library 入库；辅助资料渠道夹；核查仓库对账。  
9. 代码与文案无项目专有名词；无「辅助/补充」常量混用。

---

## 7. 落地步骤（确认后执行）

1. `workspace`：常量 + `supplement_docs_dir` + scaffold 追加。  
2. `prior_supplement_docs.py` + controller 四路由 + 单测。  
3. `priorApi` + fixture 常量。  
4. `SupplementDocsDropzone` + PriorDesk 状态/刷新。  
5. LibraryPanel Tab + 预览分支。  
6. 手工：任选项目上传 → 看盘 → 资料库 Tab 预览 → 回归规则文档。

---

## 8. 风险与缓解

| 风险 | 缓解 |
|------|------|
| 与「辅助资料」文案混淆 | 文档/UI/常量全程用「补充资料」；验收点检查 |
| 改 scaffold 伤旧项目 | 只追加 mkdir；不删不搬 |
| 复制粘贴时误改 rule 组件 | PR diff 禁止 rule-docs / RuleDocsDropzone 行为变更；仅允许旁路新增 |
| 误进 library_index | 模块禁止调用 PriorWriter.write_index |
| content 路由与 list 冲突 | 固定 `/supplement-docs/content` 注册在动态段之前（与 rule-docs 同样式） |

---

## 9. 自审（相对现网规则文档）

| 检查 | 结论 |
|------|------|
| 规则文档是否已有独立路由？ | 是 · `/prior/rule-docs*` |
| 补充资料是否应对等独立路由？ | 是 · 避免污染 rule-docs |
| 是否伤 library/爬取/入库？ | 否 · 旁路不进 index |
| 是否伤规则文档？ | 否 · 单开模块/路由/目录/UI |
| 通用性 | 路径与文案均为平台固定中文目录名，无客户特判 |

---

## 10. 待你确认（停机）

请确认后回复例如「确认规划，按文档落地」：

- [ ] §1 产品定稿同意  
- [ ] §2–§3 只增不改 + 独立 `/supplement-docs*` 同意  
- [ ] §4–§5 文案/非目标同意（含与「辅助资料」区分）  
- [ ] §6 验收同意  

**未收到确认前：不改任何功能代码。**

---

## 11. 兜底审核（真实源码 / 盘面 · 非捏造）

> 审核对象：本文落地设计。  
> 对照：`workspace.py`、`prior_rule_docs.py`、`controller` rule-docs 路由、`priorApi`、`PriorDeskPage`/`fixtureData`、工作区项目根目录结构、相关测试。  
> **未改业务代码**（仅本节与上文缺口补丁）。

### 11.0 文档通用性

| 检查 | 结果 |
|------|------|
| 项目/品牌/域名专有名词 | **无**（全文检索） |
| 「辅助资料」vs「补充资料」区分 | **有**（§0 表） |
| 路由对等镜像 | **有**（`/rule-docs*` ↔ `/supplement-docs*`） |

### 11.1 现网镜像面（可落地模板是否齐全）

| 规则文档现网能力 | 实测 | 文档是否覆盖对等项 |
|------------------|------|-------------------|
| 模块四函数 list/content/upload/delete | `prior_rule_docs.py` 具备 | §3.2 是 |
| 四路由 GET/GET content/POST upload/DELETE | controller 四处 `@router` | §3.3 是 |
| 落点 `system_rules_dir` → 项目根旁路 | 是；**不** `write_index` | §1/§3.1 是 |
| 前端 API 四函数 | `fetch/upload/delete/content` 齐 | §3.4 是 |
| Dropzone + 列表回显 | `RuleDocsDropzone`；挂于 inbox∥approve | §3.4/§4 是 |
| 资料库虚拟 Tab + 预览 | `RULES_FOLDER_LABEL` + `isRulesTab` + `rulePreview` | §3.4 是（已补对称特判清单） |
| 单测模板 | `test_prior_folder_and_rules.py::test_rule_docs_upload_list_get` | §2.1/§7 是 |

### 11.2 盘面与脚手架（加法是否伤旧）

| 指标 | 实测 |
|------|------|
| 现网 scaffold 固定夹 | **4**：系统模块 / 先验资料数据 / 系统规则文档 / 连接配置 |
| 样本项目是否已有 `补充资料/` | **否** |
| 样本 `系统规则文档` 文件数 | **9**（旁路已在用） |
| 样本 `library/辅助资料` | 目录存在（渠道夹，与本需求不同名） |
| 清库代码是否提及补充资料 | **否**（只保规则文档等；补充资料本就不在 library，清库默认碰不到） |

结论：scaffold **末尾追加** mkdir 与现「不删已有」一致；须同步改 `test_project_scaffold_has_fixed_dirs`（否则测试仍只认四夹会失败）——属**测试加法**，非改规则业务。

### 11.3 伤及现有功能？

| 路径 | 风险 | 文档约束下结论 |
|------|------|----------------|
| 规则文档模块/路由/目录 | 若改 rule-docs 或共用接口 | **禁止** → 不伤 |
| library 入库 / index | 若写入 index | **禁止** → 不伤 |
| 渠道「辅助资料」 | 若改名/共用 Label | **禁止** → 不伤 |
| 对账 reconcile | 若纳入左轴 | **非目标** → 不伤 |
| LibraryPanel 规则分支 | 若改写 `isRulesTab` 语义 | 要求**对称追加** `isSupplementTab`，保留规则分支 → 可控 |
| 复制 Dropzone 时误改规则组件 | 人为失误 | §5 默认不抽共用 + §8 PR diff 门禁 → 可控 |

### 11.4 四问总判

| 问题 | 结论 |
|------|------|
| 会伤现有功能吗？ | **按文档落地则否**（只增旁路；规则/library/辅助资料/对账均隔离） |
| 是否合理？ | **是**（与现网规则文档旁路同构；独立路由有现网先例） |
| 边界清晰可控？ | **是**（目录/模块/路由/Tab/非目标已钉死；§3.4 已补 LibraryPanel 特判清单） |
| 能否按文档完整落地？ | **能**（规则侧四函数+四路由+UI+测试均已存在可复制镜像；补充侧现状为零，属净新增） |

### 11.5 审核中补丁（已写入上文）

1. §2.1：脚手架测试 `test_project_scaffold_has_fixed_dirs` 必须加法更新。  
2. §3.4：LibraryPanel 多处 `RULES_FOLDER_LABEL` 特判须对称追加；预览 state 分立；Dropzone 挂载条件与现网一致。

**仍停机，待「确认规划，按文档落地」后再写业务码。**
