# browser-use 与逆前 L1 全链路 · 现网基线全覆盖参考 + CFM 对照判定

**版本**：BASELINE-BU-L1-**v1.0.0** · 2026-11-13  
**性质**：**现网已实现**全覆盖基线真源（供后续改动免重复全仓阅读）+ 对 CFM 方案的可行性/边界判定  
**审查纪律**：对本基线声明范围内文件做**逐文件通读**（非抽检摘要）；结论只写代码/盘面实证  
**对照方案**：[`browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md`](./browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md)（PLAT-BU-CFM-**v1.0.1**）  
**真跑证据包（优先作迭代硬依据）**：[`browser-use与逆前L1-可验证研发迭代依据-证据包-2026-11-13.md`](./browser-use与逆前L1-可验证研发迭代依据-证据包-2026-11-13.md)（EVIDENCE-BU-L1-v1.0.0 · 340/6 + 真机预检 + 真叶 Q1–Q6）  
**关联已落地 FD/策略**：
- `browser-use-Chrome自主摸路平台落地方案-2026-11-12.md`（PLAT-BU）
- `browser-use上游打通与逆向硬门禁-平台落地方案-2026-11-12.md`（PLAT-BU-UPSTREAM）
- FD-BU-UPSTREAM-v1.0.2

---

## 0. 本轮意图锁死与审查范围（绝对门禁）

### 0.1 用户意图（严谨梳理 · 执行依据）

| # | 意图 | 本文件对应 |
|---|------|------------|
| I1 | 对**现有功能流程**做深度、全面回归 | §1–§11 业务流程 + 代码地图 + 时序 |
| I2 | **逐行审查**，不得抽检/随机/敷衍 | §2 文件级职责表；关键谓词原文级钉死 |
| I3 | 落地**项目全覆盖基线文档**，后续可不靠重跑全测+重读代码得知一切 | 本文 Part A |
| I4 | 文档落地后，基于基线分析对话意图 + CFM 方案可行性/通用性/可靠性/边界/破坏面 | 本文 Part B |
| I5 | 充分**数据分析对比**再出结论 | §12 盘面附录 + Part B 对照表 |

### 0.2 范围边界（防止「全仓幻觉」）

**本基线「项目」=** `docs/设计/agents-to-system-design/07-工程实现/` 内，与下列主链直接相关的**已实现**能力：

```text
先验资料台 → 功能地图 →（点逆向）→ Browser-use L1 摸路/门禁/工作台
                              → 合格后 leaf_reverse 启动 + handoff 中转
```

| 纳入（逐文件通读） | 不纳入逐行（仅登记接口面，避免假装读完） |
|--------------------|------------------------------------------|
| `adapters/browser_use/**` 全部 `.py`/schema/README | `adapters/rea/web_orchestrate.py`（~1910 行）取证内核全文 |
| `app/features/browser_explore/**` | `reverse_jobs.py` 中与 L1 **无关**的 R2–R5/黄金/HAR 业务全文 |
| `reverse_jobs.py` 中 L1/kick/handoff **全部命中块** | warehouse SQL 识库/菜单识别实现全文 |
| FE：Workbench / ObservePanel / PriorHub 挂载 / MapPage 逆向门禁分支 / 路由与 registry | MapPage 其余 1.8k 行 UI 布局细枝 |
| 两套 pytest：`test_bu_upstream_*` · `test_browser_explore_plat_bu` | 全仓其它无关测试 |

> **诚实声明**：`run_leaf_reverse_pipeline` 主体是逆向取证管线；本基线保证「逆前 L1 门禁与逆后 kick」接线无遗漏，**不**把 R0–R5 全算法写成可免读的真源——那部分仍以 REA/清单驱动 FD 为准。

### 0.3 工程根路径约定

| 逻辑名 | 相对路径（自 `agents-to-system-design/`） |
|--------|------------------------------------------|
| 后端 API | `07-工程实现/后端-api/` |
| 前端 | `07-工程实现/前端-web/` |
| 工作区叶盘 | `07-工程实现/工作区-workspace/项目组/{项目}/系统模块/{模块}/{功能}/` |
| Job meta | 工作区 `meta/browser_explore/jobs/` · `locks/` |

---

# Part A · 现网基线全覆盖参考

## 1. 产品业务流程（现网真实顺序）

### 1.1 主链（不变）

