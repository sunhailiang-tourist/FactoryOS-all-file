# browser-use 上游打通与逆向硬门禁 · 功能开发技术文档（FD）

**版本**：FD-BU-UPSTREAM-**v1.0.2** · 2026-11-12 · **三轮全量对账封板**  
**相对 v1.0.1**：二轮闭合见附录 C。  
**三轮审核（对本版正文 × 策略 v1.0.3）**：按 §0–§9、U1–U7、AC-UP-01…09、附录 A/B 规范性条款逐条映射；**无新增规范性缺口**；按本文落码 = 1:1 执行策略。  
**策略真源**：[`browser-use上游打通与逆向硬门禁-平台落地方案-2026-11-12.md`](./browser-use上游打通与逆向硬门禁-平台落地方案-2026-11-12.md)（PLAT-BU-UPSTREAM-**v1.0.3**）  
**底座**：[`browser-use-Chrome自主摸路平台落地方案-2026-11-12.md`](./browser-use-Chrome自主摸路平台落地方案-2026-11-12.md)（PLAT-BU-v1.0.2 · Adapter/Port **已落地**，本 FD **沿用**）  
**本文角色**：策略 **无折扣**可编码规格；**1:1** 落码；冲突以策略为准，本文不得削减策略条款。  
**编码门禁**：授权前禁止改业务码。口令：`确认 browser-use 上游打通方案，可以开始`

### 通用性绝对门禁（≡策略正文）

1. 平台契约：**零**目标业务专名、零厂商 path、零「以某功能为例」的规范性条款。  
2. 一切判定挂 `leaf_ref` + 叶盘相对路径；验收叶可替换，**不得**写进核心常量。  
3. 真机某叶跑数仅可作独立验收纪要，**不得**回写进平台核心或本 FD 规范性章节。  
4. 仓库资料 → Browser-use：**白名单映射**；禁止整仓倾倒。  
5. 模块独立；上下游靠 **API / 契约文件 / 配置开关** 关联，禁止业务规则代码搅和。  
6. **不得**因本增强破坏：先验台→功能地图主链、资料库既有 Tab、SQL 识库、REA/逆向既有相位与结案语义（仅增加「逆前 L1 门禁」与指引挂载）。

**工程根**：

```text
docs/设计/agents-to-system-design/07-工程实现/后端-api/
docs/设计/agents-to-system-design/07-工程实现/前端-web/
```

---

## 0. 产品意图（钉死 · ≡策略 §0）

### 0.1 为何必须有真机 L1（≡策略 §0.1）

1. REA **不具备**自主摸出完整业务链的能力，只能执行已声明路径。  
2. 无真机摸路轨迹 → 对 REA 开逆向无有效行为输入。  
3. **开逆向前**该叶必须已有合格真机摸路轨迹——**不可跳过**；**不可**用 SQL / OpenAPI / 空目录顶替；**不可假绿**。  
4. 人工路径编辑器为**后话**（本版 Out）；主链不依赖人工路径。

### 0.2 主流程（≡策略 §0.2）

```text
先验工作台 → 功能地图     【主链不变，不改「下一步」改道】

功能地图 · 点击某功能叶「逆向」
  → 查仓库：该叶是否已有【合格 L1 · 真机 explore_trace】
      ├─ 有 → 转为 REA 可用行为指引 → 开始逆向（采 HAR/Binding 等 L2）
      └─ 无 → 进入 Browser-use 工作台
              （上游先验核验 → 真机摸路全流程 → 对比 → 入库）
              → 再转为 REA 行为指引 → 开始逆向
```

### 0.3 L1 对下游（≡策略 §0.4）

| 是 | 不是 |
|----|------|
| 开逆向时允许读 L1，转为 REA **行为指引** | 用 L1 标记清单 op=`captured` |
| 降低 Locate/乱点成本 | 代替 HAR / BindingStore / 黄金样例 |
| 门禁前置材料 | 「先验印证可免采证」（违反 Capture-first） |
| 覆盖摸路最低相位 + CRUD 终态 | 覆盖先验/OpenAPI/业务流**全量 op 清单** |

### 0.4 UI / kick（≡策略 §0.5–0.6）

- 资料库 Browser-use Tab = **只读观察**；工作台 = **唯一执行面**；地图仅点逆向做门禁。  
- 废止逆后自动 `kick_for_leaf`（默认关；仅显式 debug 开）；生产只允许**逆前**真机 L1。

---

## 1. 材料分层与达标（≡策略 §1 / §3）

