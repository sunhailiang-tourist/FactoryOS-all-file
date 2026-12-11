# browser-use 叶级假说能力图与缺口补跑 · 功能开发技术文档（FD）

**版本**：FD-BU-CFM-**v1.1.0** · 2026-11-13 · **对账方案 v1.2.0（一键补跑+清单结案）**  
**策略真源**：[`browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md`](./browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md)（PLAT-BU-CFM-**v1.2.0**）  
**底座**：PLAT-BU + FD-BU-UPSTREAM + CFM v1.0 已落地；**本版增量** = 批次一键补跑 / 不拦跳过 / 缺口清单结案 / 工作台主按钮  
**本文角色**：策略 **无折扣**可编码规格；按本文落码 = **1:1** 执行方案 v1.2.0；冲突以方案为准。  
**编码门禁**：口令已收；本版为产品收敛增量。  
**叶内目录**：产物根为直白中文名 `browser_use/v1/能力图/`。

### 通用性绝对门禁（≡方案正文门禁）

1. 平台契约：**零**目标业务专名、零厂商 path、零「以某功能为例」的规范性条款。  
2. 一切判定挂 `leaf_ref` + 叶盘相对路径；验收叶可替换，**不得**写入核心常量。  
3. 真机某叶跑数仅可作独立验收纪要，**不得**回写本 FD 规范性章节。  
4. **双层数据门禁**：真实层仅叶盘已存在结构化前置编译；AI 建议必须 `origin=ai_suggested` + 出处；禁止静默捏造 / 升格真源。  
5. **不替代** Q1–Q6；`coverage_real` ≠ `qualified`；本版 **Out** 下游逆向消费。

**工程根**：

```text
docs/设计/agents-to-system-design/07-工程实现/后端-api/
docs/设计/agents-to-system-design/07-工程实现/前端-web/
```

---

## 0. 产品意图与主流程（≡方案 §0）

### 0.1 一句话

锁定单叶：程序编译真实层 PriorMap → Agent 有出处补建议层 → 参考包喂 BU（非剧本）→ 自由摸 → Align → **立即 GapSet（清单）** → **一键串行补跑（有则跑、无则不拦）** → **清单结案** → FunctionMap\*。真源保值；假完整不可得逞；结案≠L1。

### 0.2 主流程（落码顺序）

```text
锁定叶
  → A Compile（程序）→ prior_map + compile_report
  → B Enrich（Agent，可关）→ ai_suggestions + enrich_report
  → C RefPack → explore_reference.json；Brief 浅取
  → ① 自由摸路 enter/enumerate/crud（既有 phase_runner）
  → D Observe+Align → observed_map + function_map + gap_set + prior_compare 扩展
  → ② 人点「一键补跑」→ 缺口补跑批次.json
        → 串行：启 gap Job（CDP 锁释放后续下一条）
        → 启动失败/Job 失败 → skipped|failed_no_block（不拦）
        → 每 Job completed → Align + finalize 回写
  → ③ 批次全终态 → 缺口清单结案.json（属实/清除/未决）
  → 工作台：清单 + 一键 + 结案摘要（autorun 仍默认关）
  →（正交）既有 Q1–Q6 → 逆向（本 FD 不改谓词）
```

### 0.2.1 边界与业务契合（落码必守）

| 边界 | 落码约束 |
|------|----------|
| 单叶 | 批次锚 `project_id+node_id+leaf`；禁止跨叶队列 |
| CDP | `run_explore` **返回后**（锁已释放）才 `continue_cfm_gap_batch_after_job` |
| 不拦 | `_start_cfm_gap_job` 异常 → `mark_batch_item_skipped`；不 raise 熔断批次；不改 L1 |
| 结案 | 仅 `batch_all_terminal` 后 `write_gap_list_verdict`；属实率分母不含 inconclusive |
| 主 UI | 清单只读展示 +「一键补跑」；单条 `/gaps/{id}/run` 仅兼容保留 |
| 业务目标 | 验证「清单是否属实」并抬覆盖；**不是**逆前通行证 |

### 0.3 分工（落码责任）

| 工作 | 执行者 | 模块 | 禁止 |
|------|--------|------|------|
| Compile | 程序 | `cfm_compile.py` | LLM 改真实层 |
| Enrich | Agent+机检 | `cfm_enrich.py` | 无出处入库；改 sources |
| Align/Gap/coverage | 程序 | `cfm_align.py` / `cfm_observe.py` | LLM 改 evidence |
| 摸路/补跑 | BU Agent | 既有 `phase_runner` + GapScheduler | 逐步剧本 |
| 升格 AI→真实层 | 本版**不实现**（`PROMOTE_AI` 预留默认关） | — | 静默升格 |

---

## 1. DoD → 强制交付（≡方案 §1 C1–C14）