```text
先验资料台（PriorDesk / Warehouse 先验库）
  → 功能地图（MapPage）
      → 用户点功能叶「逆向」
          → FE ensureQualifiedL1：GET .../browser-explore/gate
              ├─ qualified≠true → navigate 摸路工作台（不建逆向 Job）
              └─ qualified=true → POST .../nodes/{id}/reverse
                    → BE create_and_run_leaf_reverse
                        → 若 ARW_BU_REVERSE_REQUIRES_L1（默认开）：
                            qualify_leaf_l1；不合格 → ARW_BU_L1_NOT_QUALIFIED（INSERT 前）
                            合格 → ensure_behavior_guidance → INSERT leaf_reverse → 跑管线
                        → 管线收尾：kick_after_reverse 默认关
```

### 1.2 Browser-use 工作台（唯一执行面）

```text
/projects/:id/browser-explore?node=
  先验核验（brief-preview）
  → 启动摸路（POST .../browser-explore/jobs）
  → 轮询 Job（GET /api/v1/browser-explore/jobs/{id}）
  → summary（gate + trace + prior_compare 摘要；见 §8 副作用）
  → 人点「确认数据」
  → 若 gate.qualified →「继续逆向」可点 → POST reverse
```

### 1.3 资料库 Browser-use Tab（只读）

`PriorHubPanel` 子 Tab「Browser-use」→ `BrowserUseObservePanel`：  
只调 `leaves` + `summary`；**不** start Job；文案明确执行面在工作台。

### 1.4 观察 vs 执行分离（已实现）

| 面 | 可做 | 不可做 |
|----|------|--------|
| 资料库 Tab | 看已摸路叶、gate/compare 摘要 | 启动摸路 |
| 工作台 | 核验、摸路、确认、继续逆向 | — |
| 功能地图 | 点逆向触发 gate / 开逆向 | 不直接跑摸路（无 L1 时跳工作台） |

---

## 2. 代码模块地图（逐文件）

### 2.1 `adapters/browser_use/`（适配器 · 全量）

| 文件 | 行量级 | 职责 | 关键入口 |
|------|--------|------|----------|
| `__init__.py` | ~32 | 导出 Port API | `start/status/cancel/fetch_artifact/kick_for_leaf` |
| `config.py` | ~447 | dotenv、开关、LLM/站点登录、merge_explore_spec、jobs/locks 路径 | `feature_enabled` · `reverse_requires_l1` · `kick_after_reverse_enabled` · `merge_explore_spec` |
| `errors.py` | ~89 | ExploreError 码与中文 humanize | 错误码枚举 |
| `paths.py` | ~28 | `normalize_leaf_dir`（realpath） | 门禁/Brief/对照统一叶根 |
| `schemas.py` | ~86 | Agent 子集 Pydantic；`validate_explore_trace`；`business_full_success` | Q2/Q3 基础 |
| `qualify.py` | ~273 | **Q1–Q6 唯一生产谓词**；intent 归一；gate JSON | `qualify_leaf_l1` · `normalize_step_intent` |
| `explore_brief.py` | ~220 | 白名单 Brief；密钥剥离；expect 截断抽取 | `assemble_explore_brief` · `brief_to_explore_spec` · `strip_secrets` |
| `prior_compare.py` | ~127 | 写 `prior_compare.json`；不改 trace.success | `write_prior_compare` |
| `behavior_guidance.py` | ~244 | 合格→结构化 handoff v1；不合格草稿 | `project_behavior_guidance` · `ensure_behavior_guidance` |
| `transfer_staging.py` | ~52 | 兼容旧名，委托 behavior_guidance | `stage_handoff` |
| `infra_gate.py` | ~96 | CDP + LLM HTTP 预检 | `preflight` |
| `session_broker.py` | ~190 | CDP 文件锁；`Browser(cdp_url)` | `CdpLease` · `build_browser` |
| `phase_runner.py` | ~395 | enter→enumerate→crud；限流切 Key；落盘 trace/compare/handoff | `run_explore` |
| `trace_writer.py` | ~89 | 组装/写 explore_trace | `assemble_trace` · `write_trace` |
| `port.py` | ~451 | Job 生命周期；子进程 worker；僵尸回收；kick_for_leaf | `start/status/cancel/fetch_artifact` |
| `job_worker.py` | ~207 | 独立进程执行 + 心跳 | `python -m adapters.browser_use.job_worker` |
| `rea_transfer/handoff.schema.json` | ~30 | handoff 字段契约 | schema |
| `rea_transfer/README.md` | — | 中转说明 | — |
| `README.md` | — | 适配器说明 | — |
| `.env.example` | — | 配置样例 | — |