### 1.1 L0 / L1 / L2（≡策略 §3）

```text
L0 先验：SQL / 功能识别 / OpenAPI / 规则与补充等
    → 白名单投影为 ExploreBrief（参考 + 对比期望）

L1 摸路：真机 explore_trace + handoff + prior_compare
    → 逆向硬前置；REA 行为指引源

L2 取证：HAR / Binding / scenario 金样
    → REA Capture-first；L1 不得免证、不得免结案
```

### 1.2 策略 DoD U1–U7 → 本 FD 强制交付（1:1）

| 策略 | 落码强制点 | 验收 |
|------|------------|------|
| **U1** | BE：无合格 L1 **不创建** `leaf_reverse` Job；FE：进/留在 Browser-use 工作台 | AC-UP-01 |
| **U2** | 开逆前 `ensure_behavior_guidance`；artifacts/payload 挂 `behavior_guidance_ref`（结构化 v1，非 dump） | AC-UP-02 |
| **U3** | 资料库 Browser-use Tab：项目→模块→功能只读浏览 L1 | AC-UP-03 |
| **U4** | ExploreBrief 白名单；锁单叶；无厂商 path 硬编码 | AC-UP-04 |
| **U5** | 摸路后写 `browser_use/v1/prior_compare.json`；`match/partial/conflict`；**冲突诚实点名**（`conflicts[]` 写明 expect vs found）；无可比 → `skipped`+原因 | AC-UP-03 + §13 U5 单测 |
| **U6** | 模块分表；`reverse_jobs` 只调 `qualify` / `behavior_guidance` API，不复制规则 | §3.2 / 代码审 |
| **U7** | 不破坏先验台→地图、规则/补充/网络材料、SQL 识库 | AC-UP-06 |

---

## 2. 边界 In / Out（≡策略 §2）

### 2.1 In（本 FD 必须交付）

- 叶级逆向硬门禁（Q1–Q6）  
- ExploreBrief 白名单组装  
- Browser-use 工作台产品流（核验→摸路→对比→入库→可继续逆向）  
- 资料库 Browser-use 观察 Tab + **叶级观察索引**（只读扫描叶盘合格态，**不另造第二真源**）  
- L1 → `rea_transfer/` 行为指引投影（升级 staging）  
- `prior_compare.json`  
- 废止逆后自动 kick（默认关）  
- 门禁可观测 API（满足 AC-UP-09「等价门禁探测」）

### 2.2 Out（本 FD 明确不做）

- 改写 REA 内核「自主摸路」能力叙事  
- 人工路径编辑器  
- 用 L1 免 HAR / 免结案 / 标 `captured`  
- Stagehand / Skyvern 主路径  
- 任一目标业务系统专属脚本 / 专名路由  
- 本版可不改 `adapters/rea` 消费逻辑（契约文件必须就位）

---

## 3. 总架构与爆破半径

### 3.1 数据流

```text
仓库叶盘先验（L0）
  │  ExploreBriefAssembler（白名单）
  ▼
BrowserExplore Port（已有 adapters/browser_use）
  │  真机摸路（沿用 PLAT-BU）
  ▼
leaf/browser_use/v1/
  explore_trace.json
  prior_compare.json
  rea_transfer/handoff.json   # bu.rea_handoff.v1
  │
  ├─ 资料库 Tab / leaves 索引（只读）
  │
功能地图「逆向」
  → GET L1 门禁 API（Q1–Q6）          【FE 层】
      ├─ 不合格 → 路由工作台（不 POST reverse）
      └─ 合格 → POST reverse
           → start_leaf_reverse 再次 qualify 【BE 层 · 不可只靠 FE】
           → ensure_behavior_guidance
           → create leaf_reverse → 既有 L2 管线
```

### 3.2 功能独立性（模块表 · ≡策略 §5）

