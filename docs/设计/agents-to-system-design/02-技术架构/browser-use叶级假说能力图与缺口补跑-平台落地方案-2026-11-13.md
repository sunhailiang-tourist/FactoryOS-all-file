# browser-use 叶级假说能力图与缺口补跑 · 平台落地方案

**版本**：落地-PLAT-BU-CFM-**v1.2.0** · 2026-11-13  
**性质**：可执行**平台通用**方案（先审后码；v1.1 口令后已落码；本版增量=一键补跑+清单结案）  
**口令（已收）**：`确认假说能力图与缺口补跑方案，可以开始`  
**相对 v1.1.0（本轮产品收敛）**：  
6. 钉死补跑主路径=**清单可见 → 一键串行补跑**（非逐条主操作）；  
7. 钉死 **机制有则跑、无/不适合则跳过不拦**（单项失败不阻断批次）；  
8. 钉死 **全终态后写缺口清单结案**：属实 / 清除 / 未决；结案 **不改 L1、不升格 AI**。  
**相对 v1.0.1（仍有效）**：  
1. 逆前 Compile 不以 `R1/` 为硬依赖；  
2. 真实层合并 / 分母 / 防假 match；  
3. Align 与 intent 归一同词表 + phase 回退；  
4. 首轮摸路后立刻 GapSet；  
5. Brief/`field_allowlist`/prior_compare 对账。  
**关联已落地**：
- `browser-use-Chrome自主摸路平台落地方案-2026-11-12.md`（PLAT-BU）
- `browser-use上游打通与逆向硬门禁-平台落地方案-2026-11-12.md`（PLAT-BU-UPSTREAM）
- [`browser-use与逆前L1全链路-现网基线全覆盖参考与CFM对照判定-2026-11-13.md`](./browser-use与逆前L1全链路-现网基线全覆盖参考与CFM对照判定-2026-11-13.md)
- [`07工程实现-全覆盖执行进行中-证据纪要-2026-11-13.md`](./07工程实现-全覆盖执行进行中-证据纪要-2026-11-13.md)

### 通用性绝对门禁（正文级 · 锁死）

1. 本文件是**平台契约**，不以任一目标业务系统、模块、功能叶定义能力边界。  
2. 正文 **零** 目标业务专名、零厂商路径、零「以某功能为例」的规范性条款。  
3. 真机某叶的跑数只允许进入**附录（无业务专名抽象）**或独立验收纪要；验收叶可替换，**不得**回写进平台核心硬编码或本方案规范性章节。  
4. 工程挂载一律按：项目 → 模块 → **功能叶**（`leaf_ref`）抽象；一切判定挂在叶盘契约路径上。  
5. **绝对数据门禁（双层）**：  
   - **真实层**：只由叶盘**已存在**前置资料核对 · 梳理 · 整理编译；缺源标缺口，**禁止静默捏造进真实层**。  
   - **AI 建议层**：允许 Agent 在「高概率缺失」处做可能性补足，但必须：`origin=ai_suggested`、带出处/推理说明、**不得覆盖或改写真实层节点**。  
   - 无出处、无分层、直接写成「已验证/真实能力」= **捏造（禁止）**。

### 范围锁死（本版）

| 锁死项 | 约定 |
|--------|------|
| 分析上限 | **一次只处理当前锁定的一枚功能叶（一个 SOP）**；禁止跨叶、跨模块扩图 |
| 前置产出上限 | 本叶功能图谱 = **真实层 PriorMap** + **AI 可能性建议**（含不足说明）；多了无意义 |
| 阶段目标 | 让 **browser-use 摸路数据尽量完整可靠**；首轮后**立刻**对照真实层看见差异并可定向补验 |
| 下游 | **本版不设计、不依赖、不承诺**下游取证/逆向消费；**不替代** Q1–Q6 逆前门禁 |
| 先验/图谱角色 | **对照尺 + 补洞雷达 + 识别参考**；**不是**首跑逐步执行剧本/枷锁 |
| 真源保护 | AI **永不**把建议节点合并进真实层主键集合冒充「资料原文就有」 |

---

## 0. 沟通结论（无歧义钉死）

### 0.1 产品意图（你要的形态）

```text
真实数据分析（程序）          Agent 深度分析（高概率补足）
        │                              │
        ▼                              ▼
  真实层节点/边                   可能性节点/边
  origin=from_prior               origin=ai_suggested
  可追溯叶盘文件                  + 不足说明 + 依据 + 置信度
        │                              │
        └──────────┬───────────────────┘
                   ▼
         本叶功能图谱（双层叠加，分层可见）
                   │
                   ▼
         ExploreReferencePack → browser-use 识别/摸路参考
                   │
                   ▼
         自由摸路 → ObservedMap ⋈ Align → GapSet（立即可见）
                   │
                   ▼
         清单 + 一键补跑（串行）→ 单项可跳过不拦
                   │
                   ▼
         全终态 → 缺口清单结案（属实/清除/未决）→ FunctionMap*
```

**一句话**：先把本叶前置资料编译成**可对照的完整能力分母**（真实层）并用 AI **有出处地**补洞；再让 browser-use 自由摸；摸完**马上**出清单；人点**一键补跑**串行验证；机制不可用则跳过不拦；全部结束后**结案判断清单是否属实**——真源保值，假完整不可得逞，L1 正交。

### 0.2 要解决的真实问题（来自现网实现与盘面，非臆造）

现网已具备：