### 2.2 `app/features/browser_explore/`

| 文件 | 职责 |
|------|------|
| `controller.py` | HTTP：jobs CRUD + gate/summary/brief-preview/leaves/按叶 start |
| `service.py` | 错误映射；叶路径只读解析；summary **会重写 compare+handoff**；leaves 扫盘 |
| `__init__.py` | 包标记 |

### 2.3 逆向接线（`reverse_jobs.py` 相关块）

| 位置（约） | 行为 |
|------------|------|
| `create_and_run_leaf_reverse` ~1627–1673 | **INSERT 前** `qualify_leaf_l1`；失败抛 `ARW_BU_L1_NOT_QUALIFIED` + redirect；成功 `ensure_behavior_guidance` 写入 payload |
| 管线收尾 ~1528–1558 | `kick_after_reverse_enabled()` 默认 False；开启才 `kick_for_leaf`，并回写 report artifacts |

### 2.4 前端

| 文件 | 职责 |
|------|------|
| `BrowserExploreWorkbenchPage.tsx` | 执行面状态机：gate/brief/job/summary/确认/继续逆向 |
| `BrowserUseObservePanel.tsx` | Tab 只读 leaves+summary |
| `PriorHubPanel.tsx` | Tab 挂载（网络/规则/**Browser-use**/补充） |
| `MapPage.tsx` | `ensureQualifiedL1` / `startReverse` / `ARW_BU_L1_NOT_QUALIFIED` 跳转 |
| `main.tsx` | 路由 `projects/:id/browser-explore` |
| `platform/registry.ts` | 登记 `project-browser-explore` |

---

## 3. 端到端时序（代码级）

### 3.1 摸路 Job

```text
FE/API start_explore_for_node
  → assemble_explore_brief → brief_to_explore_spec
  → port.start
       → feature_enabled / project enabled
       → merge_explore_spec（注入 start_url/credentials/llm/phases）
       → resolve_leaf_dir（可 mkdir 叶根）
       → infra preflight
       → 写 job.json（strip_secrets）
       → subprocess: job_worker <job_id>（start_new_session）
  → worker: run_explore
       → CdpLease.acquire → build_browser
       → phase loop: enter / enumerate / crud
            Agent(mode=ultrafast, output_model_schema=AgentExploreSubset)
       → strip_secrets(trace) → write_trace
       → if completed: write_prior_compare(expect from spec)
       → stage_handoff → behavior_guidance.project（require_qualified=False 路径）
       → lease.release
  → status API：读 job + 僵尸回收
```

### 3.2 逆前门禁

```text
Map/Workbench → POST reverse
  → create_and_run_leaf_reverse
       if reverse_requires_l1():
         normalize_leaf_dir(只读路径，避免不合格 mkdir R1…)
         gate = qualify_leaf_l1
         if not qualified: raise ARW_BU_L1_NOT_QUALIFIED（不 INSERT）
         capability_function_dir（此时才脚手架）
         ensure_behavior_guidance → behavior_guidance_ref
       INSERT jobs type=leaf_reverse
       run_leaf_reverse_pipeline(...)
```

---

## 4. 环境变量 / 开关（默认值 · 行为）

| 开关 | 默认 | 行为 |
|------|------|------|
| `ARW_BROWSER_EXPLORE_ENABLED` / `.env ENABLED` | **开** | `0/false` 才关；关则 start/kick skip |
| `ARW_BU_REVERSE_REQUIRES_L1` | **开** | 逆前硬门禁；测例可关 |
| `ARW_BU_KICK_AFTER_REVERSE` | **关** | 逆后自动摸路；开须显式 |
| `ARW_BU_GATE_ALLOW_FIXTURE` | 关 | 生产 Q5 拒夹具；测开 |
| `ARW_BROWSER_EXPLORE_CDP_URL` | `http://127.0.0.1:9222` | CDP |
| `ARW_BROWSER_EXPLORE_MAX_STEPS` | 120 | 每 phase 上限 |
| `ARW_BROWSER_EXPLORE_TIMEOUT_SEC` | 2400 | 每 phase 超时 |
| LLM：`LLM_MODEL`/`BASE_URL`/`API_KEY` + BAK_* | 适配器 `.env` | OpenAI 兼容；限流切池 |
| 站点：`TARGET_*` 或历史 `JINDIE_*` 别名 | `.env` | start_url/user/password；落盘须脱敏 |
| 项目覆盖 | `meta/browser_explore/{project_id}.json` | enabled/cdp/domains/max_steps/llm |