| DoD | 落码强制点 | AC |
|-----|------------|-----|
| C1 | Compile 无源 → empty + missing_sources；禁止凭空 from_prior | AC-CFM-01 |
| C2 | 建议层强制 enrichment 四要素 | AC-CFM-05 |
| C3 | Enrich 前后真实层 id/sources 字节级不变（单测深比较） | AC-CFM-03 |
| C4 | API/服务入参仅单 `leaf_dir`/`node_id`；禁止批叶 | 代码审 |
| C5 | ReferencePack 无 click_sequence/steps_script 字段；Brief 白名单 | AC-CFM-07 |
| C6 | `coverage_real` 分母仅 from_prior∧leaf_business | AC-CFM-06 |
| C7 | trace completed 后必写 `cfm/gap_set.json` | AC-CFM-14 |
| C8 | ai_suggested 未验证 evidence≤hypothesized/attempted | AC-CFM-08/09 |
| C9 | 不改 `qualify_leaf_l1` 谓词；conflict 不改 `trace.success` | AC-CFM-10/17 |
| C10 | 无厂商 path/专名常量 | AC-CFM-12 |
| C11 | 本版不改 reverse 消费 / handoff 语义 | 代码审 |
| C12 | 无 R1 → compile_status=partial 仍产出图 | AC-CFM-13 |
| C13 | `normalize_step_intent` 扩词表 + phase 回退；Align 共用 | AC-CFM-15 |
| C14 | field_allowlist → compile_report 计数 + field_hints；不进 coverage 分子 | AC-CFM-16 |

---

## 2. 边界 In / Out（≡方案 §2）

### 2.1 In（必须交付）

- CFM-Compile / Enrich / RefPack / Observe / Align / GapScheduler  
- 双层落盘与工作台分层展示  
- ExploreReferencePack；Brief 浅取 + **读 `field_allowlist`**  
- prior_compare 扩展摘要（旧字段保留）  
- intent 归一词表修复（与 Q6 共享）  
- 开关与降级路径  

### 2.2 Out（明确不做）

- 下游取证/逆向消费与结案改造  
- 人工逐步路径编辑器  
- 用图谱免真机摸路或免 L1  
- 跨叶总图  
- AI 静默写入真实层 / 标 verified  
- 替代 browser-use 主 Agent 栈  
- 业务专名路由 / 厂商脚本  
- 用 `coverage_real` 替代 `qualify_leaf_l1`  
- **本版不实现** AI→真实层升格 UI/API（仅保留 env 预留）

### 2.3 捏造判定（实现时校验器）

| 行为 | 机检 |
|------|------|
| 无 based_on/quote 的建议 | enrich 丢弃并计数 |
| ai_suggested 被写成 from_prior | schema 拒绝 |
| 未验证标 verified_ok | Align 拒绝 |
| 仅 CRUD 粗类批量 verified_ok | Align 禁止路径 |

---

## 3. 总架构与爆破半径

### 3.1 数据流

```text
叶盘 先验/* (+ 可选 R1/business_flow*)
  │  cfm_compile
  ▼
cfm/prior_map.json + compile_report.json
  │  cfm_enrich（可关）
  ▼
cfm/ai_suggestions.json + enrich_report.json
  │  cfm_reference
  ▼
cfm/explore_reference.json ──浅取──► ExploreBrief / phase 提示
  │
  ▼ 既有 port.start → phase_runner（自由摸）
explore_trace.json
  │  completed 后（主写者）
  ▼  cfm_observe → cfm_align
cfm/observed_map.json
cfm/function_map.json
cfm/gap_set.json          ◄── 强制
prior_compare.json        ◄── 扩展 summary，不改 success
  │
  ▼（可选）GapScheduler → 短补跑 → 再 Align
工作台 / summary API 分层字段
```

### 3.2 模块表（≡方案 §9）

