# browser-use 上游打通与逆向硬门禁 · 平台落地方案

**版本**：落地-PLAT-BU-UPSTREAM-**v1.0.3** · 2026-11-12  
**性质**：可执行**平台通用**落地方案（**先审后码 · 未收口令禁止改业务码**）  
**口令（待发）**：`确认 browser-use 上游打通方案，可以开始`  
**编码规格（1:1 落码）**：[`browser-use上游打通与逆向硬门禁-功能开发技术文档-FD-v1.0-2026-11-12.md`](./browser-use上游打通与逆向硬门禁-功能开发技术文档-FD-v1.0-2026-11-12.md)（FD-BU-UPSTREAM-**v1.0.2** · **三轮全量对账封板**）  
**沟通结论真源**：本对话「先验 → Browser-use 真机 L1 → 叶级逆向硬门禁 → REA 行为指引」系列确认  
**关联已落地**：`browser-use-Chrome自主摸路平台落地方案-2026-11-12.md`（PLAT-BU-v1.0.2 · Adapter/Port/真机摸路）  
**关联演进（摸路完整度 · 本版之后）**：[`browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md`](./browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md)（PLAT-BU-CFM-**v1.0.1** · 真源层+AI 建议层 / Align / Gap；**不替代**本文件 Q1–Q6）  
**现网基线全覆盖（免重复全读）**：[`browser-use与逆前L1全链路-现网基线全覆盖参考与CFM对照判定-2026-11-13.md`](./browser-use与逆前L1全链路-现网基线全覆盖参考与CFM对照判定-2026-11-13.md)  

### 通用性绝对门禁（正文级）

1. 本文件是**平台契约**，不以任一目标业务系统、模块、功能叶定义能力边界。  
2. 正文 **零** 目标业务专名、零厂商路径、零「以某功能为例」的规范性条款。  
3. 真机某叶的跑数只可用于**独立验收/机读纪要**（非本方案正文）；验收叶可替换，**不得**回写进平台核心硬编码或本方案规范性章节。  
4. 工程挂载一律按：项目 → 模块 → **功能叶**（`leaf_ref`）抽象；一切判定挂在叶盘契约路径上。

**工程挂载（口令后）**：  
- 后端：`adapters/browser_use` · ExploreBrief · **合格 L1 复合判定** · 逆向门禁 ·（废止逆后 kick） · 行为指引投影 · 对比报告  
- 前端：先验资料库 Browser-use Tab · Browser-use 工作台 · 功能地图「逆向」拦截  

---

## 0. 沟通结论（无歧义钉死）

### 0.1 为什么必须有真机 Browser-use 数据

1. REA **不具备**在页面上自主摸出完整业务链的能力，只能执行**已声明路径**。  
2. 没有真机摸路轨迹，对 REA 开逆向 **没有有效行为输入**，下一步无意义。  
3. 因此：**开逆向前，该功能叶必须已有一份真机跑出的合格摸路轨迹**——不可跳过、不可用 SQL/OpenAPI/空目录顶替、不可假绿。  
4. 人手工沉淀执行路径是**后话**；本版主链不依赖人工路径。

### 0.2 主流程（产品顺序 · 与现网兼容）

```text
先验工作台 → 功能地图     【主流程不变，不改「下一步」改道】

功能地图 · 点击某功能叶「逆向」
  → 查仓库：该叶是否已有【合格 L1 · 真机 explore_trace】
      ├─ 有 → 转为 REA 可用行为指引 → 开始逆向（采 HAR/Binding 等 L2）
      └─ 无 → 进入 Browser-use 工作台
              （上游先验核验 → 真机摸路全流程 → 对比 → 入库）
              → 再转为 REA 行为指引 → 开始逆向
```

### 0.3 合格 L1（零歧义 · 复合判定）

同时满足才算「该叶仓库里有可用 Browser-use 数据」。  
**注意**：现网 `business_full_success(trace)` **仅**查 `status=completed ∧ success=True`，**不查** `phases`；生产门禁必须用下方 **复合谓词**（不得单独复用旧函数冒充 Q1–Q6）。