| 模块 ID | 职责 | 输入 | 输出 | 禁止 |
|---------|------|------|------|------|
| **M-Gate** | `qualify_leaf_l1`（Q1–Q6） | 规范化 `leaf_dir` | `GateResult` | 只调旧 `business_full_success` 冒充 |
| **M-Brief** | ExploreBrief 白名单 | 项目配置 + 叶先验约定 | Brief（无密钥明文） | 整仓倾倒；厂商 if |
| **M-Compare** | 先验 vs 摸路 | Brief.expect_* + trace | `prior_compare.json` | conflict 改写摸路 success=false |
| **M-Handoff** | 行为指引投影 | 合格 trace | `rea_transfer/handoff.json` v1 | `adapters/rea` import workspace |
| **M-KickOff** | 逆后 kick 策略 | `ARW_BU_KICK_AFTER_REVERSE` | 默认跳过；开启则双写可观测 | 默认开踢 |
| **M-Path** | `normalize_leaf_dir` | 原始 path | realpath / 相对仓库根稳定路径 | 各模块各自拼 path |
| **M-API** | gate / summary / leaves / brief-preview | REST | JSON | controller 内写合格规则 |
| **M-FE-Tab** | 资料库观察 Tab | 观察 API | 只读 UI | Tab 内启动摸路 |
| **M-FE-Bench** | 工作台执行面 | project_id + 锁定叶 | 核验→跑→对比→继续逆向 | 改「下一步→地图」 |
| **M-FE-Map** | 逆向拦截 | gate API | 工作台或 reverse | 无 L1 仍 POST reverse |

### 3.3 准改 / 禁改

| 区域 | 可以 | 不可以 |
|------|------|--------|
| `adapters/browser_use/` | qualify、Brief、compare、handoff v1、脱敏、kick 开关、path 规范化 | SQL/OpenAPI 解析揉进 `phase_runner` 主循环 |
| `app/features/browser_explore/` | gate / summary / leaves / brief-preview | 实现摸路 Agent |
| `app/features/projects/reverse_jobs.py` | **创建 Job 前**门禁；kick 默认关；挂 `behavior_guidance_ref`；开启 kick 时**重写** report+payload | 新 phase；改 R2–R5 结案；L1→captured |
| `service.py` / controller | reverse 入口先门禁 | 生产默认后门绕过 gate |
| `warehouse/*` | 可只消费观察 API；默认**不改**既有 bundle zip 范围 | 执行 Job 塞进资料库导出主链 |
| `adapters/rea/**` | 本版可不改；将来只读 `rea_transfer/` | import workspace；免证写 binding |
| 前端 | Tab + 工作台 + 地图拦截 | 改先验台主链；搅乱三旧 Tab 数据源 |
| 单测 | `tmp_path` 夹具 | 硬编码真实业务叶绝对路径 |

### 3.4 回归锁（≡策略 U7 / §9）

| 既有能力 | 保护 |
|----------|------|
| 先验台 → 功能地图 | 不改该导航 |
| 网络材料 / 规则文档 / 补充资料 | 仅**插入** Browser-use Tab，数据源不变 |
| SQL 识库 / 资源图 / 印证包 | M-Brief **只读** |
| leaf_reverse 相位 / needs_human / 金样 | 门禁通过后语义不变 |
| BrowserExplore 可关 | `ARW_BROWSER_EXPLORE_ENABLED=0`：不可跑摸路；门禁仍查盘；无 L1 → **仍禁逆向**（工作台展示 infra/feature_off，**不许跳过门禁**） |
| PLAT-BU D5 | **产品修订**：生产路径开逆向硬依赖合格 L1；Adapter 单测仍可独立 |

---

## 4. 配置与开关（≡策略 §5 关联面）

| 键 | 默认 | 含义 |
|----|------|------|
| `ARW_BROWSER_EXPLORE_ENABLED` | 既有 | 摸路**执行**总开关 |
| `ARW_BROWSER_EXPLORE_MAX_STEPS` | 既有 | 预算 → Brief.`policy` |
| `ARW_BU_REVERSE_REQUIRES_L1` | **`1`** | 生产必须为 `1`。`0` **仅**自动化夹具/单测临时关闭；**禁止**作为生产「跳过门禁」手段（≡策略「不可跳过」） |
| `ARW_BU_KICK_AFTER_REVERSE` | **`0`** | `1` 才允许逆后 `kick_for_leaf`（debug）；开启必须双写 report+job payload（≡G13） |
| `ARW_BU_CREDENTIALS_REF` | 可选 | 指向 env 键组；禁止 password/api_key 入 Job/trace/handoff |
| `meta/browser_explore/{project_id}.json` | 既有 | Brief 优先；缺省回退 adapter env **键名引用** |

**关联原则**：`reverse_jobs` 只读开关 + 调用 `adapters.browser_use.qualify` / `behavior_guidance`；**禁止**复制 Q1–Q6 实现。

---

## 5. ExploreBrief（≡策略 §4 · 锁重点）

### 5.1 原则