| 模块 ID | 文件落点 | 职责 | 输入 | 输出 |
|---------|----------|------|------|------|
| **M-Compile** | `adapters/browser_use/cfm_compile.py` | 真实层合并 §5.2 | `leaf_dir` | `prior_map`, `compile_report` |
| **M-Enrich** | `adapters/browser_use/cfm_enrich.py` | Agent 建议+机检 | prior_map + 白名单文本 | `ai_suggestions`, `enrich_report` |
| **M-Ref** | `adapters/browser_use/cfm_reference.py` | 参考包投影 | prior + suggestions + gaps? | `explore_reference` |
| **M-Observe** | `adapters/browser_use/cfm_observe.py` | trace→ObservedMap | explore_trace | `observed_map` |
| **M-Align** | `adapters/browser_use/cfm_align.py` | Align+Gap+coverage+compare 扩展 | prior+suggest+observed+trace | `function_map`, `gap_set`, compare patch |
| **M-Intent** | `adapters/browser_use/qualify.py` | `normalize_step_intent` 扩词表+phase 辅助 | intent/phase | CRUD 枚举 |
| **M-BriefFix** | `adapters/browser_use/explore_brief.py` | 读 `field_allowlist`；可选浅取 RefPack | 叶盘 | Brief |
| **M-Hook** | `adapters/browser_use/phase_runner.py` | completed 后调 Align 主写 | job/trace | 落盘 cfm/* |
| **M-GapSched** | `app/features/browser_explore/service.py` (+ controller) | 手动/可选 autorun 补跑 | gap_id | 新 explore job（hints 单点） |
| **M-API** | `app/features/browser_explore/controller.py` + `service.py` | summary 分层；compile/enrich/gap 触发 | REST | JSON |
| **M-Config** | `adapters/browser_use/config.py` | CFM 开关 | env | bool |
| **M-FE-Bench** | `前端-web/.../BrowserExploreWorkbenchPage.tsx` | 分层展示+手动补跑 | summary | UI |
| **M-FE-Tab** | `BrowserUseObservePanel.tsx` | 只读展示 CFM 摘要（**默认不写盘**） | summary | UI |

### 3.3 准改 / 禁改

| 区域 | 可以 | 不可以 |
|------|------|--------|
| `adapters/browser_use/cfm_*.py` | 新建（已有目录内） | 新建仓库顶层 CFM 包 |
| `qualify.py` | 扩 `normalize_step_intent`；可加 `resolve_step_crud_intent(step)` | 改 Q1–Q5 谓词语义 |
| `explore_brief.py` | 读 field_allowlist；浅取 ref hints | 整包 PriorMap 倾倒 |
| `prior_compare.py` | 扩展 summary/capability items | 改 `trace.success` |
| `phase_runner.py` | completed 后挂钩 Align | 插入逐步剧本；并行开第二 CDP 主跑 |
| `browser_explore/service.py` | summary 增字段；gap 触发；**默认 summary 不写 cfm** | Tab 路径默认写放大 |
| `reverse_jobs.py` | **本版不改**门禁/handoff 语义 | 用 coverage 替代 qualify |
| `adapters/rea/**` | 不改 | — |
| FE 工作台 | 分层 UI | 用 coverage 放开「继续逆向」 |
| 单测 | `tmp_path` | 硬编码真实业务叶绝对路径 |

### 3.4 回归锁

| 既有 | 保护 |
|------|------|
| Q1–Q6 / reverse_requires_l1 | 谓词与默认开不变 |
| Brief 白名单铁律 | 仍截断；仅补 allowlist 源键 |
| prior_compare 旧字段 | 可读；新增可选 |
| 摸路三相 | 不改 phase 名 |
| Tab 只读承诺 | `ARW_BU_CFM_WRITE_ON_SUMMARY` 默认 0 |
| kick_after_reverse | 默认关；CFM Gap ≠ kick |

---

## 4. 配置开关（≡方案 §6.3）

在 `config.py` 增加（命名与方案一致）：

| 键 | 默认 | 实现 |
|----|------|------|
| `ARW_BU_CFM_ENABLED` | `1` | Compile+Align 总开关；`0` 时摸路完成路径跳过 CFM 写盘，旧 L1 路径不变 |
| `ARW_BU_CFM_ENRICH_ENABLED` | `1` | `0` → 跳过 Enrich，suggestions 空 |
| `ARW_BU_CFM_REF_INCLUDE_AI` | `1` | 参考包是否带 suggested_* |
| `ARW_BU_CFM_GAP_AUTORUN` | `0` | `1` 才静默自动开批（≠人点一键） |
| `ARW_BU_CFM_GAP_INCLUDE_AI` | `0` | `1` 才把 suggest_only 纳入一键队列 |
| `ARW_BU_CFM_GAP_BATCH_MAX` | `24` | 单批次最多调度条数 |
| `ARW_BU_CFM_PROMOTE_AI` | `0` | 本版读到也不实现升格 API |
| `ARW_BU_CFM_WRITE_ON_SUMMARY` | `0` | `1` 才允许 summary 刷新写 cfm |

辅助上限（实现常量，可 env 覆盖，**非业务专名**）：

| 键/常量 | 默认 | 含义 |
|---------|------|------|
| `ARW_BU_CFM_REF_REAL_CAP_MAX` | 24 | 参考包 real_capabilities 上限 |
| `ARW_BU_CFM_REF_AI_CAP_MAX` | 12 | suggested 上限（仅 high 优先） |
| `ARW_BU_CFM_REF_FIELD_HINT_MAX` | 16 | field_hints 上限 |
| `ARW_BU_CFM_GAP_MAX_ROUNDS` | 2 | 补跑轮次 |
| `ARW_BU_CFM_ENRICH_DOC_CHARS` | 24000 | Enrich 文本预算 |

---

## 5. 叶盘 I/O 契约（≡方案 §4）

### 5.1 输入（只读）

| 逻辑源 | 相对路径 | 必需 | 解析 |
|--------|----------|------|------|
| 印证包 | `先验/印证包/v1.json` | 否（缺→missing） | `openapi.candidates[]`；`sql`/`rules_status`→channel_status |
| 资源图 | `先验/资源图/v1/包.json` | 否 | `op_hints[]`；`field_allowlist[]`；`coverage` |
| 缺口台账 | `先验/资源图/v1/缺口台账.json` | 否 | `ops[]`：`op_id/title/required/noop/lane/...` |
| 业务流 | `R1/business_flow.json` | **否** | `nodes[]`/`side_ops[]` |
| 业务流参考 | `R1/business_flow_reference.json` | **否** | 同上，去重合并 |
| 说明类 | 白名单相对路径 | 否 | 仅 Enrich |

**说明类白名单（平台相对路径模式，非专名）**：

```text
注册文档.md
README.md
先验/**/规则*.md
先验/**/补充*.md
R1/notes.md
```

（实现：`cfm_enrich.list_enrich_docs(leaf)` 按 glob 枚举存在文件；不存在跳过。）

**禁止**：读项目级全库 SQL / 全仓 OpenAPI。

### 5.2 输出目录

```text
{leaf}/browser_use/v1/能力图/
  真实层.json
  AI建议.json
  补足报告.json
  摸路参考.json
  观察.json
  对齐结果.json
  缺口清单.json                 # 强制
  缺口补跑/{gap_id}.json
  缺口补跑批次.json
  缺口清单结案.json
  编译报告.json
