# 架构落地 · 优化步骤 — 真逆向 Job 增强（深入 · 可靠 · 可再实施）

**登记日**：2026-10-21  
**状态**：方案通过 · **R0–R5 已实施**（R5：2026-10-27）· R6 待续；禁假绿；产物层级绝对强约束  
**意图**：在不推翻三角证据主路径的前提下，把「待命叶 → 真逆向 → 可隆 → 契约 →（后续）Agent」做成平台 Job 可复跑、可审计、可对照的升级版。

**关联真源（只引用，不另立对立路线）**：

| 文档 | 关系 |
|------|------|
| [`../00-开工入口/终局路径-逆向可隆到AI可调用.md`](../00-开工入口/终局路径-逆向可隆到AI可调用.md) | 单链 P0–P8 模具与门禁 |
| [`架构说明书-现行-v1.2-最强逆向.md`](./架构说明书-现行-v1.2-最强逆向.md) | 四件套 Adapter 与证据目录 |
| [`../00-开工入口/平台落地线-ARW界面化.md`](../00-开工入口/平台落地线-ARW界面化.md) | 界面编排主线；禁对话冒充产品 |
| [`架构落地-优化步骤-独立SOP预核与模块钻取.md`](./架构落地-优化步骤-独立SOP预核与模块钻取.md) | 开拆前 SOP 预核（已落地） |
| [`../03-机读契约/能力元模型.schema.json`](../03-机读契约/能力元模型.schema.json) | P2 契约机读形状 |
| [`../07-工程实现/PROGRESS.md`](../07-工程实现/PROGRESS.md) | 工程进度 |

**调研依据（可核 · 非捏造）**：Thoughtworks 黑盒逆向（UI+网络+库）；Martin Fowler lineage/三角；ERPBench 库真值评测；OpenAI/MCP 工具描述语义路由；金蝶 ExecuteBillQuery / 元数据查询公开实践。详见对话核对记录；结论已写入下文「增强项」。

---

## 0. 落笔前总反思（必须先过）

### 反思 A · 要不要推倒重做？

| 问题 | 结论 | 理由 |
|------|------|------|
| 主路径是否仍成立？ | **成立** | 三角证据 + 黄金对照 + 契约 + 执行器 与业界多源交叉/库真值评测同向 |
| 是否改成「GUI Agent 当终局」？ | **否** | ERPBench：可达表单 ≠ 库值正确；与终局路径「禁止对话层重算/RPA 冒充」冲突 |
| 是否改成「全站 REA 盲爬」？ | **否** | 已在独立 SOP 文档否决；成本高、不稳定 |
| 真正缺口是什么？ | **Job 未接 + 门禁未全自动** | 现 `ARW_NOT_IMPLEMENTED`；成交价 P1 靠辅线已绿，平台未编排 |

**反思 A 结论**：增强 = **Job 化 + 硬闸 + lineage + 真源纠偏产品化**；不换骨架。**通过**。

### 反思 B · 增强是否「优雅」（少概念 · 可复跑）？

| 候选增强 | 纳入？ | 优雅性判断 |
|----------|--------|------------|
| 异步 leaf_reverse Job + 进度/可取消 | **必纳** | 解决假死/长任务；与现 catalog_job_lock 同族 |
| P1 工件目录约定（evidence + notes） | **必纳** | 终局路径已有；只差平台落盘路径钉死 |
| 黄金 ≥3 自动闸（库/API 真值） | **必纳** | 终局 P4 前置；无则禁止进 P2 |
| 真源 + 易混禁止项机读字段 | **必纳** | 成交价教训；写入 standby/契约，非散文 |
| ExecuteBillQuery / 元数据查询为默认只读真源路径 | **必纳（金蝶）** | 公开对接路径；HAR 纠偏，执行器不绑 DOM |
| CDC（点 UI 后查库变更） | **可选 P2** | Thoughtworks 有效；非每条链必需，避免过度工程 |
| 浏览器开 Form 全自动 | **可选增强** | L3 已有主粮 FormId；真开 Form 另立，不挡 F1 |
| 「全场景关键词库」 | **不纳入** | 与 OpenAI/MCP 语义路由不符；用 tool_description + 负例 |