| # | 条件 | 说明 |
|---|------|------|
| Q1 | 叶盘存在 `browser_use/v1/explore_trace.json` | 主产物 |
| Q2 | 通过平台 schema 校验，且 **强制含** `phases` 数组 | 现网 `validate_explore_trace` 未强制 phases → 口令后补强 |
| Q3 | `status=completed` 且 `success=True`（= 现网 `business_full_success`） | 禁止失败轨迹充当合格 |
| Q4 | 阶段齐全：`phases` 内 **enter + enumerate + crud** 均存在，且各自 `ok=true` 且 `agent_status=completed` | 「最低相位」= 这三段 |
| Q5 | 真机产出 | `browser.attached=true` 且来自真实 CDP Job；禁止夹具空壳冒充生产门禁 |
| Q6 | CRUD **意图终态**（在 `steps[]` 上机读） | 至少各有一次 **终态成功**：`intent∈{read,create,update,delete}` 且该 intent 存在 `ok=true` 的 step。允许中途失败后再试；**不得**仅凭 `phase.ok` 放行而实际缺某类终态成功 |

**阶段中文对照**：`enter`=进入 · `enumerate`=枚举 · `crud`=增删改查尝试。  
**与摸路 soft hint 对齐**：Job 提示里放宽口径仅作 Agent 提示；**门禁按 Q6 四类终态成功**，严于提示。

### 0.4 L1 对下游的含义（零歧义）

| 是 | 不是 |
|----|------|
| 开逆向时 **允许读** L1，转为 REA **行为指引**（先开哪、点哪、试过哪些写） | 用 L1 标记清单 op=`captured` |
| 降低 Locate/乱点成本 | 代替 HAR / BindingStore / 黄金样例 |
| 门禁前置材料 | 「先验印证可免采证」（违反 Capture-first） |
| 覆盖 **摸路最低相位 + CRUD 终态** | 覆盖该叶先验/OpenAPI/业务流的 **全量 op 清单** |

**行为指引投影（口令后必产 · 替换现网 staging 纯 dumps）** 最小字段（平台字段名，与具体业务无关）：

| 字段 | 来源 | 用途 |
|------|------|------|
| `leaf_ref` / `phases` / `qualified=true` | trace | 门禁与审计 |
| `nav_path_hints[]` | enter 步骤的语义摘录（文案/角色/稳定选择器策略） | 导航指引；**禁止**把易变 DOM 节点 id 当作主定位 |
| `controls_semantic[]` | controls_found 的 name/role/稳定文本 | 控件语义；易变节点 id 仅弱参考 |
| `mutation_constraints[]` | 同 intent 上「失败 step → 后续成功 step」的可机读约束链 | 写操作避坑（通用：先满足前置态再突变） |
| `explore_trace_ref` | 相对叶根路径 | 回指 |
| **禁止** | Job / handoff / 日志写入 password 或 api_key 明文；只用 `credentials_ref` | 密钥红线 |

### 0.5 UI / 归仓

| 面 | 职责 |
|----|------|
| 先验资料库 · 子 Tab **Browser-use**（插在「规则文档」与「补充资料」之间） | **只读观察**：横向树 项目→模块→功能；点功能看该叶 L1 |
| **Browser-use 工作台** | **执行**（顺序钉死，与 §0.2 / §6 一致）：先验核验 → 启动摸路 → 进度 → 对比 → 合格入库 →「继续逆向」/可逆向 |
| 功能地图 | 可进可看；**仅点逆向时**做叶级 L1 硬门禁 |

### 0.6 必须废止的现状行为

逆向管线收尾自动 `kick_for_leaf`（逆后再摸）与本方案 **时序冲突**。  
口令后：**废止或降级为显式调试开关（默认关）**；生产路径只允许 **逆前** 真机 L1。

---

## 1. 达标定义（DoD）