| 已有能力 | 机读落点（平台相对路径） |
|----------|--------------------------|
| 真机摸路三相位 | `browser_use/v1/explore_trace.json`（enter / enumerate / crud） |
| 合格 L1 复合门禁 | Q1–Q6（`qualify`）——**逆前硬门禁，与 CFM 正交** |
| 先验白名单 Brief | `bu.explore_brief.v1`（浅 hints + 截断 expect） |
| 摸路后对比摘要 | `browser_use/v1/prior_compare.json`（`bu.prior_compare.v1`） |

**现网缺口（平台级 · 数据已对账）**：

1. **对照面远小于先验面**：`prior_compare` 只比对 Brief 截断 expect（常见仅 CRUD 粗类数条）；资源图 `op_hints` / 缺口台账 required / 印证包 candidates 同量级能力面**未进对照分母** → 易出现「compare=match 且细能力大量未验」。  
2. **Brief 控件期望接线不全**：资源图真源字段为 `field_allowlist`，现网 Brief 抽 controls 却读 `field_labels|control_names|fields` → 常见 `expect_controls=[]`，对照进一步塌缩。  
3. **L1 绿 ≠ 本叶业务能力摸全**：Q6 只保 CRUD 终态意图各一次；与 CFM `coverage_real` 必须分口径。  
4. **意图归一词表过窄**：自由文本「编辑/改为」等未进 `normalize_step_intent` 时可导致 Q6/对照误杀；CFM Align **必须**与同一词表+`step.phase` 回退，并作为落地前置债处理。  
5. **缺闭环**：无「双层参考 → 自由摸 → 对齐 → 定向补跑」；现网摸完不生成可调度 Gap。  
6. **结构编译 alone 吃不掉说明类文档**：叶内注册/规则/补充类说明中「图谱没有、文档有」的能力，需 Agent Enrich（建议层）。

### 0.3 一句话定案

> 锁定单叶：  
> **① 程序**编译真实层 PriorMap（**先验结构化为主**；`R1` 有则叠加，无则 `partial` 不阻塞）→  
> **② Agent**在真实层之上做缺失分析与高概率可能性补足（建议层 + 不足说明）→  
> **③**双层图谱投影为 browser-use **参考包**（非逐步剧本）→  
> **④**自由摸路 → ObservedMap → Align → **立即落盘 GapSet** → 短补跑 → FunctionMap\*。  
> 目标：前置产出=指导性完整功能地图；摸路差异可立即捕捉并补验；真源保值；不跨叶；不扩下游；不冒充 L1。

### 0.4 谁做什么（分工锁死）

| 工作 | 执行者 | 产出 | 禁止 |
|------|--------|------|------|
| 结构化前置核对编译 | **程序（确定性）** | 真实层 `from_prior` | 用 LLM 改写/删除真实层 |
| 非结构化资料阅读、跨源缺失分析、高概率补足 | **Agent** | 建议层 `ai_suggested` + `insufficiency_notes` | 无出处提案；写入真实层；标成 verified |
| 假说 ⋈ 观察对齐、Gap 排序 | **程序** | Align / GapSet / coverage | 用 LLM 改 evidence 等级 |
| 自由摸路 / 缺口补跑 | **browser-use Agent** | explore_trace | 被逐步剧本绑架 |
| 可能性 → 真实层升格 | **显式确认门禁**（人或「机检全过」策略开关） | 可选；默认**不升格** | 静默升格 |

### 0.5 主流程（产品顺序）

```text
锁定功能叶
  → A. CFM-Compile（程序）：叶盘结构化前置 → 真实层 PriorMap
        （缺 R1 不阻塞；记 missing_sources）
  → B. CFM-Enrich（Agent）：读真实层 + 本叶白名单说明类资料
        → 建议层 + 不足说明（不改真实层）
  → C. 组装 ExploreReferencePack（双层投影，白名单浅量化）
  → ① 自由摸路 enter → enumerate → crud
  → D. Observe + Align（程序）：真实层∪可调度建议 ⋈ ObservedMap
        → FunctionMap* + GapSet（立即落盘）+ prior_compare 扩展摘要
  → ② **一键补跑**开放缺口（串行；参考包每次突出当前 gap）
        · 机制可用 → 启 Job → Align 回写
        · 机制不可用/不适合 → `skipped_no_block`，**不拦**后续
  → ③ 批次全终态 → **缺口清单结案**（属实/清除/未决）
  → 工作台：清单 + 一键按钮 + 结案摘要；真实 / AI / 覆盖率分层
  → （正交）人确认摸路数据后，仍走既有 Q1–Q6 → 逆向（本版不改谓词）
```

### 0.6 一键补跑与清单结案（v1.2 钉死 · 边界）

| 维度 | 锁死约定 | 禁止 |
|------|----------|------|
| 主交互 | 缺口**只展示清单**；主操作=**一键补跑** | 把逐条补跑当主路径强依赖 |
| 调度 | 同叶 CDP **串行**；下一条必须在锁释放后启动 | 并行多 Job 抢 CDP |
| 不拦 | 单项启动失败/Job 失败/机制缺失 → 记跳过或失败不拦，继续下一条 | 单项异常取消整批并挡 L1/逆向 |
| 结案时机 | **批次全部终态后**写 `缺口清单结案.json` | 跑到一半宣称清单属实率 |
| 属实 | 有效补跑后仍 `prior_only`/未 verified → `confirmed_gap` | 未跑就标属实 |
| 清除 | 补跑后 `verified_ok` → `cleared`（首轮漏摸或清单过严） | 静默删真实层节点 |
| 未决 | 跳过/失败未有效验证 → `inconclusive` | 把未决算进属实率分母当「已证实」 |
| 与 L1 | 结案/覆盖率 **永不**改写 `qualified`；继续逆向仍只看 L1 | 用结案挡或放行逆向 |
| 与 AI | 默认批次不含 `ai_suggested`（`GAP_INCLUDE_AI=0`） | 建议层自动灌进一键队列冒充真实缺口 |
| 静默 autorun | `GAP_AUTORUN` 默认关；一键=**显式人操作** | 摸完自动开跑整批 |