**钉版本**：`browser-use==1.0.2`（`PINNED_BROWSER_USE_VERSION`）。

---

## 5. 叶盘产物路径全集（browser_use 相关）

```text
{leaf}/
  先验/印证包/v1.json                 # Brief expect 源之一
  先验/资源图/v1/包.json              # controls / op_hints 源
  先验/资源图/v1/缺口台账.json        # （现网 BU 未直接调度）
  R1/business_flow.json               # （现网 Brief 未编译进 PriorMap）
  browser_use/v1/
    explore_trace.json                # L1 主产物 schema bu.explore.v1
    prior_compare.json                # bu.prior_compare.v1
    workspace/                        # Agent 工作区
    rea_transfer/
      handoff.json                    # bu.rea_handoff.v1
      README.md
meta/browser_explore/
  jobs/{job_id}.json · {job_id}.worker.log
  locks/{cdp}.lock
  {project_id}.json                   # 可选项目覆盖
```

---

## 6. 合格 L1：Q1–Q6 精确谓词（生产唯一）

实现：`qualify.qualify_trace` / `qualify_leaf_l1`。  
**禁止**单独用 `business_full_success` 冒充生产门禁。

| # | 谓词 |
|---|------|
| Q1 | 存在 `browser_use/v1/explore_trace.json` |
| Q2 | `validate_explore_trace` 无错 **且** `phases` 为非空 list；completed 强制 phases |
| Q3 | `status==completed` **且** `success is True` |
| Q4 | phases 含 `enter`/`enumerate`/`crud`，各自 `ok is True` 且 `agent_status==completed` |
| Q5 | `browser.attached is True`；生产拒 fixture（trace/job）；须有 job_id 且 job meta 非 fixture |
| Q6 | steps 中对 `read/create/update/delete` **各至少一条** `normalize_step_intent==该值` 且 `ok is True` |

`normalize_step_intent`：兼容「写-create」「读-查询」等中文 Agent 文案；**只映射不发明成功**。

Gate JSON：`bu.l1_gate.v1`，含 `reasons`/`reasons_zh`/`q_bits`/`redirect=browser_explore_workbench`。

---

## 7. ExploreBrief / prior_compare 真实能力上限

### 7.1 Brief（`assemble_explore_brief`）

| 字段 | 来源 | 上限/约束 |
|------|------|-----------|
| leaf_ref / start_url / domains | 地图+env | 缺则 gaps |
| credentials_ref | 环境键名 | **禁止** password 进 Brief 落盘 |
| hints | 模块/功能名 + object_key | ≤12 |
| expect_intents | 印证包 openapi summary ∩ CRUD 中文映射 | **≤8** |
| expect_controls | 资源图 field_labels/control_names/fields | **≤16** |
| policy.phases | 固定三相位 | — |
| gaps[] | 缺项列表 | 不阻断 start |

**未读入 Brief 的叶盘真源**：`R1/business_flow.json` 主链/旁路、资源图全量 op_hints、缺口台账 required 集——**现网对照面远小于先验面**（见 §12）。

### 7.2 prior_compare（`write_prior_compare`）

- 无比对期望 → `skipped` + `no_expect_intents_or_controls`
- intent：归一化后集合命中 → match/missing
- control：name 精确或子串
- status：`match|partial|conflict|skipped`
- **铁律**：不修改 `explore_trace.success`

### 7.3 phase_runner 提示 vs Q6 口径差（实证）

CRUD phase 提示写「尽量覆盖不少于**两类** intent」；门禁 Q6 要**四类**终态成功 → Agent soft hint **严于**提示、弱于「先验全量 op」。

### 7.4 handoff（`behavior_guidance`）

- `qualified` **跟随 gate 真值**；不合格可写草稿 `qualified=false`
- 合格时投影：`nav_path_hints` / `controls_semantic` / `mutation_constraints`（降易变 locator）
- 仍带 `steps_projection`/`controls_projection`（脱敏）