**反思 B 结论**：必纳项都映射终局已有阶段；可选与禁止写清。**通过**。

### 反思 C · 与已落地切片如何衔接（不重复、不跳级）？

```
已落地：双验通 → 全量目录 → L1 SOP → 档案卡 HITL → 升待命
         ↓
本升级入口：lifecycle=standby 的功能叶
         ↓
R0 异步 Job 壳（替掉 NOT_IMPLEMENTED 假成功禁令保留）
         ↓
R1 P1 取证编排（REA/HAR引用 ∥ SC ∥ SQL/API）
         ↓
R2 真源裁定机读 + 易混禁止
         ↓
R3 黄金对照闸（≥3）
         ↓
R4 capability 草稿（P2 机读，人审前 draft）
         ↓
（后续另切片）R5 执行器 pool + R6 Agent 注册 — 本文件只定接口与门禁，不一次吞完
```

**反思 C 结论**：本切片 **止于「可隆绿 + 契约草稿」**；执行器/Agent 注册仍跟终局 P3–P5，避免一次 scope 爆炸。**通过 → 可写方案**。

---

## 1. 绝对门禁（执行纪律）

1. ~~未获确认前禁止改码~~（已确认实施）。  
2. 禁止假绿：无证据、无黄金对照 → Job 不得 `succeeded`。  
3. 禁止用 Cursor 对话全程手工逆向冒充本切片完成（辅线 HAR 仅喂证据）。  
4. 禁止跳过 §0.5 闭环准入（待命叶已人工确认，Job 仍须校验 `closed_loop`+`verb`+`sop_ready|rea_reachable`）。  
5. 默认保真 **F1 只读**；F2/F3 另立项。  
6. 技术方案冲突时：保真与门禁以产品规格为准；阶段顺序以终局路径为准；**本文件管「平台 Job 怎么增强」**。  
7. **【绝对强约束 · 产物目录层级 · 2026-10-22 · 修订 2026-10-27】** 逆向**执行代码、注册文档与取证证据**必须按**界面层级**落盘；**禁止** `capabilities_repo` 中间层；**禁止**按 job 堆多份：

```
工作区-workspace/
 └── 项目组/                            ← 目录名写死（不是系统名）
      └── {真实系统项目}/               ← 按真实系统生成（如 system_label）
           ├── README.md
           ├── 注册文档.md
           └── {模块名}/
                ├── README.md
                ├── 注册文档.md
                └── {功能名}/
                     ├── README.md
                     ├── 注册文档.md    ← AI 注册入口
                     ├── R1/ … R6/      ← 各步产物；全量覆盖、只留一份
                     └── R5/代码包/     ← 受控执行器真源
```

| 规则 | 说明 |
|------|------|
| 顶层写死 | 字面目录名 **「项目组」**；系统名只出现在下一级 |
| 对齐 UI | 项目组→真实系统项目→模块→功能；禁止仅扁平 `pool/` 作唯一真源 |
| 每层文档 | 项目/模块/功能：至少 **README + 注册文档**；功能另强制 **R1…R6**（代码在 `R5/代码包/`） |
| 单份覆盖 | 新开逆向清空该功能 `R1`…`R6` 再写；不按 `job_id` 建子目录 |
| 废止 | `capabilities_repo/`；旧 `evidence/reverse/{uuid}` 不作主路径 |

**反思（本约束）**：与终局「注册对象=业务动词」一致，且可按菜单找到 Rn 产物。**通过**。

---

## 2. 现状基线（可证）

| 项 | 状态 | 证据 |
|----|------|------|
| 待命门禁 | 已落地 | `promote_standby` 要 sop_ready + 闭环 + 动词 |
| 点逆向 | **R0–R5 已接** | Job + `项目组/{系统}/模块/功能/Rn`；禁假绿 |
| Adapter 壳 | SC / REA / SQL / coding 已有 | `07-工程实现/后端-api/adapters/*` |
| 成交价试金石 | P1 辅线基本绿 | `05-证据与试金石/REA主粮/*` |
| 能力 schema | 已有 | `03-机读契约/能力元模型.schema.json` |
| Agent 注册产品化 | 未接 P5 | 终局路径 §7 |