```

写盘工具：`cfm_io.py` 统一 `atomic_write` + `strip_secrets`。

---

## 6. Schema 与对象（≡方案 §3 / §5）— WP0 交付物

> 口令后落：`adapters/browser_use/cfm_schemas.py`（或 `cfm/schemas/*.json`）；Pydantic 或 jsonschema 二选一，**测试用同一套**。

### 6.1 公共枚举

```text
origin: from_prior | ai_suggested
role_in_flow: main_chain | side_op | hint_only
scope: leaf_business | infra_or_noise
priority: required | optional
evidence: absent | hypothesized | seen | attempted
          | verified_ok | verified_fail | conflict | prior_unconfirmed
align_result: sync | prior_only | suggest_only | observed_only | conflict
compile_status: empty | partial | full
schedule_state: open | scheduled | running | done | skipped | blocked
```

### 6.2 CapabilityNode（prior_map / suggestions / function_map 共用骨架）

| 字段 | 真实层 | 建议层 | FunctionMap 附加 |
|------|--------|--------|------------------|
| `capability_id` | 必 | 必 | 同 |
| `origin` | from_prior | ai_suggested | 同 |
| `display` | 有则填 | 必 | 同 |
| `role_in_flow` | 必（默 hint_only） | 必 | 同 |
| `sources[]` | 必，非空 | 可空 | 同 |
| `enrichment` | 无 | **必** | 可保留 |
| `priority` | required/optional | 默 optional | 同 |
| `scope` | 必 | 必 | 同 |
| `evidence` | 无（Compile 不写） | 无 | **必** |
| `align_result` | 无 | 无 | Align 后必 |

`sources[]` 项：`{rel_path, pointer?, channel}`。  
`enrichment`：`gap_reason`, `rationale`, `confidence`, `based_on[]`(≥1), `suggested_edges[]?`, `risks?`。  
`based_on[]`：`{rel_path, quote_span, channel}`；`quote_span` 非空。

### 6.3 prior_map.json

```json
{
  "schema_version": "arw.cfm.prior_map.v1",
  "leaf_ref": {},
  "compile_status": "partial|full|empty",
  "capabilities": [/* CapabilityNode origin=from_prior */],
  "edges": [{"from": "...", "to": "...", "kind": "flow|hint", "sources": []}],
  "generated_at": "ISO-8601"
}
```

### 6.4 ai_suggestions.json

```json
{
  "schema_version": "arw.cfm.ai_suggestions.v1",
  "leaf_ref": {},
  "capabilities": [/* origin=ai_suggested + enrichment */],
  "insufficiency_notes": [{"text": "", "based_on": []}],
  "generated_at": "ISO-8601"
}
```

### 6.5 explore_reference.json

```json
{
  "schema_version": "arw.cfm.explore_reference.v1",
  "leaf_ref": {},
  "object_key_hint": null,
  "real_capabilities": [{"capability_id": "", "display": "", "role_in_flow": "", "priority": ""}],
  "suggested_capabilities": [{"capability_id": "", "display": "", "confidence": "", "gap_reason": ""}],
  "insufficiency_digest": [""],
  "field_hints": [""],
  "open_gaps": [{"gap_id": "", "capability_id": "", "display": "", "priority": ""}],
  "policy": {"phases": ["enter", "enumerate", "crud"], "max_steps": 0, "allow_mutations": true},
  "truncated": false,
  "forbidden_fields_note": "MUST NOT contain click_sequence|forced_steps|playbook"
}
```

### 6.6 observed_map.json

```json
{
  "schema_version": "arw.cfm.observed_map.v1",
  "job_id": "",
  "events": [{"step_index": 0, "intent_raw": "", "intent_norm": "", "phase": "", "ok": true}],
  "controls": [{"name": ""}],
  "crud_coverage": {"read": false, "create": false, "update": false, "delete": false}
}
```

### 6.7 function_map.json

```json
{
  "schema_version": "arw.cfm.function_map.v1",
  "capabilities": [/* + evidence + align_result */],
  "observed_only": [{"display": "", "evidence": "seen|attempted|verified_ok"}],
  "coverage_real": 0.0,
  "hit_ai": null,
  "conflicts": []
}
```

### 6.8 gap_set.json（强制存在）

```json
{
  "schema_version": "arw.cfm.gap_set.v1",
  "gaps": [{
    "gap_id": "gap:{capability_id}",
    "capability_id": "",
    "origin": "from_prior|ai_suggested",
    "priority": "required|optional",
    "align_result": "prior_only|suggest_only",
    "budget": {"max_steps": 40},
    "stop_on": ["verified_ok", "verified_fail"],
    "schedule_state": "open"
  }],
  "round": 0,
  "generated_at": "ISO-8601"
}
```

### 6.9 compile_report / enrich_report

`compile_report`：`sources_present{}`, `missing_sources[]`, `field_allowlist_count`, `channel_status{}`, `node_count`, `compile_status`, `notes[]`。  
`enrich_report`：`status=ok|failed|skipped`, `model?`, `dropped_no_quote`, `dropped_noise`, `accepted`, `error?`。

### 6.10 prior_compare 扩展（兼容）

保留：`schema_version`, `leaf_ref`, `status`, `items`, `conflicts`, `skipped_reason`。  
新增（可选）：

```json
"summary": {
  "coverage_real": 0.0,
  "ai_suggestion_count": 0,
  "open_gaps": 0,
  "cfm_ref": "browser_use/v1/cfm/"
},
"capability_items": [
  {"kind": "capability", "expect": "capability_id", "found": false, "verdict": "missing|match", "origin": "from_prior"}
]
```

**铁律**：写 compare **不得**修改 `explore_trace.success`。

---

## 7. 算法规格（≡方案 §5）

### 7.1 capability_id（确定性）

```text
resolve_id(candidate):
  1. op_hints.op_id
  2. 台账 ops.op_id
  3. openapi candidate.operation_id 或 slug(title)
  4. business_flow node/side_op id（文件存在时）
  5. suggest:{sha1(norm(display)+primary_rel_path)[:16]}  # 仅建议层新点