---

## 8. 关键副作用与稳定性点（审查必知）

1. **`summary_for_node` 非纯只读**：有 trace 时会 `write_prior_compare`（按当前 Brief 重算）并 `project_behavior_guidance`。资料库 Tab 打开摘要会改叶盘文件。  
2. **观察 API 不 mkdir 逆向脚手架**：gate/summary/brief 用 `normalize_leaf_dir(workspace_root/rel)`；不合格逆向前避免空 R1…R6。  
3. **合格后才 `capability_function_dir`**：逆前门禁通过后再建脚手架。  
4. **Job 落盘脱敏**：`port._write_job` → `strip_secrets`；phase prompt 禁止写入 password。  
5. **CDP 独占锁**：并发摸路会 `explore_cdp_busy`。  
6. **僵尸 Job 回收**：心跳 90s + pid；启动宽限 45s。  
7. **配置别名**：`.env` 仍识别历史厂商前缀键名并映射到通用 `ARW_*`（平台契约应用通用键；别名是兼容层）。  
8. **README vs 逆后 kick**：适配器 README 易读成「逆后默认 kick」；实现 `kick_after_reverse_enabled()` **默认 False**（以 `config.py` + `reverse_jobs` 收尾为准）。  
9. **Q5 强依赖 Job meta**：仅有手写 `explore_trace.json`、无 `jobs/<job_id>.json` → `Q5_job_meta_missing`，不能生产合格。  
10. **handoff/prior_compare 不进 Q 合取**：存在性只填 `*_ref`；`qualified` 仍只看 Q1–Q6。  
11. **phase controls 非累加**：`controls = phase_controls or controls` → 实质保留**最后有结构化输出的相位**控件集。  
12. **metrics.mutations** 用原始 intent 集合，与 Q6 归一化口径不一致，统计可能偏低。  
13. **Agent `completed` + `success=None`**：trace 可 completed，但 Q3 失败（不假绿 L1）。

---

## 9. HTTP API 清单

| Method | Path | 用途 |
|--------|------|------|
| POST | `/api/v1/browser-explore/jobs` | 通用 start（ExploreSpec） |
| GET | `/api/v1/browser-explore/jobs/{id}` | 状态 |
| POST | `/api/v1/browser-explore/jobs/{id}/cancel` | 取消 |
| GET | `/api/v1/browser-explore/jobs/{id}/artifact` | 产物 |
| GET | `/api/v1/projects/{pid}/nodes/{nid}/browser-explore/gate` | L1 门禁探测 |
| GET | `.../summary` | 摘要（有副作用 §8） |
| GET | `.../brief-preview` | Brief 预览 |
| POST | `.../browser-explore/jobs` | 锁叶 start |
| GET | `/api/v1/projects/{pid}/browser-explore/leaves` | 已摸路叶索引 |
| POST | `/api/v1/projects/{pid}/nodes/{nid}/reverse` | 叶逆向（受 L1 门禁） |

---

## 10. 前端状态机要点

### 10.0 双「L1」语义（必分清）

| 名称 | 含义 | 入口 |
|------|------|------|
| **结构预核 L1** | 地图 `POST .../catalog/structure-precheck`（SOP/阻断） | 功能地图紫色预核 |
| **Browser-use 合格 L1** | `GET .../browser-explore/gate` → `qualified`（Q1–Q6） | 逆前门禁 / 工作台 Chip |

二者同屏易误解；结构预核通过 **≠** 可开逆向。

### 10.1 工作台

- 入页拉 gate + brief-preview；可拉 summary  
- 摸路中全页蒙层；轮询 job（~1200ms）；提交超时约 45s  
- 「确认数据」：须 `trace_summary.status===completed` **且** `success===true`；未 qualified 也可点确认，但文案告知不能继续逆向  
- 「继续逆向」：须 `dataConfirmed` **且** `gate.qualified`；否则禁用  
- 收到 `ARW_BU_L1_NOT_QUALIFIED`：清 confirmed + refreshGate  
- 成功后跳转 `/workbench?job=`（观测窗），不走地图锁屏 UI  

### 10.2 地图