1. 锁单叶。  
2. 只映射「锁叶导航 + 对比可验」。  
3. 有则映射、无则 `gaps[]`（Brief 本身不因缺先验失败）。  
4. **不**把 OpenAPI/SQL/规则全文倾倒进 Agent。  
5. 零密钥明文。

### 5.2 白名单（逻辑名 → Brief）

| Brief 字段 | 来源（逻辑） | 规则 | 不映射 |
|------------|--------------|------|--------|
| `leaf_ref` | path_names + artifact_root + **`node_id`（有则必带）** | 必填；≡策略 §4「path、node_id」 | — |
| `start_url` | 项目配置 → env `START_URL` | 单 URL | sitemap |
| `allowed_domains` | start_url host | 推导 | 域名表倾倒 |
| `credentials_ref` | 配置/env 键名 | 只存 ref | username/password 正文 |
| `hints[]` | 模块名、功能名；对象键若有则**一个**主键；可选动词≤5 | 截断去重 | OpenAPI 全量、SQL 全表、规则全文 |
| `expect_intents[]` | 印证包/资源图短标题 ∩ CRUD 语义 | ≤8 | 全量 op_id |
| `expect_controls[]` | 已暴露字段显示名 | ≤16 | 库表全列 |
| `policy.phases` | 固定 `enter/enumerate/crud` | ≡Q4 | 自定义相位名 |
| `policy.max_steps` 等 | env | 既有 | — |
| `compare_enabled` | 默认 true | — | — |

### 5.3 确定性 / 可选 Agent（≡策略 §4）

| 必须确定性 | 可选 Agent |
|------------|------------|
| 路径、白名单、门禁、入库、脱敏、kick 开关 | 模糊菜单文案、`prior_compare.summary` 自然语言（仍落机读枚举） |

### 5.4 落点

- `adapters/browser_use/explore_brief.py`  
- `port.start` / 工作台启动：先 Brief 再组 spec；持久化 Job / trace / handoff / 日志 **一律剥离** password、api_key（≡策略 §0.4 密钥红线；含 steps.locator 内明文）  
- 禁止在 `reverse_jobs` 组装 Brief  

---

## 6. 合格 L1（≡策略 §0.3 · Q1–Q6）

### 6.1 复合谓词（禁止旧函数冒充）

```text
qualified_l1(leaf_dir) :=
  Q1 存在 browser_use/v1/explore_trace.json
  ∧ Q2 validate_explore_trace(trace)==[]
       且 phases 为非空 list
       且（status=completed 时）validate 强制要求合法 phases   # 口令后补强 schemas.py
  ∧ Q3 business_full_success(trace)   # completed ∧ success=True
  ∧ Q4 phases 含 enter+enumerate+crud
       且各 ok=true 且 agent_status=completed
  ∧ Q5 真机产出（见 6.2）
  ∧ Q6 ∀ intent∈{read,create,update,delete}:
         ∃ step: step.intent 与枚举**全小写精确相等** ∧ step.ok is True
```

**假绿/顶替显式排除（≡策略 §0.1）**：仅有 SQL/OpenAPI/空 `browser_use/` / 无 trace → Q1 失败；夹具冒充 → Q5 失败；`success=true` 缺 phases/缺 CRUD 终态 → Q2/Q4/Q6 失败。**任何先验材料不得单独把 `qualified` 置 true**。

实现文件：`adapters/browser_use/qualify.py` → `qualify_leaf_l1(leaf_dir) -> GateResult`。

### 6.2 Q5 真机 vs 夹具（策略补强落码）

| 场景 | 规则 |
|------|------|
| **生产门禁**（reverse / 工作台「继续逆向」） | `browser.attached is True` **且** `trace.job_id` 能在 `meta/browser_explore/jobs/{job_id}.json` 解析到真实 Job，且 Job **无** `fixture=true` / `source=fixture` 标记 |
| **单测夹具** | 允许合成 trace；测试直接调 `qualified_l1(trace)` 内部纯函数或标记 fixture；**不得**用夹具 trace 让生产 reverse 变绿 |

### 6.3 soft hint vs 门禁

Job Agent 提示可放宽；**门禁只认 Q6 四类终态成功**（≡策略）。

### 6.4 GateResult

```json
{
  "schema_version": "bu.l1_gate.v1",
  "qualified": false,
  "reasons": ["Q6_missing_intent:delete"],
  "q_bits": {"Q1": true, "Q2": true, "Q3": true, "Q4": true, "Q5": true, "Q6": false},
  "explore_trace_ref": "browser_use/v1/explore_trace.json",
  "handoff_ref": "browser_use/v1/rea_transfer/handoff.json",
  "prior_compare_ref": "browser_use/v1/prior_compare.json",
  "redirect": "browser_explore_workbench"
}
```