---

## 3. 增强后的技术组成（写入架构 · 可再实施）

### 3.1 工具组合（解决什么 · 不解决什么）

| 逻辑项目 | 技术 | 解决 | 不解决 |
|----------|------|------|--------|
| 结构逆向 | SchemaCrawler / INFORMATION_SCHEMA | 表字段地图、主表存在性 | 业务动词真源 |
| 行为逆向 | REA + HAR（主粮）；可选元数据/会话 API | 请求路径、FormId 线索、UI 旅程 | 单独当真理 |
| 事实逆向 | 只读 SQL + **金蝶 ExecuteBillQuery**（默认查询真源） | 同输入输出对照 | DOM 自动化 |
| 可选加深 | CDC（步骤后库变更） | 行为→落库对齐 | 替代黄金套件 |
| 实现+对照 | Cursor CodingAgentPort + pytest/Diff | P3/P4（后续切片） | 本切片不强制编码 |
| 编排 | FastAPI Job（异步）+ Meta + 工作区 | 可观测、可取消、禁假绿 | — |

### 3.2 单叶逆向 Job 状态机（机读）

```
queued → running → 
  evidence_collecting → source_adjudicated → gold_verifying →
  (contract_drafted | failed | needs_human)
```

| 状态 | 含义 | 下一允许 |
|------|------|----------|
| `succeeded`（本切片） | P1 出口绿 + 可选 capability draft 已落 | 人审契约 → 另开 P3 |
| `needs_human` | 三角矛盾 / 缺 HAR / 黄金不足 | 人补证据后重跑 |
| `failed` | Adapter 超时/权限/显式错误码 | 修环境后重跑 |
| **禁止** | 无黄金绿标 `succeeded` | — |

### 3.3 工作区落盘约定（相对 `工作区-workspace`）

**A. 待命与报告**

```
catalog/{project_id}/standby/{node_id}/     # 待命包
reports/reverse/{job_id}.json               # Job 摘要报告
```

**B. 产物仓（绝对强约束 §1.7 · 2026-10-27）**

```
项目组/{真实系统项目}/{模块}/{功能}/
  README.md · 注册文档.md
  R1/   notes · har · schema · gold/…
  R2/   source_adjudication.json
  R3/   verify.json · gold/…
  R4/   capability.draft.json
  R5/   代码包/ · capability.bridge.json · live_verify.json
  R6/   （发布/Agent · 另立）
```

R1 写 `R1/`；R4 写叶根文档 + `R4/`；R5 代码进 `R5/代码包/`。

### 3.4 真源裁定机读（`source_adjudication.json`）

```json
{
  "schema": "arw.source_adjudication.v1",
  "capability_verb": "lookup_deal_price",
  "authoritative": {
    "kind": "k3_execute_bill_query",
    "form_id": "SAL_SaleOrder",
    "field_keys": ["FBillNo", "FPrice", "..."],
    "filter_template": "..."
  },
  "banned_sources": [
    {"form_id": "SAL_QueryLatestPrice", "reason": "价目最新价，非历史成交价"}
  ],
  "evidence_refs": ["evidence/.../har/...", "evidence/.../gold/..."],
  "adjudicated_at": "ISO-8601",
  "adjudicator": "human|job+human_confirm"
}
```

金蝶默认：`kind=k3_execute_bill_query`；FormId **禁止命名猜测**，必须证据或人确认。

### 3.5 Agent 注册侧（本切片只定契约字段，不实施 P5）

| 字段 | 用途 |
|------|------|
| `mcp_tool_name` | `arw.<domain>.<verb>` |
| `tool_description` | Use when / Do not use when（含易混） |
| `input_schema` / `output_schema` | 槽位 |
| `eval_suite_ref` | 黄金套件 |
| `evidence_refs` | lineage |

**不建「关键词全表」**；大规模能力时后续用检索/tool_search（另切片）。

---