禁止 UUID 主键；禁止仅 title 主键。
同 id 再遇：merge sources / 升级 role_in_flow（main_chain > side_op > hint_only），不新建。
```

### 7.2 Compile（≡方案 §5.2 九步）— `compile_cfm_prior_map(leaf_dir) -> (prior_map, report)`

伪码必须实现：

```text
1 enum files → sources_present / missing_sources
2 seed nodes from op_hints ∪ ledger.ops ∪ openapi.candidates (origin=from_prior)
3 if business_flow(_reference) exists:
     nodes → role=main_chain; side_ops → side_op; merge by id else create source=R1*
4 ledger.noop=true → scope=infra_or_noise
5 ledger.required → priority=required else optional（无台账时：hints/candidates 默认 optional）
6 field_allowlist → report.field_allowlist_count；不建 capability
7 sql/rules 等 → report.channel_status 原样（禁止改写 miss→hit）
8 assert each leaf_business from_prior has sources non-empty
9 status: empty|partial|full
   - empty: leaf_business 能力节点=0
   - partial: 缺印证包或资源图或台账之一，但仍有节点
   - full: 印证包∧资源图∧台账均存在
   【口径钉死 ≡方案 full 句】R1 absent 不单独降为 partial；有 R1 只叠加，不改变上述判定
atomic write prior_map + compile_report
无 LLM。
```

**主分母**：`origin=from_prior ∧ scope=leaf_business`（非 noop）。  
字段永不进分母。

### 7.3 Enrich — `enrich_cfm_suggestions(leaf_dir, prior_map) -> (suggestions, report)`

≡方案 §6.2 Agent 任务（系统提示须契约化，禁止自由发挥）：

1. 若 `ENRICH_ENABLED=0` → `status=skipped`，空建议。  
2. 输入：真实层 PriorMap 全文 + 白名单说明类文本（≤`ENRICH_DOC_CHARS`）+ `compile_report.missing_sources`。  
3. Agent 必须按序完成：  
   (1) 列出真实层已有能力清单（只读复述，禁止篡改）；  
   (2) 对照说明类资料与真实层，找出「文档有/图谱无」或「链路不完整」；  
   (3) 仅输出**高概率**补足提案（JSON schema）；  
   (4) 每条强制 `gap_reason`/`rationale`/`confidence`/`based_on.quote_span`；  
   (5) 可输出整图级 `insufficiency_notes`（可无新节点）。  
4. LLM：复用 browser_use 既有 provider/model 配置键，**不新建厂商分支**。  
5. 后置机检（程序）：schema → 无出处/空 quote 丢弃 → 噪声丢弃 → 与真实层同 id 则只挂注释/建议边、**不改 sources** → 落盘。  
6. 失败/超时：`status=failed`，suggestions 空，**不阻断摸路主链**。

### 7.4 RefPack — `build_explore_reference(...)`

- 截断 real/ai/field_hints 至上限；超限 `truncated=true`。  
- `REF_INCLUDE_AI=0` 时 suggested 空。  
- gaps 非空时：`open_gaps` 填入；补跑模式调用方可只保留 **1** 条 gap 对应能力。  
- **断言**：序列化 JSON 不得含键 `click_sequence` / `forced_steps` / `playbook` / `step_script`。

### 7.5 Intent 归一（≡方案 C13 / WP0.5）— 改 `qualify.py`

```text
normalize_step_intent(intent):  # 与 Q6/Align/compare 共用
  既有 CRUD 英文/写-create 等逻辑保留
  增补：编辑|改为|改成|变更 → update
  与 Brief crud_map 对齐：查看|查询→read；新增|新建|保存→create；修改|更新→update；删除→delete
  （「保存」映射 create 与现网 Brief 一致；Align 细能力仍靠 capability_id，不靠该粗映射假升）