`redirect`：供 FE/API 客户端执行 U1「进入工作台」（后端错误信封必须带上）。

### 6.5 HTTP（M-API）

| 方法 | 路径 | 行为 |
|------|------|------|
| GET | `/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/gate` | `normalize` → `qualify_leaf_l1` |
| GET | `/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/summary` | gate + trace/compare 摘要 |
| GET | `/api/v1/projects/{project_id}/browser-explore/leaves` | **叶级观察索引**：只读扫叶盘合格态摘要，**不另造第二真源** |
| GET | `/api/v1/projects/{project_id}/nodes/{node_id}/browser-explore/brief-preview` | 白名单 Brief + gaps（不落密钥） |

错误码：`ARW_BU_L1_NOT_QUALIFIED`（含 `reasons` + `redirect`）。

### 6.6 路径规范化（≡策略 §9）

`normalize_leaf_dir(path)`：`Path.resolve()`（或等价），拒绝对仓库根的逃逸；门禁/入库/索引共用，消除重复用户段等漂移。

---

## 7. 逆向硬门禁与 kick（≡策略 U1/U2/§0.6/G13）

### 7.1 双层门禁（FE + BE）

1. **FE（地图）**：点逆向 → `GET gate` → 不合格则路由工作台（**不** POST reverse）。  
2. **BE（强制）**：`start_leaf_reverse` / `create_and_run_leaf_reverse` **创建 Job 之前**再次 `qualify_leaf_l1`；不合格 → 抛 `ARW_BU_L1_NOT_QUALIFIED`，**不落** leaf_reverse 行。  

仅 FE 拦截不算达标（可被非 UI 客户端绕过）。

```text
if ARW_BU_REVERSE_REQUIRES_L1:   # 生产必须 true
  gate = qualify_leaf_l1(normalize_leaf_dir(leaf_dir))
  if not gate.qualified:
    raise ArwError(..., payload={reasons, redirect})
  ensure_behavior_guidance(leaf_dir)  # v1 handoff；幂等
  # payload/artifacts["behavior_guidance_ref"] = handoff 相对路径
run pipeline as today
```

### 7.2 逆后 kick

```text
if env_truthy(ARW_BU_KICK_AFTER_REVERSE):  # 默认 false
    artifacts["browser_explore"] = kick_for_leaf(...)
    重写 reports/reverse/{job_id}.json 与 jobs.payload   # 可观测
else:
    artifacts["browser_explore"] = {"skipped": true, "reason": "kick_after_reverse_disabled"}
    同样写入最终 report/payload（避免「无字段」歧义）
```

### 7.3 与 REA / L2

- handoff v1 就位；本版可不改 rea 代码。  
- 禁止 rea import workspace。  
- L1 不得标 `captured`、不得免 HAR/结案。

---

## 8. 行为指引投影（≡策略 §0.4 字段表）

### 8.1 `bu.rea_handoff.v1`（替换 v0 staging 达标态）

| 字段 | 必填 | 规则 |
|------|------|------|
| `schema_version` | 是 | `bu.rea_handoff.v1` |
| `explore_trace_ref` | 是 | 相对叶根 |
| `leaf_ref` / `phases` / `qualified` | 是 | `qualified` 必须为 true 才可作开逆指引；不合格禁止写 v1 冒充 |
| `nav_path_hints[]` | 是 | enter 语义摘录 + **稳定选择器策略**（role+name/文案等）；**禁止**易变 DOM id / GUID / nth-of-type 长链作主定位（≡策略 §0.4 / G14） |
| `controls_semantic[]` | 是 | name/role/稳定文本；易变 id 仅 `weak_ref` |
| `mutation_constraints[]` | 是 | 同 intent 失败→成功链 |
| `steps_projection` / `controls_projection` | 可选 | dump 非主消费面 |
| `notes` | 否 | 禁止「staging only…」作为达标文案 |

摸路 **Q1–Q6 全部通过后**才写/覆盖为 v1 且 `qualified=true`；开逆前 `ensure_*`。  
若摸路结束但未合格：允许不写 handoff，或写明确 `qualified=false` / 非开逆用草稿；**禁止**用 v0 staging 文案或 v1+`qualified=true` 冒充达标。更新 `handoff.schema.json`。

---

## 9. 先验对比（≡策略 U5）

路径：`{leaf}/browser_use/v1/prior_compare.json`