**业务契合度**：补跑目标是**验证清单真伪与抬升摸路覆盖**，不是替代逆前取证；结案回答「清单里哪些仍是真缺口」，不回答「能否开逆向」。

---

## 1. 达标定义（DoD）

| # | 条件 | 不满足 = 未达标 |
|---|------|----------------|
| C1 | 真实层仅来自叶盘前置编译；无源 → empty/partial + missing_sources；**零静默捏造** | 凭空写入 from_prior |
| C2 | AI 建议层可增补，但必须 `origin=ai_suggested` + 出处/不足说明 + 置信度 | 建议与真源糊成一层 |
| C3 | 真实层节点在 Enrich 前后 **id/sources 不变** | AI 覆盖真源 |
| C4 | 分析/图谱范围 = **本叶** | 项目总图 |
| C5 | 交给 browser-use 的是**参考包**，不是逐步点击剧本；Brief 仍白名单 | 先验变缰绳 |
| C6 | Align/Gap/coverage 分母默认以真实层 `leaf_business` 为主；建议层单独「建议命中率」 | 用 AI 注水完整度 |
| C7 | **首轮摸路 completed 后必须落盘 GapSet**（可空但文件在）；真实层 `prior_only` 可调度 | 摸完无差异面 |
| C8 | FunctionMap\* 证据等级诚实；AI 未真机验证不得 `verified_ok` | 证据注水 |
| C9 | 兼容 Q1–Q6 / Brief / prior_compare；conflict 不改 `trace.success`；**CFM 覆盖率 ≠ L1.qualified** | 破坏上游或口径冒充 |
| C10 | 契约/实现无厂商 path、无业务专名硬编码 | 绑死某系统 |
| C11 | 本版只验收摸路完整度与差异可调度；下游逆向 Out | 范围漂移 |
| C12 | Compile **无 `R1/` 可跑**；有 `R1` 则叠加不覆盖先验主键语义 | 逆前被 R1 卡死 |
| C13 | Align 与 Q6 **共用** intent 归一词表；并允许 `step.phase∈{create,read,update,delete}` 在文本归一失败时回退 | 再次误杀「已发生的改」 |
| C14 | `field_allowlist` 进入 Compile 审计与参考包**字段提示**；**不得**单独把字段升为 `verified_ok` 能力 | 字段假验证 / 或继续无视真源字段表 |
| C15 | 开放缺口以**清单+一键补跑**为主路径；单项机制失败 **skipped_no_block** 不拦批次 | 无清单/无一批次/单项失败整批熔断 |
| C16 | 批次全终态必须落盘 **缺口清单结案**（属实/清除/未决 + 属实率）；不改 L1 | 无结案或结案改 qualified |

---

## 2. 边界（In / Out）

### 2.1 In

- 真实层 PriorMap 编译（结构化前置；`R1` 可选）  
- AI Enrich：缺失分析、高概率可能性补足、不足说明  
- 双层图谱落盘与分层展示  
- ExploreReferencePack → browser-use 识别参考  
- ObservedMap / Align / GapSet / Gap 短补跑  
- FunctionMap\* 与 prior_compare 兼容扩展摘要  
- 与 Brief / Q1–Q6 / 工作台接线（正交，不替代）  

### 2.2 Out

- 下游取证/逆向消费与结案  
- 人工逐步路径编辑器（可后话）  
- 用图谱免真机摸路或免 L1  
- 跨叶总图  
- **把 AI 建议静默写入真实层或标成已验证**  
- 替代 browser-use 主路径的其他浏览器 Agent 栈  
- 业务专名路由 / 厂商脚本  
- 用 `coverage_real` 替代 `qualify_leaf_l1` 开逆向  

### 2.3 「捏造」判定（操作定义）

| 行为 | 判定 |
|------|------|
| 程序从印证包/资源图/缺口台账/（可选）业务流编译真实节点 | 合法 |
| Agent 引用本叶说明文档原文，提出可能性节点并写不足说明 | 合法（建议层） |
| Agent 无片段出处提出能力 | **捏造 · 禁止入库** |
| 将 ai_suggested 改标为 from_prior | **捏造 · 禁止** |
| 将未真机验证节点标 verified_ok | **注水 · 禁止** |
| 仅因 CRUD 粗类 match 把细能力标 verified_ok | **假匹配 · 禁止** |

---

## 3. 双层图谱模型（核心）

### 3.1 两层定义

| 层 | `origin` | 含义 | 完整度角色 |
|----|----------|------|------------|
| **真实层** | `from_prior` | 前置结构化资料声明「本叶有这些能力/边」 | **主分母**（本叶业务完整度） |
| **建议层** | `ai_suggested` | Agent 判断「资料像缺、高概率应有」的可能性能力/边 | **单独统计**；默认可进补跑雷达，不算主分母 |

同一容器用 `origin` 区分；UI 必须分层着色/筛选。

### 3.2 不足说明（建议层强制字段）

每个 `ai_suggested` 节点必须含 `enrichment`：

| 字段 | 含义 |
|------|------|
| `gap_reason` | 相对真实层缺什么 |
| `rationale` | 为何高概率应补 |
| `confidence` | `0~1` 或 `high\|medium\|low` |
| `based_on[]` | `{rel_path, quote_span, channel}` —— **至少 1 条**叶盘内出处 |
| `suggested_edges[]` | 可选；无出处须标 `inferred` |
| `risks` | 误补风险（可选） |