| # | 条件 | 不满足 = 未达标 |
|---|------|----------------|
| U1 | 点逆向时：无合格 L1 → 不得启动逆向 Job，须进入/停留 Browser-use 工作台 | 无轨迹仍开拆 |
| U2 | 有合格 L1 → 逆向启动前生成/挂载 **REA 行为指引包**（结构化投影，非 steps 原样 dump） | 有轨迹但不喂 REA |
| U3 | 资料库 Browser-use Tab：项目→模块→功能可浏览该叶 L1 | Tab 空壳或与执行搅在一起 |
| U4 | ExploreBrief：仓库先验按**白名单**映射为参考/对比期望；锁单功能叶 | 整仓倾倒或厂商路径写死核心 |
| U5 | 摸路后与先验对比落盘到叶盘 `browser_use/v1/prior_compare.json`（`match`/`partial`/`conflict`）；冲突诚实点名；无可比项时 `skipped`+原因 | 只跑不比 |
| U6 | 上下游靠契约/配置关联；不把 SQL/REA/摸路业务规则揉进同一模块 | 代码混淆 |
| U7 | 不破坏：先验台→地图主链、规则/补充/网络材料观察、SQL 识库等现网能力 | 回归坏主链 |

---

## 2. 边界（In / Out）

### 2.1 本方案负责（In）

- 叶级逆向硬门禁（查合格 L1 · Q1–Q6）  
- ExploreBrief 组装（先验白名单 → 参考 + 对比期望）  
- Browser-use 工作台产品流（核验→真机摸路→对比→入库）  
- 资料库 Browser-use 观察 Tab  
- L1 → REA **行为指引投影**（经 `rea_transfer/`，升级现网 staging dumps；REA 只读中转）  
- `prior_compare.json` 对比落盘  
- 废止逆后自动 kick  
- 资料库 Tab 用的叶级观察索引（只读扫描叶盘合格态，不另造第二真源）  

### 2.2 本方案不负责（Out）

- 改写 REA 内核「自主摸路」能力叙事（本版承认其无此能力）  
- 人工路径编辑器（后话）  
- 用 L1 免 HAR 结案  
- Stagehand/Skyvern 主路径  
- 任一目标业务系统的专属脚本/专名路由  

---

## 3. 材料分层

```text
L0 先验：SQL / 功能识别 / OpenAPI / 规则与补充等
    → 白名单投影为 ExploreBrief（参考 + 对比期望）

L1 摸路：真机 explore_trace + handoff + 对比报告
    → 逆向硬前置；REA 行为指引源

L2 取证：HAR / Binding / scenario 金样
    → REA Capture-first；L1 不得免证
```

---

## 4. ExploreBrief：先验映射原则（清晰 · 发挥价值）

**原则**：只映射「锁叶导航 + 对比可验」的重点；禁止整仓倾倒；禁止把某厂商对象模型写进平台核心。

| 映射项 | 典型来源（逻辑名） | 给 Browser-use |
|--------|-------------------|----------------|
| 叶定位 | 项目/模块/功能 path、node_id | `leaf_ref` |
| 入口 | 项目配置 / 环境 `START_URL` | `start_url` |
| 登录 | **仅**环境键名 / `credentials_ref`；禁止 password、api_key 写入 Job JSON、trace、handoff | `credentials_ref` |
| 导航线索 | 模块名、功能名、动词、对象键（仓库若已有则映射，无则省略） | `hints[]` |
| 对比期望 | 关键字段名、期望可见操作（印证包/资源图白名单抽取） | `expect_controls` / `expect_intents` → 供 `prior_compare.json` |
| 域名 | 从 start_url 推导 | `allowed_domains` |
| 预算 | `ARW_BROWSER_EXPLORE_MAX_STEPS` 等 | `policy` |

**确定性**：路径约定、锁叶、门禁、入库登记。  
**可选 Agent**：模糊菜单对齐、对比摘要文案——产出仍落契约字段，可机读复核。

---

## 5. 模块与关联方式（配置/契约 · 非代码搅和）

```text
┌─────────────────┐     ExploreBrief      ┌──────────────────────┐
│ 仓库 / resource  │ ───────────────────► │ BrowserExplore Port   │
│ map · 叶盘先验   │                      │ adapters/browser_use  │
└─────────────────┘                      └──────────┬───────────┘
                                                    │ 真机 L1
                                                    ▼
                                         leaf/browser_use/v1/
                                         + 资料库观察索引
                                                    │
功能地图「逆向」──门禁──► 有合格 L1？──无──► Browser-use 工作台
                           │有
                           ▼
                    rea_transfer 行为指引投影
                           ▼
                    leaf_reverse / REA drain（L2）
```