```json
{
  "schema_version": "bu.prior_compare.v1",
  "leaf_ref": {},
  "status": "match|partial|conflict|skipped",
  "items": [
    {"kind": "intent|control", "expect": "...", "found": true, "verdict": "match|partial|conflict|missing"}
  ],
  "conflicts": [],
  "skipped_reason": null
}
```

- 无 expect → `skipped` + reason。  
- 在摸路 `status=completed` 后落盘（与是否最终 Q6 合格可分离：先诚实对比；开逆仍看 Q1–Q6）。  
- **冲突诚实点名（≡策略 U5）**：凡 `verdict=conflict` 或进入 `conflicts[]` 的项，必须写清 `expect`、`found`（或 missing）、冲突说明字符串；禁止只给笼统 `status=conflict` 无条目。  
- **不**因 conflict 把已完成摸路改 `success=false`。  
- 工作台 + 资料库 Tab 只读展示。

---

## 10. 前端（≡策略 §6）

### 10.1 资料库 Tab

顺序：`网络材料` | `规则文档` | **`Browser-use`** | `补充资料`  
横向树项目→模块→功能；`summary` 只读；**禁止**启动 Job。

### 10.2 工作台

入参：`project_id` + 锁定功能叶。  
步骤顺序（≡策略 §0.2 / §0.5 / §6，钉死）：  
**先验核验 → 启动摸路 → 进度 → 对比 → 合格入库 →「继续逆向」/可逆向**。  

**合格入库定义（平台语义）**：该叶 `explore_trace` + `prior_compare` +（若 Q1–Q6 通过）v1 handoff 已落盘，且观察索引/`summary` 可读到合格态；**不**另建独立业务库表当真源。  

另：Infra/feature_off 诚实展示；**仍不许跳过门禁开逆向**（≡策略 §9）。

### 10.3 功能地图

仅「逆向」前置 gate；成功则带指引开逆向；不改「下一步」。

---

## 11. 落码顺序（强制）

| 序 | 包 | 内容 | 退出 |
|----|----|------|------|
| S0 | 契约 | `qualify`+Q5、`normalize_leaf_dir`、handoff v1 schema、prior_compare schema、schemas phases 补强 | 单测绿 |
| S1 | M-Brief | 白名单 + Job 脱敏 | AC-UP-04 |
| S2 | M-Handoff + M-Compare | 成功路径投影/对比 | 三文件夹具 |
| S3 | M-KickOff | 默认关；开则双写 | AC-UP-05 |
| S4 | M-API + 逆前门禁 | gate/summary/leaves/brief-preview；reverse 双层 | AC-UP-01/02/07/09 |
| S5 | M-FE | Tab + 工作台 + 地图 | AC-UP-03/06 |
| S6 | 回归 | 主链与三旧 Tab、既有 browser_explore 测 | U7 / AC-UP-06 |
| S7 | 透析增强（**建议非阻断**） | full_flow 增 L1 节点；脚本 env 注入叶 | 加强 AC-UP-09 可观测；**DoD 不依赖 S7**（gate API 已满足「等价门禁探测」） |

---

## 12. 准改文件清单

### 12.1 新增

- `adapters/browser_use/qualify.py`  
- `adapters/browser_use/explore_brief.py`  
- `adapters/browser_use/prior_compare.py`  
- `adapters/browser_use/behavior_guidance.py`（或扩展 `transfer_staging.py`）  
- `adapters/browser_use/paths.py`（`normalize_leaf_dir`）  
- `tests/test_bu_upstream_gate_brief_handoff.py`

### 12.2 修改

- `schemas.py` · `transfer_staging.py` · `handoff.schema.json` · `port.py` · `phase_runner.py` / trace 成功钩子 · `config.py`  
- `app/features/browser_explore/controller.py` + `service.py`  
- `app/features/projects/service.py` · `reverse_jobs.py`  
- 前端：资料库 Tab、工作台路由、地图逆向拦截  

### 12.3 不改

- REA 执行内核 / scenario 主路径（本版）  
- 金样软硬分级、印证包写入  
- 先验台主链导航  
- 默认 warehouse bundle 范围（除非另开需求）  

---

## 13. AC 映射（≡策略 §7 · 全覆盖）