resolve_step_crud_intent(step) -> str:
  n = normalize_step_intent(step.intent)
  if n in {read,create,update,delete}: return n
  phase = str(step.phase or "").lower()
  if phase in {read,create,update,delete}: return phase
  return n  # 可能为空或其他
```

Q6 判定改为使用 `resolve_step_crud_intent(step)`（**语义仍要求四意图各有一次 ok=true**；谓词结构不变，只修识别）。

### 7.6 Observe — `build_observed_map(trace)`

对每个 step：`intent_norm=resolve_step_crud_intent(step)`；汇总 controls_found；填 `crud_coverage`。

### 7.7 Align — `align_cfm(...)`（≡方案 §5.5–5.7）

对每个真实层 leaf_business 节点：

```text
evidence / align_result 规则:
  verified_ok 当且仅当:
    (A) 命中 capability_id/op_id 等价映射 且
    (B) ∃ step ok=true 且非弱动作 且
    (C) 不得仅因「同叶 CRUD 粗类已覆盖」批量赋 verified_ok
  否则：有弱动作命中 → seen/attempted；完全无 → hypothesized + prior_only
建议层类似；未验证不得 verified_ok；suggest_only 默认不入主队列除非 GAP_INCLUDE_AI 或手动。
observed_only：观察有、两层无 → function_map.observed_only；不写 prior_map。
conflict：互斥诚实记录；不改 trace.success。

coverage_real = verified_ok(from_prior∧leaf_business) / count(from_prior∧leaf_business)
hit_ai = ...（分母 schedule_eligible；无建议则 null）

强制: atomic write gap_set.json（gaps 可 []）+ function_map + observed_map
扩展 write_prior_compare 或 align 内 patch summary/capability_items
```

**弱动作词表**（平台常量文件 `cfm_weak_actions.py` 或列表）：含「打开菜单」「查看入口」「展开∨」「切页签」等；命中则不可 verified_ok。

**等价映射**：`op_id` 大小写不敏感；`op:Save` ↔ `Save`；display 仅作辅助不得单独 verified_ok。

### 7.8 Gap 调度（≡方案 §5.7 / §5.8 / §6.4）

优先级：`prior_only+required` → `prior_only+optional` →（`GAP_INCLUDE_AI=1` 时）高置信 `suggest_only`。  
`GAP_AUTORUN=0`：禁止静默自动开批；**人点一键**才建批。

**主路径 · 一键批次**：

```text
POST .../cfm/gaps/run-batch
  → create_gap_batch（≤ GAP_BATCH_MAX）
  → 循环：start 下一条 pending；异常 → skipped_no_block
  → 返回首个 job_id（或空结案）

phase_runner.run_explore 返回后（CDP 已释放）:
  → continue_cfm_gap_batch_after_job
      · 非 completed → failed_no_block
      · 有 pending → 再 start（失败继续 skip）
      · 全终态 → write_gap_list_verdict → 缺口清单结案.json
```

单条 `POST .../gaps/{gap_id}/run`：**兼容保留**，非工作台主按钮。  
补跑 hints：**仅**「本轮重点验证 {display}」+ gap_reason 一句。  
轮次：`round < GAP_MAX_ROUNDS`；同 CDP 锁串行。

**结案枚举**：`confirmed_gap` | `cleared` | `inconclusive`（见方案 §5.8）。

---

## 8. 接线挂点（精确到函数）

### 8.1 摸路完成主写（强制）

`phase_runner.py`：在 `write_trace` 且 `status==completed` 之后、`write_prior_compare` 同期：

```text
if cfm_enabled():
  ensure_cfm_dir(leaf)  # 仅当用户已确认可建目录；否则跳过并打 note
  compile_cfm_prior_map(leaf)           # 可缓存：若 prior_map 已存在且源 mtime 未变可跳过重算
  if enrich_enabled(): enrich...
  else: empty suggestions
  build_explore_reference(...)
  observed = build_observed_map(trace)
  align_cfm(...)   # 写 function_map/gap_set + 扩展 compare
```

若 Compile/Align 异常：记 job.note / enrich_report；**不**将摸路改 failed；旧 L1 路径保留。

### 8.2 摸路前参考（可选增强）

`start_explore_for_node` / `port.start` 前：

```text
if cfm_enabled():
  compile...
  enrich if enabled
  ref = build_explore_reference(...)
  brief = assemble_explore_brief(...)
  merge_ref_into_brief_hints(brief, ref)  # 浅取；截断；不倾倒