### 3.3 ExploreReferencePack（交给 browser-use）

```text
ExploreReferencePack（投影，非逐步剧本）
├─ leaf_ref / object_key hints
├─ real_capabilities[]        # from_prior 摘要（id + display + role_in_flow + priority）
├─ suggested_capabilities[]   # ai_suggested 摘要（+ confidence + gap_reason）
├─ insufficiency_digest[]
├─ field_hints[]              # 来自 field_allowlist 的浅名（截断；只提示，不验证）
├─ open_gaps[]                # 对齐后才有；补跑轮次使用
└─ policy：allow_mutations / max_steps / phases …
```

投影规则：

1. **首跑**：real +（可选）高置信 suggested 的**短名单**；**禁止** edges→强制点击序列。  
2. **补跑**：每个 gap 只突出**一条**能力 + 一句不足说明/缺口原因。  
3. 密钥走 `credentials_ref`；`strip_secrets` 全覆盖。  
4. 落盘：`cfm/explore_reference.json`；Brief **只浅取** hints/短名单，超限截断并 `truncated=true`。

### 3.4 材料分层总图

```text
L0 叶盘前置
   结构化（逆前即可有）：印证包 / 资源图包 / 缺口台账 /（可选）捕获计划·报告
   结构化（可选叠加）：R1/business_flow.json · R1/business_flow_reference.json
   说明类（白名单）：规则 / 补充 / 注册类文档 / 叶 README 等
        │
        ├─程序──► 真实层 PriorMap + compile_report
        └─Agent─► 建议层（可能性 + 不足说明）
                │
                ▼
         ExploreReferencePack → browser-use 自由摸 / 补跑
                │
                ▼
         ObservedMap ⋈ Align → FunctionMap* + GapSet（立即）

L2 下游逆向：本版不展开；仍以 Q1–Q6 为逆前硬门禁
```

---

## 4. 叶盘路径约定

### 4.1 编译 / Enrich 输入（只读）

| 逻辑源 | 叶盘相对路径 | 逆前必需？ | 用途 |
|--------|--------------|------------|------|
| 印证包 | `先验/印证包/v1.json` | 建议有；无则记 missing | openapi 候选 → 真实层能力候选 |
| 资源图包 | `先验/资源图/v1/包.json` | 建议有；无则记 missing | `op_hints` / `field_allowlist` / coverage |
| 缺口台账 | `先验/资源图/v1/缺口台账.json` | 建议有；无则记 missing | required/optional/noop/lane → 分母与 Gap 优先级 |
| 业务流 | `R1/business_flow.json` | **否（可选）** | 有则叠加主链/旁路 role；无则不阻塞 Compile |
| 业务流参考 | `R1/business_flow_reference.json` | **否（可选）** | 同左；与 business_flow 去重合并 |
| 说明类资料 | 叶内白名单相对路径 | 否 | **仅** Enrich；不进真实层 |

**禁止**：项目级全库 SQL / 全量 OpenAPI 库直接灌本叶。须先有叶级切片。  
**禁止**：因缺少 `R1/` 而拒绝 Compile 或拒绝摸路。

### 4.2 输出（`browser_use/v1/能力图/`）

```text
{leaf}/browser_use/v1/
  explore_trace.json
  prior_compare.json
  能力图/
    真实层.json
    AI建议.json
    补足报告.json
    摸路参考.json
    观察.json
    对齐结果.json
    缺口清单.json              # 首轮 Align 后必须存在
    缺口补跑/{gap_id}.json
    缺口补跑批次.json
    缺口清单结案.json
    编译报告.json
```

> 目录与产物用直白中文名；`schema_version` 仍为英文机读键。

---

## 5. 核心对象与状态机

### 5.1 `capability_id`（确定性）

生成优先级（先到先定主键，后者只追加 `sources[]` / 补 `role_in_flow`）：

1. `资源图.op_hints[].op_id`（若存在）  
2. `缺口台账.ops[].op_id`  
3. 印证包 openapi candidate 的稳定 locator（`operation_id` 或规范化 title slug）  
4. 业务流 `nodes[]/side_ops[]` 的稳定 id（仅当文件存在）  
5. 建议层新点：`suggest:{hash(normalized_display + primary_source_rel_path)}`  

禁止：纯随机 UUID 作长期主键；禁止仅用自然语言 title 当主键。

### 5.2 真实层合并算法（Compile · 锁死）

```text
1) 枚举输入存在性 → compile_report.sources_present / missing_sources
2) 从 op_hints ∪ 台账 ops ∪ openapi candidates 建节点骨架（origin=from_prior）
3) 若存在 business_flow(_reference)：
     - 主链 nodes → role_in_flow=main_chain
     - side_ops → role_in_flow=side_op
     - 与已有 id 对齐则合并 sources；对不上则新建并标 source=R1*
4) 台账 noop=true → scope=infra_or_noise（可保留但不进主分母）
5) 台账 required → priority=required；optional → optional
6) field_allowlist → 写入 compile_report.field_allowlist_count + 参考包 field_hints
     （不生成 verified 能力；不进 coverage_real 分子分母）
7) sql/rules miss 等双状态 → 原样记入 compile_report.channel_status（禁止改写为 hit）
8) 校验：每个 from_prior 业务节点 sources 非空
9) compile_status：
     - empty：无任何可追溯能力节点
     - partial：缺关键源（如无印证包或无资源图）但仍有节点；或无 R1
     - full：先验结构化关键源齐（R1 仍可为 absent）
```