| AC | 强制验证 |
|----|----------|
| AC-UP-01 | BE：无合格 → 无 leaf_reverse Job + `ARW_BU_L1_NOT_QUALIFIED`+`redirect`；FE：进工作台 |
| AC-UP-02 | 合格 → 可开逆向；`behavior_guidance_ref`；handoff v1 字段齐（非仅 dump） |
| AC-UP-03 | Tab/API：可见 trace 与 `prior_compare` 摘要（含 skipped/conflict 展示） |
| AC-UP-03b / U5 单测 | `prior_compare`：无 expect→skipped+reason；有冲突→`conflicts[]` 诚实点名；路径固定 `browser_use/v1/prior_compare.json` |
| AC-UP-04 | Brief 白名单；`leaf_ref` 含 node_id（有则）；无厂商硬编码 path；Job/**trace**/handoff 无 password/api_key |
| AC-UP-05 | 默认不 kick；`ARW_BU_KICK_AFTER_REVERSE=1` 才 kick 且 report+payload 可见 |
| AC-UP-06 | 先验台→地图、规则/补充/网络材料回归不坏 |
| AC-UP-07 | 仅 success 缺 phases / 缺某 CRUD 终态 → `qualified=false` |
| AC-UP-08 | handoff 含 `nav_path_hints`+`mutation_constraints`；主定位语义化，禁 GUID/易变 id 唯一依据 |
| AC-UP-09 | **gate API**（或透析节点）可读合格与否；与 AC-UP-01 对账（无合格不建 Job） |

夹具一律 `tmp_path`；禁止真实业务叶路径进单测。

---

## 14. 风险对策落码（≡策略 §9）

| 风险 | 落码 |
|------|------|
| 无 CDP/LLM 开不了逆向 | 工作台 `infra_*` / feature_off 文案；**门禁仍不可跳过** |
| 合格口径放水 | 仅 `qualify_leaf_l1`；禁旧函数冒充；Q5 拒 fixture |
| 双通道摸路 | kick 默认关 |
| Tab/工作台混 | Tab 只读 / 工作台执行 |
| 易变 DOM id | handoff 语义字段 |
| 路径漂移 | `normalize_leaf_dir` |
| 业务叶写死 | 零专名常量；透析脚本 env 注入（S7） |

---

## 15. DoD（编码完成 · 闭合 U1–U7 + AC）

1. S0–S6 完成；§13 全部 AC 测试/验收绿。  
2. 生产默认：`ARW_BU_REVERSE_REQUIRES_L1=1`，`ARW_BU_KICK_AFTER_REVERSE=0`。  
3. 合格摸路叶盘具备：`explore_trace.json` + `prior_compare.json` + `rea_transfer/handoff.json`（v1）。  
4. U1–U7 均有对应用例或回归证据。  
5. 先验台→地图、三旧 Tab 不坏；零业务专名进核心。  

---

## 16. 口令

`确认 browser-use 上游打通方案，可以开始`  

口令前禁止改业务实现码。

---

## 附录 A · 策略 ↔ FD 1:1 追溯矩阵（审核用）

| 策略条款 | FD 落点 | 状态 |
|----------|---------|------|
| 通用性绝对门禁 | 文首 | ✅ |
| §0.1 为何 L1 / 禁跳过禁顶替禁假绿 | §0.1 | ✅ |
| §0.2 主流程 | §0.2 / §3.1 / §10 | ✅ |
| §0.3 Q1–Q6 | §6.1–6.3 | ✅ |
| §0.3 soft hint vs 门禁 | §6.3 | ✅ |
| §0.4 是/不是表 | §0.3 | ✅ |
| §0.4 行为指引字段 | §8 | ✅ |
| §0.4 密钥红线 | §4 / §5.1 / AC-UP-04 | ✅ |
| §0.5 UI 三面 | §0.4 / §10 | ✅ |
| §0.6 废止 kick | §7.2 / AC-UP-05 | ✅ |
| §1 U1–U7 | §1.2 / §15 | ✅ |
| §2.1 In | §2.1 | ✅ |
| §2.2 Out | §2.2 | ✅ |
| §3 L0/L1/L2 | §1.1 | ✅ |
| §4 ExploreBrief | §5 | ✅ |
| §5 模块/契约关联 | §3.2 / §4 | ✅ |
| §5 禁 rea import workspace | §7.3 | ✅ |
| §6 前端 | §10 | ✅ |
| §7 AC-UP-01…09 | §13 | ✅ |
| §8 沿用 Adapter；修订 D5；升级 handoff | §3.4 / 底座声明 / §8 | ✅ |
| §9 风险 | §14 | ✅ |
| 附录 B G1–G9 | Q/U/AC 对应章 | ✅ |
| G10/G11 门禁可观测 + 逆前强制 | §6.5 / §7.1 / AC-UP-09 | ✅ |
| G12 L1≠全量 op / 不顶 L2 | §0.3 / §1.1 | ✅ |
| G13 kick 可观测 | §7.2 | ✅ |
| G14 语义定位 | §8 / AC-UP-08 | ✅ |
| G15 验收无硬编码叶 | §13 夹具纪律 / S7 | ✅ |
| 策略附录 A 结论清单 | §15 + 本矩阵 | ✅ |
| 策略附录 B.3 验收纪律 | §13 夹具；S7 可选增强 | ✅ |