- `ensureQualifiedL1`：`qualified !== true` → navigate 工作台；**catch / 非 OK 时 return true 放行**（依赖后端 INSERT 前硬门禁）  
- `onReverse`：先 BU L1；若业务流 `human_edited` 弹「是否带编辑流」；默认 `capture_mode=read_only`  
- **人确不对称**：地图直连 reverse **无**工作台式「确认数据」门闩  
- **误触风险**：`reverseEditOpen` Dialog `onClose` 会调用 `beginReverseAfterL1(false)`——关遮罩也可能开逆向  
- 叶「逆向」按钮：`isStandby` 才可点  

### 10.3 资料库 Browser-use Tab

挂载链：`WarehousePage` → `PriorHubPanel`（sub=2）→ `BrowserUseObservePanel`；只读 `leaves`+`summary`；无跳转工作台 CTA。

---

## 11. 测试覆盖 vs 缺口

### 11.1 已覆盖（`test_bu_upstream_gate_brief_handoff.py`）

- 逆前 L1 默认开 / 逆后 kick 默认关  
- Q1/Q2/Q6/Q5；中文 intent 归一  
- strip_secrets；Brief 无密钥  
- prior_compare skipped/conflict  
- handoff v1 字段与 qualified  
- create_and_run 无 L1 不建 Job（AC-UP-01）  
- gate API（AC-UP-09）

### 11.2 `test_browser_explore_plat_bu.py`

- Port/Job/开关/路径等 PLAT-BU 基础（摸路平台层）

### 11.3 基线缺口（代码有、单测弱或未锁）

- summary 重写 compare 的副作用无独立 AC  
- phase soft hint「两类」与 Q6「四类」口径差无契约测试  
- Brief 未纳入 business_flow / 全量 op 的「假 match」场景（盘面已实证，测未强制）  
- FE 工作台状态机无后端同级契约测  
- `phase_runner` / 真 Chrome / 限流切 Key / `kick_for_leaf` 开启分支 / `list_leaves_index` HTTP 等无 E2E  
- 地图 gate 软失败放行、双 L1 文案、地图绕开「确认数据」、编辑流 Dialog onClose 误开逆向——FE 一致性风险（§10）  
- CFM（PriorMap/AI 建议层）**尚未实现**——见 Part B

---

## 12. 验收叶盘面数据对比（附录 · 无规范性专名）

> 来源：工作区某一可替换验收叶的既有落盘。数字证明「对照面 ≪ 先验面」与「L1 可绿」。

| 指标 | 数量/状态 |
|------|-----------|
| 印证包 openapi candidates | 21 |
| 资源图 op_hints | 21 |
| field_allowlist | 57 |
| 缺口台账 ops / required | 24 / 9 |
| business_flow 主链节点 / side_ops | 3 / 4 |
| explore_trace steps / controls | 35 / 27 |
| phases 三相 | 均 ok+completed |
| trace status/success | completed / true |
| prior_compare | status=match，items=**3**（CRUD intent） |
| handoff | schema `bu.rea_handoff.v1`，qualified=true |

**平台含义**：现网用 3 条 intent 对比即可 match，而先验侧能力点以十计——这是 CFM 要补的结构性缺口，不是某一业务叶特例。

---

## 13. 相邻能力接口面（不逐行展开）

| 相邻模块 | 与本主链关系 | 真源文档 |
|----------|--------------|----------|
| 资源图 / 缺口台账 / checklist | 叶盘前置；Brief 浅取；**未**接 BU Gap 调度 | 资源图/清单驱动 FD |
| REA web_orchestrate | 逆向 Job 内取证；消费 handoff 中转为行为指引（另案深度） | REA 系列 FD |
| warehouse SQL/菜单 | 先验台材料；不直接驱动 BU Job | warehouse 相关说明 |
| 结构预核 L1（地图） | **命名不同**：结构预核 ≠ Browser-use 合格 L1 | 地图/预核文档 |

---

# Part B · 对话意图 × CFM 方案 × 现网基线 · 综合判定

## 14. 对话意图还原（相对 CFM 文档）