**主分母 `leaf_business`**：`origin=from_prior ∧ scope=leaf_business`。  
默认纳入：非 noop 的台账/op_hints/候选；业务流主链+旁路（若有）。  
**不纳入分母**：`infra_or_noise`、纯字段、纯会话/元数据且无本叶 object_key。

### 5.3 节点骨架

| 字段 | 真实层 | 建议层 |
|------|--------|--------|
| `capability_id` | 必填 | 必填 |
| `origin` | `from_prior` | `ai_suggested` |
| `display` | 有则填 | 必填 |
| `role_in_flow` | main_chain/side_op/hint_only | 常 hint_only 或建议 main/side（须说明） |
| `sources[]` | 必填 | 可空，改由 `enrichment.based_on[]` |
| `enrichment` | 无 | **必填** |
| `priority` | required/optional（台账） | 默认 optional；high 可抬升**手动**调度权 |
| `scope` | leaf_business / infra_or_noise | 噪声建议直接丢弃 |
| `evidence` | 仅 FunctionMap | 未验证前 ≤ hypothesized/attempted |

### 5.4 证据等级（FunctionMap）

```text
absent → hypothesized → seen → attempted
      → verified_ok | verified_fail | conflict | prior_unconfirmed
```

- `from_prior` / `ai_suggested` 未摸：`hypothesized`（UI 区分 AI）  
- **仅** `verified_ok` 计入主覆盖率分子  