## 4. 落地步骤（确认后按序实施 · 每步含迷你反思）

| 序 | 交付 | 验收 | 迷你反思 |
|----|------|------|----------|
| **R0** | `start_leaf_reverse` → Job 可观测；门禁不变；**禁止假 succeeded** | ✅ 已落地：`reverse_jobs` + `GET .../jobs/{id}` | 单叶短路径同步跑，不堵目录全量 |
| **R1** | 待命包 + SC 摘要 + 匹配 HAR + notes + adjudication 候选 | ✅ 已落地：`项目组/.../{功能}/R1/`（单份覆盖）；缺匹配 HAR/黄金 → `needs_human` | 错绑 HAR 比缺 HAR 更糟 → 仅命中才绑 |
| **R2** | 写出 `source_adjudication.json`；人确升 authoritative | ✅ API + ✅ UI（方案 A：Job 带 `adjudication`）→ [`真逆向R2人确界面.md`](./架构落地-优化步骤-真逆向R2人确界面.md) | 契约以代码为准（布尔 authoritative），勿用 §3.4 旧样例 |
| **R3** | 金样门禁（现行：`compare.ok` + 样例≥`GOLD_SAMPLES_MIN`=**2**，**只数条**） | ✅ API（捆在 `advance`）+ ✅ UI（策略 U）→ [`真逆向R3黄金闸界面.md`](./架构落地-优化步骤-真逆向R3黄金闸界面.md)；字段级属 R5 | 勿再按旧文「≥3 字段级」直接改闸 |
| **R4** | 生成 `capability.draft.json`（现行为登记草稿，**未**套终局能力元模型全量 schema；status=draft） | ✅ API 随 advance；✅ UI 只读加深 → [`真逆向R4能力草稿界面.md`](./架构落地-优化步骤-真逆向R4能力草稿界面.md) | 草稿≠可跑 |
| **R5** | 契约桥 + `R5/代码包/lookup.py` + 字段核验（**非** pool/`start_coding`） | ✅ `POST .../jobs/{id}/r5` + UI → [`真逆向R5代码与Live核验.md`](./架构落地-优化步骤-真逆向R5代码与Live核验.md)；过则 `r5_code_verified` 仍 `needs_human` | 真源=`R5/代码包/`；禁假绿；**骨架已落地** |
| **R5 真 live**（另扩） | MVC 代码包 + EQ 可注入端口 / CDP 实机 + 黄金 raw 对齐 | ✅ [`真逆向R5真Live-ExecuteBillQuery.md`](./架构落地-优化步骤-真逆向R5真Live-ExecuteBillQuery.md) | 相位仍 `r5_code_verified`；被独立功能包升格承接 |
| **R5 独立可执行功能包** | MVC+sql+一键 init；`local_db`/`http_session`；叶可独立跑 | ✅ [`真逆向R5独立可执行功能包.md`](./架构落地-优化步骤-真逆向R5独立可执行功能包.md) | `mode=local_db_contract`；AI 对接仍 R6 |
| **R5 功能 CT** | `capability.ct.json` 零幻觉注册透视 + G_DOC 注释门禁 | ✅ [`真逆向R5功能CT执行.md`](./架构落地-优化步骤-真逆向R5功能CT执行.md) | schema 1.2.0；R6 只消费过闸 CT |
| **多能力单元（方案 B）** | 并列能力 / 单业务流 → Capability Unit 独立实现；禁静默丢弃 | ✅ 底座已落地（B1–B5 · 骨架+禁丢）→ [`真逆向多能力单元独立实现.md`](./架构落地-优化步骤-真逆向多能力单元独立实现.md) | 仅骨架≠可执行 |
| **R5 全量可执行（一步到位）** | 并列/业务流/并列业务流 → 全部可调用可执行；叶闸全 unit_verified | ✅ 已落地 → [`真逆向R5全量可执行一步到位.md`](./架构落地-优化步骤-真逆向R5全量可执行一步到位.md) | 无证据诚实 `r5_blocked`；有 `unit_bindings`/noop 则全绿 |
| **R6**（另立） | Agent/MCP 注册 + 话术负例集 / 发布 | 终局 P5 | 须在 R5 功能包就绪之后 |