| 对话锁死点 | CFM v1.0.1 是否写入 | 现网是否已有 |
|------------|---------------------|--------------|
| 假说只来自真实前置，禁捏造 | ✅ 真实层 + 捏造操作定义 | ❌ 无 PriorMap；仅 Brief 截断 |
| 一次一叶 / 一 SOP | ✅ | ✅ 锁叶（Brief/工作台/gate） |
| 先验=对照尺非缰绳；先自由摸 | ✅ ReferencePack 非逐步剧本 | ✅ Brief 浅 hints；首跑自主 |
| 真源层 + AI 可能性建议层 | ✅ origin 分层 + Enrich | ❌ 无 |
| 双层交给 BU 作识别参考 | ✅ ExploreReferencePack | ⚠️ 仅浅 Brief |
| Align → Gap 补跑 | ✅ | ❌ 无 GapScheduler；compare 不驱动补跑 |
| 本阶段不扩下游逆向 | ✅ Out | 现网已有 L1→handoff→逆前（CFM 不改其谓词为佳） |
| 平台通用、无专名 | ✅ 正文门禁 | ⚠️ 配置层残留厂商键名别名（兼容） |

## 15. 可行性判定（相对现网代码）

| 维度 | 判定 | 依据 |
|------|------|------|
| 真实层 Compile | **高可行** | 叶盘已有印证包/资源图/业务流/台账；确定性合并与 Brief 同源可读 |
| AI Enrich 建议层 | **可行但依赖机检** | 须 schema 约束输出 + 无出处丢弃；失败降级为空建议（方案已写） |
| Align/Gap | **高可行** | 可挂在 phase_runner completed 后与 `summary_for_node` 同生命周期；勿破坏 Q1–Q6 |
| 参考包喂 BU | **可行且需防倾倒** | 必须继续走 Brief 白名单截断；禁止 edges→逐步剧本 |
| 与 L1 正交 | **必须坚持** | coverage_real ≠ qualified；方案已分口径 |
| 不挡现网主链 | **可行（条件）** | CFM 开关关闭时路径不变；Enrich 失败降级；**禁止**改 `reverse_requires_l1` 语义 |

**总评可行性**：在「增量落盘 `cfm/` + 默认不改 Q1–Q6/Brief 白名单铁律」前提下，**可落地**；最大工程风险是 Enrich 幻觉与参考包 context 膨胀——方案用 origin/机检/截断对冲，**必须在 WP 单测锁死**。

## 16. 是否平台通用 / 是否可靠 / 是否聪明

| 问题 | 结论 |
|------|------|
| 平台通用？ | **是（方案正文级）**：契约用 capability_id/origin/evidence；挂 `leaf_ref`。落地时须清掉实现里对厂商键名的**新**硬编码；现有 JINDIE_* 别名仅兼容，不得写入 CFM 核心分支。 |
| 可靠？ | **架构可靠、现网未实现**：分层真源+建议、主分母不含 AI，可防注水；可靠性取决于 Compile 确定性与 Enrich 机检是否严格执行。 |
| 聪明？ | **聪明点在对的地方**：AI 用于非结构化查缺补漏与不足说明；对齐/覆盖率用程序——符合「真源保值 + 最大化 AI」意图，且优于「全 LLM 编造图谱」或「纯 CRUD 假完整」。 |

## 17. 边界清晰度与「无脑破坏」风险

### 17.1 清晰（应锁死执行）

- 真实层不可被 AI 覆盖  
- AI 不进 `coverage_real` 分母  
- 首跑不注入逐步剧本  
- CFM 不替代 Q1–Q6  
- 一叶上限；下游逆向 Out（本方案编码范围）

### 17.2 仍可能模糊 → 破坏面（落地前必须钉死）

| 模糊点 | 可能破坏 | 强制钉法 |
|--------|----------|----------|
| summary 已重写 compare；再加 Align 写盘 | 观察 API 写放大、竞态 | 明确「谁在何时写 cfm/」；Tab 只读是否允许写 CFM 要有开关 |
| 参考包 hints 过长 | 摸路行为被建议层变相绑架 | 硬截断 + `truncated`；AC 断言无逐步字段 |
| `GAP_INCLUDE_AI` 误开 autorun | 烧步数/CDP 锁死主链 | 默认关；与主跑串行 |
| 弱动作误升 verified | 假完整再现 | 复用并加强 normalize + 弱动作词表 AC |
| 把 CFM 完整度误当 L1 | 地图/工作台文案混乱 | UI 三口径分离：L1 / coverage_real / hit_ai |
| 升格 AI→真实层 | 污染真源 | `PROMOTE_AI` 默认关；本版可不实现 |
| mkdir `cfm/` 未确认 | 结构门禁违规 | 口令后显式「可以创建叶内 cfm 目录」 |