\[
\mathrm{coverage_{real}} = \frac{\#\{c \mid origin=from\_prior \land scope=leaf\_business \land evidence=verified\_ok\}}{\#\{c \mid origin=from\_prior \land scope=leaf\_business\}}
\]

\[
\mathrm{hit_{ai}} = \frac{\#\{c \mid origin=ai\_suggested \land evidence=verified\_ok\}}{\#\{c \mid origin=ai\_suggested \land schedule\_eligible\}}
\]

### 5.5 Align 结果

| 结果 | 含义 | 动作 |
|------|------|------|
| `sync` | 点被观察 verified_ok | FunctionMap 印证 |
| `prior_only` | 真实层有、未验证 | **入 GapSet 主队列** |
| `suggest_only` | 仅建议层、未验证 | 次队列；默认手动 |
| `observed_only` | 观察有、两层皆无 | 记 FunctionMap；**不**回写真实层 |
| `conflict` | 互斥 | 诚实点名；不改 `trace.success` |

### 5.6 观察挂接（防假匹配 · 锁死）

升 `verified_ok` **必须同时**：

1. 命中稳定 `capability_id` / `op_id`（或平台允许的等价映射表），**且**  
2. 存在成功 step（`ok=true`），**且**  
3. 非弱动作（打开菜单/仅查看入口等），**且**  
4. **禁止**：仅用 CRUD 粗类 match 批量把同叶细能力标 verified_ok  

意图识别顺序：

1. `normalize_step_intent(step.intent)`（**与 Q6 同函数/同词表**）  
2. 若仍非 CRUD 四枚举，且 `step.phase ∈ {create,read,update,delete}` → 采用 phase  
3. 词表最低扩充（平台常量，非业务专名）：`编辑|改为|改成|变更`→update；`新增|新建|保存(写)` 等与现网 Brief 映射对齐  

> **落地前置债（非 CFM 范围亦可先修）**：现网 Q6 词表过窄会导致「已改仍不合格」。CFM Align 不得重复该缺陷；建议与 Q6 共用修复（见附录 D）。

弱动作词表平台维护；命中则最高 `seen`/`attempted`。

### 5.7 GapSet（首轮必须可见）

首轮 `explore_trace.status=completed` 后，Align **同步**写：

- `能力图/缺口清单.json`  
- `能力图/对齐结果.json`  
- `能力图/观察.json`  
- 扩展 `prior_compare.json` 摘要（旧 intent/control 字段保留）

Gap 项最小字段：`gap_id`、`capability_id`、`origin`、`priority`、`align_result=prior_only|suggest_only`、`budget`、`schedule_state`。  

补跑优先级：`prior_only`+required → `prior_only`+optional →（仅开关打开时）高置信 `suggest_only`。  
轮次上限 ≤2；与主跑 **同 CDP 锁串行**。

### 5.8 一键补跑批次 + 清单结案（v1.2）

叶盘增量产物：

```text
能力图/缺口补跑批次.json   # batch_id · items[].state · project/node 续跑锚点
能力图/缺口补跑/{gap_id}.json
能力图/缺口清单结案.json   # 全终态后；属实/清除/未决
```

**批次状态机（单项）**：`pending → running → done|cleared|skipped_no_block|failed_no_block|blocked`  
**结案枚举**：

| verdict | 条件 | 业务读法 |
|---------|------|----------|
| `confirmed_gap` | 有效补跑后仍未 verified | 清单该项**属实** |
| `cleared` | 补跑后 verified | 首轮漏摸或清单过严 |
| `inconclusive` | 跳过/失败未有效验证 | **真伪未决**（不拦） |

属实率 = `confirmed_gap / (confirmed_gap + cleared)`（未决不进分母）。

---

## 6. 实现路径（分阶段流水线）

### 6.1 阶段 A · CFM-Compile（程序 · 真实层）

```text
compile_cfm_prior_map(leaf) -> prior_map(real), compile_report
```

**无 LLM 必须可跑通。** 无 `R1` → `partial` 合法。

### 6.2 阶段 B · CFM-Enrich（Agent · 建议层）

```text
enrich_cfm_suggestions(leaf, prior_map_real) -> ai_suggestions, enrich_report
```

输入：真实层全文 + 白名单说明类文本（截断预算）+ `compile_report.missing_sources`。  
后置机检：schema → 无出处丢弃 → 噪声丢弃 → 与真实层去重（同 id 只挂注释/建议边）→ 落盘。  
失败降级：建议层空；不挡摸路。

### 6.3 阶段 C · 参考包投影

```text
build_explore_reference(prior_real, ai_suggestions, gaps?=null) -> explore_reference.json
```

| env | 默认 | 含义 |
|-----|------|------|
| `ARW_BU_CFM_ENABLED` | 开 | Compile+Align |
| `ARW_BU_CFM_ENRICH_ENABLED` | 开 | Agent 建议层 |
| `ARW_BU_CFM_REF_INCLUDE_AI` | 开 | 参考包是否带建议层 |
| `ARW_BU_CFM_GAP_AUTORUN` | 关 | 静默自动补跑（≠ 人点一键） |
| `ARW_BU_CFM_GAP_INCLUDE_AI` | 关 | 建议层是否进入一键队列 |
| `ARW_BU_CFM_GAP_BATCH_MAX` | 24 | 单批次最多调度条数 |
| `ARW_BU_CFM_PROMOTE_AI` | 关 | 确认后升格真实层（本版可不实现） |
| `ARW_BU_CFM_WRITE_ON_SUMMARY` | 关 | 观察用 summary 是否允许刷新写 cfm（默认关，防 Tab「只读」语义破坏） |

### 6.4 阶段 D · 摸路 → Observe → Align → Gap

挂点：`phase_runner` 在 trace completed 之后（与 `write_prior_compare` 同生命周期）；**主写者=摸路完成路径**，不是 Tab 轮询。  

首跑自由；完成后**必须** Align+GapSet；补跑 hints 仅「本轮重点验证 {display}」。  
一键批次：CDP 锁**释放后**再启下一条；启动失败 → skip 不拦 → 结案。

### 6.5 阶段 E · 展示与确认

工作台最低展示：

- **全宽自适应布局**（禁止窄栏挤一边）；左：核验/L1/确认；右：结果条带 + 图谱 + 缺口  
- **业务链路图谱**（`summary.cfm.flow_graph`）：主链 / 旁路 / 其它；边来自真实层 edges  
- 补跑后 `cleared` / 批次 `cleared` 节点标 `from_gap_run` + 文案「补跑新增」并高亮  
- 真实层能力数 / 已验证数 / `coverage_real`  
- AI 建议数 / 高置信数 / `hit_ai`  
- **开放缺口清单** + **一键补跑**（批次进度）  
- **缺口清单结案**（属实/清除/未决/属实率）  
- **三口径分离文案**：`L1.qualified` ≠ `coverage_real` ≠ `hit_ai` ≠ 结案属实率

---

## 7. ObservedMap / GapSet / prior_compare

- **ObservedMap**：自 explore_trace 投影（events / controls / crud_coverage / normalized_intents）。  
- **GapSet**：见 §5.7。  
- **prior_compare**：保留 intent/control；新增 capability 项与  
  `summary.coverage_real` / `summary.ai_suggestion_count` / `summary.open_gaps` / `cfm_ref`；  
  **不改** `trace.success`。  
- 旧客户端可读：未知字段忽略。

---

## 8. 兼容性与稳定性

| 现网部件 | 关系 |
|----------|------|
| ExploreBrief | 保持白名单；可从 ReferencePack 浅取；**应补读 `field_allowlist` 作 controls/hints 源（截断）**——属 Brief 兼容修复，与 CFM 同口令批次可做 |
| Q1–Q6 | **谓词不变**；与 CFM 覆盖率正交；词表修复可共享 |
| prior_compare | 扩展摘要，旧字段可读 |
| phase_runner / Port | 复用；CFM 不插入逐步剧本 |
| CDP 锁 | 主跑与 Gap 串行 |
| 逆前 L1 | CFM **不得**改 `reverse_requires_l1` 语义 |
| Tab 只读 | 默认不在 summary 写 cfm（见开关） |

稳定性：增量落盘；Enrich 失败降级；Compile/Align 异常不阻断旧 L1 路径；幂等覆盖写建议层/GapSet。

---

## 9. 模块切分

| 模块 | 职责 | 落点 |
|------|------|------|
| CFM-Compile | 真实层合并算法 | `cfm_compile.py` |
| CFM-Enrich | Agent 建议层 + 机检 | `cfm_enrich.py` |
| CFM-RefPack | 参考包投影 | `cfm_reference.py` |
| CFM-Observe | trace→ObservedMap | `cfm_observe.py` |
| CFM-Align | Align+Gap+compare 扩展 | `cfm_align.py` |
| CFM-GapScheduler | 补跑 | `app/features/browser_explore` |
| IntentNorm（共享） | `normalize_step_intent` 词表 | 现有 `qualify.py`（Q6/Align/Brief 共用） |
| CFM-API / UI | summary 分层、手动补跑 | browser-explore / 工作台 |

---

## 10. 工作台节拍

```text
先验核验（Brief）
 → 编译真实层图谱（无 R1 也可）
 → Agent 查缺补漏（可关）
 → 组装参考包
 → 自由摸路
 → Align → GapSet 立即可见
 → 可选缺口补跑
 → 再 Align
 → 确认摸路数据
 →（正交）Q1–Q6 合格后继续逆向
```

---

## 11. 执行规划（口令后 · 分步可停机）

| WP | 内容 | 交付 | 依赖 |
|----|------|------|------|
| WP0 | 契约：prior / ai_suggestions / explore_reference / observed / function_map / gap_set + origin/enrichment + 弱动作词表 | schema + 读测 | 口令 |
| WP0.5 | **共享 intent 归一词表修复**（编辑/改为/改成 + phase 回退）+ Brief 读 `field_allowlist` | 单测：旧误杀样本变 update；expect_controls 非空（有 allowlist 时） | WP0 |
| WP1 | CFM-Compile（无 R1 可 partial；合并算法按 §5.2） | 单测：无源 empty；有源可追溯；字段不进分母 | WP0 |
| WP2 | CFM-Enrich + 机检 | 单测：不改真实层 sources；无 quote 丢弃 | WP1 |
| WP3 | ExploreReferencePack + Brief 浅取 | 单测：无逐步剧本字段；含 real/ai/field_hints | WP2 |
| WP4 | Observe + Align + **强制 GapSet** + compare 扩展 | 单测：首轮 completed→gap_set 存在；coverage_real 不含 AI；弱动作/CRUD 粗类不假升 | WP0.5+WP1 |
| WP5 | GapScheduler；AI gap 默认手动 | 单测：轮次上限；CDP 锁串行 | WP4 |
| WP6 | API summary 分层字段；默认不在 Tab summary 写 cfm | 契约测 | WP4–5 |
| WP7 | 工作台：真实 / AI / 不足说明 / gaps / 三口径 | FE 回归 | WP6 |
| WP8 | 任意真实叶验收（专名不进常量） | AC 纪要：差异可调度、假 match 消失 | WP7 |

节奏：WP0 契约评审 → 编码口令 → **先 WP0.5** → WP1… 停机验收。

---

## 12. 结构门禁

| 动作 | 门禁 |
|------|------|
| 本文档修订 | 已有目录内文件 · 允许 |
| `adapters/browser_use/cfm_*.py` | 已有目录内文件 · 允许 |
| 叶盘 `browser_use/v1/cfm/` | **须确认「可以创建叶内 cfm 目录」** |
| 新建仓库顶层 CFM 包 | **禁止** |

---

## 13. 验收 AC

| ID | 验证 |
|----|------|
| AC-CFM-01 | 无前置输入 → 真实层 empty，无 from_prior 业务节点 |
| AC-CFM-02 | 有结构化前置 → 真实层点数与 compile_report 对账 |
| AC-CFM-03 | Enrich 后真实层 sources/id 与 Enrich 前一致 |
| AC-CFM-04 | 无 quote 的 Agent 输出 100% 被机检丢弃 |
| AC-CFM-05 | ai_suggestions 均含 enrichment 四要素 |
| AC-CFM-06 | `coverage_real` 分母不含 ai_suggested |
| AC-CFM-07 | 参考包无逐步剧本；Brief 仍白名单 |
| AC-CFM-08 | prior_only 入 Gap；细能力缺失时不得仅因 CRUD 假全面 match |
| AC-CFM-09 | 弱动作不升 verified_ok |
| AC-CFM-10 | Gap 有上限；conflict 不改 trace.success |
| AC-CFM-11 | 关 Enrich 时主链仍可 Compile→摸路→Align |
| AC-CFM-12 | 无厂商 path / 业务专名硬编码 |
| AC-CFM-13 | **无 R1 时 Compile=partial 且可产出 PriorMap/参考包** |
| AC-CFM-14 | **摸路 completed 后 `cfm/gap_set.json` 必存在** |
| AC-CFM-15 | 文本「编辑…改为…」+ ok 或 `phase=update` → Align/Q6 归一为 update |
| AC-CFM-16 | 存在 `field_allowlist` 时 compile_report 计数 >0；字段不进 coverage 分子 |
| AC-CFM-17 | UI/API 同时暴露时，禁止用 coverage_real 冒充 L1.qualified |

---

## 14. 风险与对策

| 风险 | 对策 |
|------|------|
| AI 污染真源 | origin 分层；升格默认关；单测锁 sources |
| AI 幻觉 | based_on 强制；机检丢弃；不进主分母 |
| 建议过多拖垮补跑 | confidence 门槛；GAP_INCLUDE_AI 默认关；轮次≤2 |
| 参考包过长 | 截断 + truncated；只投影摘要 |
| 与 L1 口径混淆 | UI 三口径分离；AC-CFM-17 |
| Enrich 不稳 | 超时降级空建议层 |
| 密钥泄漏 | strip_secrets |
| 逆前无 R1 导致空图 | §5.2：先验为主；R1 可选 |
| intent 误杀再现 | WP0.5 + AC-CFM-15 |
| summary 写放大破坏 Tab 只读 | `WRITE_ON_SUMMARY` 默认关；主写在摸路完成路径 |
| CDP 三轨争用 | Gap 与主跑串行；不并行开 capture/REA |

---

## 15. 口令

审阅通过后发送：

`确认假说能力图与缺口补跑方案，可以开始`

口令前禁止改业务实现码。  
口令后：WP0 → WP0.5 → 确认可建叶内 `cfm/` → WP1…  

---

## 16. 本轮审核结论（意图 × 数据 × 方案 · 一次达标判定）

### 16.1 意图核对

| 意图 | v1.1.0 |
|------|--------|
| 边界清晰可控 | ✅ 双层/一叶/逆前不依赖 R1/不替代 L1/下游 Out |
| 功能合理且聪明 | ✅ 程序编真实分母 + AI 有出处补洞 + 程序对齐调度 |
| 结构扎实 | ✅ 合并算法、证据等级、Gap 强制落盘、WP/AC 齐全 |
| 平台级通用 | ✅ 正文无专名；附录仅抽象盘面 |
| 匹配精准可靠 | ✅ 禁 CRUD 假升；共享归一；字段不进验证分子 |
| 前置产出=指导性完整功能地图 | ✅ PriorMap + Enrich + FunctionMap\* |
| BU 立马捕捉差异并继续验证 | ✅ 首轮强制 GapSet + 补跑参考包 |

### 16.2 v1.0.1 不足 → 本版补齐

| 原不足 | 本版落点 |
|--------|----------|
| 未钉「无 R1 怎么办」 | §4.1 / §5.2 / C12 / AC-13 |
| 合并算法过虚 | §5.2 九步 |
| 未钉「摸完立刻有 Gap」 | C7 / §5.7 / AC-14 |
| 未钉 intent 误杀与 Align 同源 | C13 / §5.6 / WP0.5 / AC-15 |
| 未钉 field_allowlist 真源接线 | C14 / §3.3 / AC-16 |
| 假完整只有原则无强制验收 | AC-08/09/17 + 附录 D 对账 |
| 写盘竞态/Tab 只读 | §6.3 开关 + §8 |

### 16.3 最终判定

> **方案层：达标（可口令后按 WP 落地）**。  
> **实现层：尚未编码**；口令前禁止改业务码。  
> **现网主链：CFM 未上线前，仍存在「compare 粗 match / Brief 控件期望塌缩 / intent 归一误杀」**——由 WP0.5+CFM Align 消解，不靠再写原则。

---

## 附录 A · 结论核对清单

- [x] 真实层 / AI 建议层分层，真源不被覆盖  
- [x] AI 查缺补漏 + 不足说明 + 可能性节点  
- [x] 双层参考交给 BU（非枷锁）  
- [x] 程序编译/对齐；Agent Enrich/摸路  
- [x] 一叶一 SOP；下游逆向 Out；平台通用  
- [x] 无 R1 可 Compile；有 R1 可叠加  
- [x] 首轮 GapSet 强制；差异可调度  
- [x] 与 Q6 词表/防假 match/字段提示对齐  
- [x] WP/AC/风险/开关齐全  

---

## 附录 B · 从真实盘面抽象的平台缺口（无业务专名）

| # | 机读事实（抽象） | 含义 |
|---|------------------|------|
| G1 | 印证包候选数 ≫ prior_compare intent 条数 | 须升维 capability 图谱 |
| G2 | 资源图 op_hints 与印证包同量级；field_allowlist 数十 | 真实层多源合并；字段≠能力验证 |
| G3 | 缺口台账 ops 含 required/optional；可全 text_only | Gap 优先级；观察≠已绑定 |
| G4 | 业务流主链+旁路 < 接口候选全集，且常在 R1 | 逆前分母以先验为准；R1 可选叠加 |
| G5 | sql miss 与 sql_schema hit 可并存 | 双状态原样保留 |
| G6 | L1 可讨论合格同时 prior_compare=match 且细能力大量未对照 | 假完整 → coverage_real + GapSet |
| G7 | step 文案含弱动作 / 同义「编辑」 | 弱动作降级；归一词表 |
| G8 | Brief expect 硬截断且可能未读 field_allowlist | Brief 保持浅；CFM 持全图；Brief 补接线 |

---

## 附录 C · 与 UPSTREAM 关系

| UPSTREAM | 本方案 |
|----------|--------|
| U4 Brief 白名单 | 继承；参考包浅取；补 field_allowlist 接线 |
| U5 prior_compare | Align 摘要扩展；全图在 cfm/ |
| Q1–Q6 | 谓词不动；词表可共享修复 |
| 下游行为指引 | Out |
| 工作台顺序 | 核验 → Compile+Enrich → 摸路 → Align/清单 → 一键补跑 → 结案 →（正交）L1→逆向 |

---

## 附录 D · 验收叶抽象对账快照（可替换叶 · 专名不进常量）

> 仅证明「假完整」与「CFM 分母」的数量级关系；换叶复验同一结构。

| 指标（抽象） | 量级/状态 |
|--------------|-----------|
| openapi candidates | ~20+ |
| op_hints | 与 candidates 同量级 |
| field_allowlist | 数十 |
| 缺口台账 ops / required | 二十+ / 其中 required 个位数~十 |
| business_flow 主链 / side_ops（若有 R1） | 个位数 / 个位数 |
| 某次真机 trace steps / controls | 数十 / 十余 |
| prior_compare items（现网） | **个位数 CRUD intent**，可出现全 match |
| 合格 L1（某次） | 可因 intent 文案未归一而 Q6 失败，即使 step.phase 已是 update |

**平台推论**：现网用「数条 intent」即可 match，而先验能力点以十计 → CFM 必须以台账/op_hints 为分母，并在首轮 Align 列出 prior_only；否则 BU 无法「立马捕捉差异」。

---

## 附录 E · 审核印证循环记录（本轮）

| 轮次 | 动作 | 结果 |
|------|------|------|
| 1 | 对照基线+证据纪要+叶盘机读数审核 v1.0.1 | 发现 R1 硬依赖风险、Gap 非强制、词表/allowlist 未钉、合并算法虚 |
| 2 | 一次性补齐为 v1.1.0（§5.2/5.6/5.7、C12–14、WP0.5、AC-13–17、附录 D） | 意图清单 §16.1 全绿 |
| 3 | 回印：若按 v1.1.0 落地，现网「3 条 match vs 20+ ops」是否可破 | 是——分母升维 + 强制 GapSet；假升由 AC-08/09 锁死 |

---

**文档状态**：v1.1.0 **方案层一次达标**（审核→补齐→回印完成）；待口令后按 WP0→WP0.5→WP1… 编码。