- **禁止**：在 `adapters/rea` 内直接 import 摸路私有 workspace。  
- **允许**：REA/逆向只读 `rea_transfer/` + 门禁 API「该叶 L1 是否合格」。

---

## 6. 前端要点

1. **Warehouse · 先验资料库**  
   - 子 Tab：`网络材料` | `规则文档` | **`Browser-use`** | `补充资料`  
   - Browser-use：横向树 项目→模块→功能；功能详情只读 L1。  

2. **Browser-use 工作台**（新页或专用壳）  
   - 入参：`project_id` + 锁定功能叶  
   - 步骤：先验核验 → 启动摸路 → 进度 → 对比 → 合格入库 →「继续逆向」。  

3. **功能地图**  
   - 点逆向：先门禁 API 查合格 L1；失败则路由工作台，成功则带指引开逆向。

---

## 7. 验收 AC（平台级 · 叶可替换）

验收时任选**任意真实功能叶**验证即可；AC 文本不绑定具体叶名。

| ID | 验证 |
|----|------|
| AC-UP-01 | 无合格 L1 点逆向 → 不创建 leaf_reverse Job，进入工作台 |
| AC-UP-02 | 有合格 L1（Q1–Q6）→ 可开逆向且请求侧可看到行为指引引用（非仅 steps dump） |
| AC-UP-03 | 资料库 Browser-use Tab 可浏览到该叶并展示 trace / `prior_compare` 摘要 |
| AC-UP-04 | ExploreBrief 仅含白名单字段；单测无厂商硬编码 path；Job 落盘无 password/api_key 明文 |
| AC-UP-05 | 默认关闭逆后 `kick_for_leaf`；开启须显式 debug 开关 |
| AC-UP-06 | 先验台→功能地图、规则/补充 Tab 回归不坏 |
| AC-UP-07 | 门禁 API 对「仅 `success=true` 但缺 phases / 缺某 CRUD 终态成功」的轨迹返回不合格 |
| AC-UP-08 | handoff 含 `nav_path_hints` + `mutation_constraints`；主定位用语义字段，易变节点 id / GUID 选择器不得作为唯一依据 |
| AC-UP-09 | 平台全量透析（或等价门禁探测）能读到「该叶 L1 合格与否」；无合格 L1 时逆向 Job 不得被创建（与 AC-UP-01 对账） |

---

## 8. 与 PLAT-BU-v1.0.2 的关系

| 条款 | 本版关系 |
|------|----------|
| Adapter / Port / 真机摸路 | **沿用**；上游编排建立其上 |
| D5「关掉摸路不影响逆向」 | **被本版修订**：生产路径下 **开逆向硬依赖合格 L1**；Adapter 仍可独立单测，但产品门禁不可关「无 L1 仍开拆」 |
| rea_transfer 只建仓 | **本版升级**：增加「行为指引投影」消费约定（仍不直抠 workspace） |

---

## 9. 风险

| 风险 | 对策 |
|------|------|
| 无 CDP/LLM → 永远开不了逆向 | 工作台诚实 `infra_*`；文案指导启浏览器调试口/配 Key；**仍不许跳过门禁** |
| 合格口径被放水 | Q1–Q6 复合机械校验；禁止夹具当生产门禁绿；禁止只用旧 `business_full_success` |
| 双通道摸路 | AC-UP-05 废止逆后 kick |
| Tab 与工作台职责混 | 观察只读 / 执行在工作台 |
| 把易变 DOM id 当指引 | 投影语义路径；易变 id 降级 |
| 叶路径解析漂移 | 门禁与入库统一规范化 `leaf_dir`（realpath / 稳定相对仓库根） |
| 用某一业务叶写死方案 | **禁止**；契约与实现只认 `leaf_ref` + 叶盘相对路径 |

---

## 10. 口令

审阅通过后，用户发送：

`确认 browser-use 上游打通方案，可以开始`

口令前：**禁止**改业务实现码；可保留本文档与索引更新。

---

## 附录 A · 结论核对清单