### 17.3 对现网业务流程的破坏面清单（对照基线）

| 现网能力 | CFM 若错误实现时的破坏 | 方案是否已防护 |
|----------|------------------------|----------------|
| 先验台→地图主链 | 低（不改路由） | ✅ |
| 逆前 Q1–Q6 | 若用 coverage 替代 qualified → **高破坏** | ✅ 文案禁止；编码须守 |
| Brief 白名单 | 若整包 PriorMap 灌 Agent → **中高** | ✅ 参考包浅取 |
| prior_compare 不改 success | 若 Align 改 success → **高** | ✅ 铁律 |
| 逆后 kick 默认关 | 若 Gap autorun 变相全局踢 → **中** | ✅ 独立开关默认关 |
| Tab 只读承诺 | summary 已有写副作用；CFM 再写 → **中（产品语义）** | ⚠️ 须产品确认「摘要可刷新落盘」 |
| handoff/逆向 | 本版 Out 不改消费则低；若强行改 handoff 字段 → 中 | ✅ 本版不改消费语义 |

## 18. 综合结论（可执行）

1. **现网基线已可作免重复全读的参考真源**（Part A）；后续改 BU/L1/工作台应先对本文相关节更新再动码。  
2. **CFM v1.0.1 与对话意图一致**，方向正确：真源保值 + AI 可能性补足 + 程序对齐 + BU 参考增幅。  
3. **作为平台通用方案：通过**（正文级）；落地时严守通用键名与 leaf_ref 挂载。  
4. **可行性：通过（有条件）**——条件= WP0 契约 + 机检 AC + 开关降级 + 不碰 Q1–Q6 谓词。  
5. **边界总体清晰**；最大无脑破坏风险是「用 CFM 覆盖率冒充 L1」与「参考包变逐步剧本」——必须用测试与 UI 口径锁死。  
6. **不建议**在未完成 WP0–WP2 前改业务摸路主路径；口令后按 CFM 文档 WP 停机推进。

### 判定表（最终）

| 项 | 结果 |
|----|------|
| 理解并执行用户意图 | ✅ |
| 基线是否达到「后续可少读代码」 | ✅（范围内）；相邻 REA 内核仍看其 FD |
| CFM 是否平台通用 | ✅ |
| CFM 是否可靠/聪明 | ✅ 架构层；实现待 AC 锁 |
| CFM 边界是否清晰 | ✅ 主边界清晰；§17.2 为落地必钉项 |
| 是否会无脑破坏现网 | **按方案执行则否**；若忽略 §17.2 则有明确破坏路径 |

---

## 附录 Z · 审查文件清单（本基线通读声明）

**后端适配器**：`__init__.py` · `behavior_guidance.py` · `config.py` · `errors.py` · `explore_brief.py` · `infra_gate.py` · `job_worker.py` · `paths.py` · `phase_runner.py` · `port.py` · `prior_compare.py` · `qualify.py` · `schemas.py` · `session_broker.py` · `trace_writer.py` · `transfer_staging.py` · `rea_transfer/*` · `README.md`  

**应用层**：`browser_explore/controller.py` · `service.py` · `reverse_jobs.py`（L1/kick/handoff 全命中块）  

**前端**：`BrowserExploreWorkbenchPage.tsx` · `BrowserUseObservePanel.tsx` · `PriorHubPanel.tsx` · `MapPage.tsx`（逆向/gate 全分支） · `main.tsx`（路由） · `registry.ts`（相关项）  

**测试**：`test_bu_upstream_gate_brief_handoff.py` · `test_browser_explore_plat_bu.py`  

**盘面**：验收叶 `先验/*` · `R1/business_flow.json` · `browser_use/v1/*`  

---

**文档状态**：BASELINE-BU-L1-v1.0.0 已落地；CFM 对照判定已给出。  
**修订**：已并入并行审查增补（后端适配器风险条 §8.8–13；前端双 L1 / 人确不对称 / Dialog 误触 §10）。并行审查来源：[后端全量审查](bdfa70af-d7b9-43f9-90f6-2f88e92a4f15) · [前端主链审查](f609a65a-4372-4845-a569-56ad88e94f53)。  
CFM 编码仍待口令：`确认假说能力图与缺口补跑方案，可以开始`。