**文档/回归**：每步更新 PROGRESS；`gate`/pytest 增加「非 standby 禁逆向」「无黄金禁 succeeded」。

---

## 5. 两轮方案反思（定稿前）

### 轮 1 · 可靠性 / 抗幻觉

| 风险 | 处置 |
|------|------|
| Job 绿但无黄金 | R3 硬闸；状态机禁止 |
| HAR 过期/错链 | needs_human；banned_sources 强制 |
| 同步跑 3879 级库查询堵 API | 异步 + 单叶范围；沿用 WAL/短事务经验 |
| 假装 CDC/浏览器已接 | 标可选；未接不得写进 succeeded 条件 |

**轮 1：通过**。

### 轮 2 · 可实施性 / 与文档一致

| 风险 | 处置 |
|------|------|
| 一次做完 P1–P5 | 本线已至 R5；R6 / 全量 coding→pool 显式另立 |
| 与终局路径两套说法 | 本文件映射终局阶段号；冲突听终局 |
| 金蝶以外 ERP | authoritative.kind 可扩展；默认文档写清 K3 |

**轮 2：通过 → 可登记为可再实施指南**。

---

## 6. 实施时建议顺序（给你日后落地用）

1. 读本文件 §0–§3 + 终局路径 §0.5 / §3 P1–P2。  
2. 你确认「可以开始实施真逆向 R0–R4」。  
3. 工程：先 R0 异步壳 → R1 证据目录 → R2 裁定 → R3 黄金 → R4 draft。  
4. 用**一条已待命叶**（建议成交价或等价试金石）跑通，再扩叶。  
5. R6（发布/Agent）另开「架构落地-优化步骤」切片；勿把 pool coding 旁路冒充叶 R5。

---

## 7. 变更记录

| 日期 | 动作 |
|------|------|
| 2026-10-21 | 首登：反思 A/B/C + 增强技术方案 + R0–R4 落地步骤；待确认后实施；已回写架构说明书/平台线/终局路径/PROGRESS/架构 README |
| 2026-10-22 | 用户确认实施；**R0–R1 建设性落地**（门禁不变、UI 仅改逆向提示）；无黄金不得 succeeded；HITL 单测已改 |
| 2026-10-22 | **绝对强约束**：仓库→项目→模块→功能（README+注册文档+代码包）；**R2–R4** adjudicate/advance + `capabilities_repo` |
| 2026-10-27 | **R3 UI 落地（策略 U）**：抽屉 advance；幸福测绿；§4 R3 行 API+UI✅；R4 UI 只读展示路径 |
| 2026-10-27 | **R4 UI 只读加深（策略 U）**：layout 四段 + adjudication.form_id + gold_verify；相位回退辅态；§4 R4 行订正 schema 话术 |
| 2026-10-27 | **R5 落地**：`POST .../r5` → 契约桥 + `代码包/` + 叶黄金字段核验；仍 needs_human；指南 [`真逆向R5代码与Live核验.md`](./架构落地-优化步骤-真逆向R5代码与Live核验.md) |
| 2026-10-27 | **产物仓锁死**：废止 `capabilities_repo`；顶层写死「项目组」；功能叶 `R1`…`R6` 单份覆盖；代码=`R5/代码包/` |
| 2026-10-27 | **R5 真 live 设计登记**：全量回归 33✓/1skip 后成文 [`真逆向R5真Live-ExecuteBillQuery.md`](./架构落地-优化步骤-真逆向R5真Live-ExecuteBillQuery.md)；未落码 |
| 2026-10-27 | **R5 真 live 整体落地**：MVC 代码包 + EQ 端口/CDP sync + 黄金 raw 对齐 + 测/UI；回归含 `test_r5_live_execute_bill_query` |
| 2026-10-28 | **R5 独立可执行功能包落地**：sql/init + local_db 硬门禁 + 叶重跑；指南 [`真逆向R5独立可执行功能包.md`](./架构落地-优化步骤-真逆向R5独立可执行功能包.md) |