```

### 8.3 Brief 修复（WP0.5）

`explore_brief._expect_from_prior`：在既有 keys 之外 **增加**读取 `field_allowlist[]` 的 `name`（及可选 display），填入 `expect_controls`（仍 ≤16）。

### 8.4 summary API

`summary_for_node` 返回增补（只读优先）：

```json
"cfm": {
  "compile_status": "",
  "coverage_real": 0.0,
  "hit_ai": null,
  "open_gaps": 0,
  "real_count": 0,
  "verified_count": 0,
  "ai_count": 0,
  "insufficiency_notes": [],
  "l1_qualified": false
}
```

`l1_qualified` 来自既有 gate，**并列**不得互相覆盖。  
仅当 `WRITE_ON_SUMMARY=1` 才允许 summary 触发 Align 刷新写盘。

### 8.5 新 API（最小集）

| Method | Path | 行为 |
|--------|------|------|
| POST | `/api/v1/projects/{pid}/nodes/{nid}/browser-explore/cfm/compile` | Compile(+可选 Enrich) |
| GET | `/api/v1/projects/{pid}/nodes/{nid}/browser-explore/cfm` | 读 prior/function/gap 摘要 |
| POST | `/api/v1/projects/{pid}/nodes/{nid}/browser-explore/cfm/gaps/run-batch` | **一键补跑**（主路径） |
| POST | `/api/v1/projects/{pid}/nodes/{nid}/browser-explore/cfm/gaps/{gap_id}/run` | 单条补跑（兼容） |

均走 `browser_explore` controller/service；权限同既有 explore。  
`summary.cfm` 增补：`gap_batch`（含 `active_job_id`）· `gap_verdict` · **`flow_graph`**（`build_cfm_flow_graph`）。

### 8.6 FE

- Workbench：**`PageFrame fullWidth`** + 双栏自适应；控件/冲突列表截断预览，去凌乱。  
- **`BusinessFlowGraphPanel`**：消费 `flow_graph`；补跑新增节点高亮。  
- 主按钮「**一键补跑**」→ `gaps/run-batch`；轮询切换 `active_job_id`。  
- 批次进度 + **缺口清单结案**；「继续逆向」**仅**看 `gate.qualified`。

---

## 9. 工作台节拍（≡方案 §10）

```text
Brief 核验
 → Compile（无 R1 也可）
 → Enrich（可关）
 → RefPack
 → 自由摸路
 → Align → GapSet 立即可见（清单）
 → 一键补跑（串行；跳过不拦）→ 再 Align
 → 清单结案
 → 确认摸路数据
 →（正交）L1 合格 → 继续逆向