## 附录 B · v1.0.0 → v1.0.1 对账缺口清单（已闭合）

| # | 原缺口 | 闭合方式 |
|---|--------|----------|
| 1 | Q5 未区分生产真机 vs 夹具 | §6.2 |
| 2 | U1–U7 未在 FD DoD 显式 1:1 | §1.2 / §15 |
| 3 | 策略 §2 Out 未完整抄入 | §2.2 |
| 4 | L0/L1/L2 分层未独立成章 | §1.1 |
| 5 | leaf 路径规范化缺失 | §6.6 / M-Path |
| 6 | U1「进工作台」仅 BE 抛错、信封无 redirect | §6.4 / §7.1 / AC-UP-01 |
| 7 | 仅 FE 门禁可被 API 绕过 | §7.1 双层强制 |
| 8 | Brief 预览在模块表有、HTTP 表无 | §6.5 |
| 9 | `gate` vs `qualify` 命名漂移 | 统一 `qualify.py` |
| 10 | S7「建议」与 AC-UP-09「必达」冲突 | gate API=必达；S7=增强 |
| 11 | `ARW_BU_REVERSE_REQUIRES_L1=0` 易被读成可跳过 | §4 禁止生产跳过 |
| 12 | 策略 §0.1 / §9 未完整落码 | §0.1 / §14 |
| 13 | 追溯矩阵过粗 | 附录 A 全表 |
| 14 | kick 关闭时 artifacts 仍可能「无字段」 | §7.2 else 分支显式 skipped 并落盘 |

## 附录 C · v1.0.1 → v1.0.2 二轮对账缺口（已闭合）

| # | 暴露问题 | 证据 | 闭合 |
|---|----------|------|------|
| C1 | 策略 §0.5 工作台步骤顺序与 §0.2/§6 不一致 | §0.5 曾写「入库、对比摘要」 | 策略 §0.5 已改为与 §0.2/§6 同序；FD §10.2 钉死该序 |
| C2 | Brief `leaf_ref` 未强制 `node_id` | 策略 §4「path、node_id」 | §5.2 |
| C3 | U5「冲突诚实点名」未写成落码强制 | 策略 §1 U5 | §1.2 / §9 / AC-UP-03b |
| C4 | 「稳定选择器策略」未进 handoff 规则 | 策略 §0.4 nav 来源 | §8.1 |
| C5 | 密钥红线未扩到 trace/日志/locator | 策略 §0.4 禁止 Job/handoff/**日志** | §5.4 / AC-UP-04 |
| C6 | 「合格入库」语义含糊 | 策略多处「入库」 | §10.2 定义=叶盘产物+索引可见 |
| C7 | 不合格时 handoff 与 v1/`qualified=true` 边界不清 | 策略开逆指引须合格 | §8.1 |
| C8 | 假绿/SQL·OpenAPI 顶替仅隐含 | 策略 §0.1 | §6.1 显式排除段 |
| C9 | U6 验收落点误写 §2 | FD v1.0.1 §1.2 | 改为 §3.2 |
| C10 | 「不另造第二真源」字面未落入 FD | 策略 §2.1 | §2.1 / §6.5 leaves |
| C11 | Q6 intent 匹配规则未钉大小写 | 策略枚举 | §6.1 全小写精确相等 |

## 附录 D · 三轮封板结论

对策略 v1.0.3 全部规范性约定（通用性门禁、§0.1–0.6、U1–U7、§2 In/Out、§3 分层、§4 Brief、§5 关联、§6 前端、AC-UP-01…09、§8 D5/handoff 升级、§9 风险、附录 B 已吸收条款）与 FD v1.0.2 正文逐条核对：

- **结论**：无残留规范性缺失；无策略外加戏条款需删。  
- **落码指令**：严格按 FD v1.0.2 的 S0–S6 + §13 AC 执行即可 1:1 兑现策略。  