- [x] 主链：先验台→功能地图不变  
- [x] 硬门禁：点逆向、按叶、不可跳过  
- [x] 合格 L1：真机 + explore_trace + enter/enumerate/crud + Q1–Q6 复合判定  
- [x] L1→REA：仅行为指引，不顶 L2；指引须结构化（非 staging dump）  
- [x] UI：资料库 Tab + 工作台执行分离  
- [x] 废止逆后自动 kick  
- [x] 平台通用、契约关联、不破坏现网观察能力  
- [x] **方案正文不含目标业务专名；不以单一功能叶定义方案**  

---

## 附录 B · 从真机产物抽象出的平台缺口（无业务专名）

### B.1 摸路产物侧（可迁移）

| # | 平台级观测 | 写入正文的条款 |
|---|------------|----------------|
| G1 | 旧 `business_full_success` 不查 `phases` | Q2/Q4 + AC-UP-07 |
| G2 | `phase.ok=true` 时 steps 仍可失败 | Q6 |
| G3 | 同 intent 常有「失败→补前置→重试成功」 | `mutation_constraints[]` |
| G4 | 控件定位常含易变节点 id | AC-UP-08 语义优先 |
| G5 | 合格摸路后叶盘可无对比产物 | U5 → `prior_compare.json` |
| G6 | handoff 可为 staging dump 且未消费 | U2 结构化指引 DoD |
| G7 | L1 合格 ≠ 先验全量 op 已摸 | §0.4「不是全量 op」 |
| G8 | Job meta 可能写入密钥明文 | AC-UP-04 |
| G9 | 现网可先跑逆向、后跑摸路 | U1 + AC-UP-05 |

### B.2 平台全量透析侧（`arw.ci.full_flow_node_trace.v1` 最新跑数）

数据真源：工作区 `meta/ci_full_flow_node_trace/` 最新 trace（schema 自证）。  
该透析自述口径为 **样例叶 D1**（`overall=DOD_MET_SAMPLE_LEAF`，reason 含「仍非全项目所有叶」）——**不是**「项目下全部功能叶已扫完」。方案正文仍按任意叶契约设计；以下只抽平台缺口。

| # | 机读事实（字段级） | 对方案的含义 |
|---|-------------------|--------------|
| G10 | 节点仅有 N0…N9；**无**「逆前合格 L1 / explore_trace / handoff」观测项；全文无 `browser_use`/`explore_trace`/`kick` 字段 | 口令后须把门禁做成**可观测**：门禁 API +（建议）全量透析增补节点，否则 U1 无法被平台跑数证伪/证真 |
| G11 | 同日最新 full_capture 逆向 Job 可在**尚无成功摸路 Job**的时间窗内启动并跑完 drain（attempted/captured/deferred 有数） | **实证**现网未执行「无合格 L1 禁开逆向」→ U1/AC-UP-01 必要且未落地 |
| G12 | `attempted` 可远大于 `captured`；大量 op `locate_failed`→`deferred`；`job_status=needs_human`（缺 HAR/黄金等）可与 `g1_complete`/样例 DoD 并存 | L1 **不能**承诺抹平 locate/黄金/HAR；§0.4「不顶 L2」必须保持；指引只降 locate 成本 |
| G13 | 生产代码路径含逆后 `kick_for_leaf`；但最新数份 reverse **报告 JSON / Job payload** 中 `artifacts.browser_explore` 可缺失（报告先落盘、kick 后置） | AC-UP-05 废止 kick 时须同时理清**落盘时序/可观测性**，避免「代码有踢、盘面无痕」 |
| G14 | `locate_ok` 的 `locate_upgraded.selector` 可含长 GUID/nth-of-type | 与 AC-UP-08 同向：行为指引主字段须语义化，忌把易变 CSS 当唯一真源 |
| G15 | 全量透析脚本若把 leaf/project/node **写死在源码常量**，则「平台通用验收」自身不通用 | 验收编排须 env/`leaf_ref` 注入；**不得**把某叶写进平台核心或本方案正文 |

### B.3 验收纪律

任选一叶用同一套 Q1–Q6 / AC-UP-* 复验；叶名与路径不得进入平台实现常量。  
全量透析若升级：至少增加「L1 合格门禁」节点，并与逆向启动时序对账。