```

---

## 10. WP 执行计划（≡方案 §11）— 停机节奏

| WP | 内容 | 主要文件 | 单测建议路径 |
|----|------|----------|--------------|
| WP0 | schema + 弱动作词表 + cfm_io | `cfm_schemas.py`, `cfm_weak_actions.py` | `tests/test_cfm_schemas.py` |
| WP0.5 | intent 归一+phase；Brief field_allowlist | `qualify.py`, `explore_brief.py` | `tests/test_cfm_intent_norm.py`, Brief 测例扩展 |
| WP1 | Compile | `cfm_compile.py` | `tests/test_cfm_compile.py` |
| WP2 | Enrich+机检 | `cfm_enrich.py` | `tests/test_cfm_enrich.py` |
| WP3 | RefPack+Brief 浅取 | `cfm_reference.py` | `tests/test_cfm_reference.py` |
| WP4 | Observe+Align+强制 GapSet+compare 扩展 | `cfm_observe.py`, `cfm_align.py`, `prior_compare.py`, `phase_runner.py` | `tests/test_cfm_align.py` |
| WP5 | 一键批次+结案+CDP后续跑 | `cfm_gap_run.py`, `service.py`, `phase_runner.py` | `tests/test_cfm_gap_batch.py` |
| WP6 | API summary/cfm 路由 | controller/service | `tests/test_cfm_api.py` |
| WP7 | FE 分层+补跑+三口径 | Workbench/ObservePanel | FE 回归清单 |
| WP8 | 真叶验收纪要（专名不进常量） | 独立纪要 md | AC 手工 |

节奏：口令 → WP0 → **确认可建 cfm 目录** → WP0.5 → WP1… 每 WP 停机。

---

## 11. 验收 AC（≡方案 §13 · 1:1）

| ID | 验证方式 |
|----|----------|
| AC-CFM-01 | tmp 空叶 Compile → empty，capabilities 业务=0 |
| AC-CFM-02 | 夹具结构化前置 → node_count == report 对账 |
| AC-CFM-03 | Enrich 前后 prior_map id/sources 深相等 |
| AC-CFM-04 | 无 quote 提案 → dropped_no_quote，不入库 |
| AC-CFM-05 | 入库建议均含 enrichment 四要素 |
| AC-CFM-06 | 人为加 ai_suggested verified 不得抬高 coverage_real 分母 |
| AC-CFM-07 | ref JSON 无逐步剧本键；Brief 字段仍白名单 |
| AC-CFM-08 | 仅 CRUD match 时细能力仍 prior_only 入 Gap |
| AC-CFM-09 | 弱动作 step 不升 verified_ok |
| AC-CFM-10 | conflict 后读 trace.success 不变；轮次上限 |
| AC-CFM-11 | ENRICH=0 仍 Compile→摸路钩子→Align |
| AC-CFM-12 | ripgrep 常量无厂商 path/业务专名（cfm_* 新码） |
| AC-CFM-13 | 无 R1 夹具 → partial/full 按 §7.2；有 PriorMap |
| AC-CFM-14 | 模拟 completed → gap_set 文件存在 |
| AC-CFM-15 | intent「编辑…改为…」或 phase=update → resolve=update |
| AC-CFM-16 | 有 field_allowlist → count>0；字段不进 coverage 分子 |
| AC-CFM-17 | API 同时返回 l1_qualified 与 coverage_real；FE「继续逆向」只绑前者 |

---

## 12. 风险对策（≡方案 §14）— 落码动作

| 风险 | 落码 |
|------|------|
| AI 污染真源 | schema origin；无升格实现；AC-03 |
| 幻觉 | 机检 quote；AC-04 |
| 补跑膨胀 | 默认 autorun/AI-gap 关；max rounds |
| context 过长 | Ref 截断+truncated |
| L1 混淆 | summary 三字段；AC-17 |
| Enrich 不稳 | try/except 降级 |
| 密钥 | strip_secrets 全 cfm 写盘 |
| 无 R1 空图 | Compile 先验为主；AC-13 |
| intent 误杀 | WP0.5；AC-15 |
| summary 写放大 | WRITE_ON_SUMMARY 默认 0 |
| CDP 争用 | Gap 串行租约 |

---

## 13. 结构门禁（≡方案 §12）

| 动作 | 门禁 |
|------|------|
| 本文档 | 已有目录内 · 允许 |
| `adapters/browser_use/cfm_*.py` | 已有目录内 · 允许 |
| 叶盘 `cfm/` | 须「可以创建叶内 cfm 目录」 |
| 新建顶层 CFM 包 | **禁止** |

---

## 14. 方案 § → FD § 映射表（对账真源）

| 方案条款 | FD 落点 | 覆盖 |
|----------|---------|------|
| 通用性门禁 1–5 | 文首门禁 | ✅ |
| 范围锁死表 | §0 / §2 Out | ✅ |
| §0.1–0.5 意图/分工/流程 | §0 | ✅ |
| §1 C1–C14 | §1 + §11 AC | ✅ |
| §2 In/Out/捏造 | §2 | ✅ |
| §3 双层/enrichment/RefPack/材料图 | §6 / §7.3–7.4 | ✅ |
| §4 路径 I/O / cfm 目录 | §5 | ✅ |
| §5.1 id 优先级 | §7.1 | ✅ |
| §5.2 合并九步/分母 | §7.2 | ✅ |
| §5.3 节点骨架 | §6.2 | ✅ |
| §5.4 证据/覆盖率公式 | §6.1 / §7.7 | ✅ |
| §5.5 Align 五态 | §7.7 | ✅ |
| §5.6 防假匹配+intent | §7.5–7.7 | ✅ |
| §5.7 GapSet 强制 | §6.8 / §7.7–7.8 / AC-14 | ✅ |
| §6 A–E 阶段 | §7 / §8 / §9 | ✅ |
| §6.3 全部 env | §4 | ✅ |
| §7 Observed/Gap/compare | §6.6–6.10 / §7 | ✅ |
| §8 兼容性 | §3.3–3.4 / §8 | ✅ |
| §9 模块切分 | §3.2 | ✅ |
| §10 工作台节拍 | §9 | ✅ |
| §11 WP0–WP8 | §10（+WP0.5） | ✅ |
| §12 结构门禁 | §13 | ✅ |
| §13 AC-01…17 | §11 | ✅ |
| §14 风险 | §12 | ✅ |
| §15 口令 | 文首 | ✅ |
| 附录 B/D 数据动机 | 不进规范性落码；验收用 WP8 纪要 | ✅（非代码条款） |
| 升格默认关 / 本版可不实现 | §0.3 / §2.2 / env | ✅ |
| Brief 读 field_allowlist | §8.3 / WP0.5 | ✅ |
| summary 写开关 | §4 / §8.4 | ✅ |
| 不改 reverse 谓词 | §2.2 / §3.3 | ✅ |

**对账结论（第二轮回印后）**：方案 v1.1.0 全部规范性条款均有 FD 落码锚点；无削减、无擅自扩（升格明确不做）。  
第二轮修补：Enrich Agent 五步与方案 §6.2 逐字对齐；`compile_status` 以方案 **full** 句为准钉死「R1 absent 不单独降 partial」。

---

## 15. 封板声明

1. 按本 FD WP0→WP8 落码 = 1:1 实现 PLAT-BU-CFM-v1.1.0。  
2. 若实现中发现方案歧义：以方案为准回写 FD 补丁，**禁止**静默改产品边界。  
3. 口令前禁止改业务实现码。  

**文档状态**：FD-BU-CFM-v1.0.0 已与方案 **两轮**全量映射封板（可 1:1 落码）；待口令编码。
