# REA · 平台通用逆向闭环 · 功能开发技术文档（FD）

**版本**：FD-v1.3 · 2026-11-10（一次 Job **drain** 耗尽 Capture Plan；队内仍一动作一观测）  
**策略/计划真源**：[`REA-平台通用逆向闭环升级-计划文档-2026-11-10.md`](./REA-平台通用逆向闭环升级-计划文档-2026-11-10.md)（**v1.3**）  
**本文角色**：把计划 **无折扣**落成可编码规格；AI/工程师须按本文 100% 落位；冲突时以计划 G1–G10 + 本文硬合同为准。  
**编码门禁**：**用户审过本文并明确授权前 → 禁止改业务码。**（本文落地 ≠ 已授权编码）  
**产品节奏（FD-v1.3）**：一次逆向默认 **drain 耗尽** Capture Plan pending（`ARW_CAPTURE_DRAIN=1`）；队内仍一 op 一观测；`=0` 回退每 Job 一 op。整改真源见 [`REA-一次逆向全量取证队列-整改方案-2026-11-10.md`](./REA-一次逆向全量取证队列-整改方案-2026-11-10.md)。  
**绝对禁止**：新增必填操作台/向导页；OpenAPI path 进可调用 binding；编造金样；放宽 `unit_verified`；把 slice 文案写成全功能完成；厂商 URL/开单语义进默认主路径；改 R2–R5 状态机相位集合（仅可增 payload 字段）；**未显式 `closure_mode=slice` 时不得放宽「任一 unit_blocked → r5_blocked」现网硬门**。  
**新建项目自带**：点逆向即走 ensure →（checked 后）ledger/plan → Web-REA（关闸除外）；零开通。

**上游实据（实现不得忽略）**：平台透析、样例透析 D1–D7、2026-11-10 推演 A–D；**终轮基线（本机 2026-11-10）**：`pytest tests/test_web_rea_orchestrate.py tests/test_resource_map_*.py` → **27 passed**；`LOCKED_WEB_CLI==46`；`is_web_rea_enabled("")==True`；`DEFAULT_TIERS=L0–L5`；现网 `_build_scenario_for_op` **无** `capture`/`response_body`（§13 补齐目标）。

---

## 0. 阅读地图（落码顺序 = 章节顺序）

| 序 | 章 | 内容 |
|----|----|------|
| 1 | §1 | 总架构与插入点 |
| 2 | §2 | Gap Ledger |
| 3 | §3 | Capture Plan + 续捕 |
| 4 | §4 | Web-REA 按 plan 执行 + 金样 |
| 5 | §5 | 观察回写 / 可点击性 |
| 6 | §6 | R5 结案 full/slice |
| 7 | §7 | reverse_jobs / FE 只读摘要挂钩 |
| 8 | §8 | 配置 / reasons |
| 9 | §9 | 文件与函数清单 |
| 10 | §10 | 单测验收矩阵 |
| 11 | §11 | 闭环自检（复盘） |
| 12 | **§13** | **Web-REA 最强能力增强（WP-E · P0–P2）** |

> 落码包顺序：先 §1–§10 主闭环（FD-v1.1），同迭代或紧随落地 **§13 P0**；P1/P2 可同授权整包或分里程碑，但规格已全量钉死。

---

## 1. 总架构

### 1.1 目标数据流（单次 R1，可多 Job 续跑）

```text
run_leaf_reverse_pipeline                 【插入序 ≡ 现网 reverse_jobs 行锚 + §7.1】
  ├─ ensure_leaf_resource_map             【已有 · ≈436】
  ├─ standby / 业务流选择 / checked_actions【已有 · ≈483 · 禁止跳过】
  ├─ ★ build_gap_ledger                   【新 · 必须在 checked 之后】
  ├─ ★ ensure_capture_plan (续捕)         【新】
  ├─ capture_form_scenario (可选)         【已有·旁路 · ≈603】
  ├─ （既有 HAR/gold 对照段）
  ├─ ★ run_web_rea_orchestrate(plan)      【改 · ≈835 · 仅 active 一 op】
  ├─ ★ refresh_gap_ledger + advance_plan  【新】
  ├─ expand_capability_units + bind       【已有】
  ├─ M3 annotate                          【已有】
  └─ artifacts 摘要（gap/plan/closure_hint）【新 · 软失败】
…
run_r5_code_and_live_verify
  └─ 默认 closure_mode=full ≡ 现网「blocked_n>0 → r5_blocked」；仅显式 slice 改 scope
```

### 1.2 落盘根（禁止第三套证据根）

```text
{叶根}/先验/资源图/v1/
  提案.json               # 已有
  包.json                 # 已有
  报告.json               # 已有
  缺口台账.json           # 新
  捕获计划.json           # 新

{Job R1}/
  unit_bindings.json      # 已有·增强写入
  web_rea/v1/report.json  # 已有·增 passive/active/capture_plan_ref
  web_rea/v1/scenarios/{op_id}/
    scenario.json
    result.json
    har/…                 # 若 CLI/投影能分离则放这；否则记 har_path 指向 R1/har 内文件
```

### 1.3 子系统边界

| 模块 | 可以 | 不可以 |
|------|------|--------|
| `gap_ledger.py` | 聚合状态、算 next_action | 调 REA CLI、写 binding |
| `capture_plan.py` | 建队/续跑/推进状态 | 并行多个 running、重置已 captured（除非显式 `force_reset=1`） |
| `web_orchestrate` | 按 plan 单 op 捕获、投影 binding/gold | 无 plan 时仍可被动观察；禁止 OpenAPI path |
| `gold_from_capture.py` | 从 HAR/scenario **抽取**金样 | 编造行 |
| `closure.py` / R5 段 | full/slice 判定 | 取消 r5_blocked 诚实性 |
| FE | 只读展示 artifacts 摘要 | 新必填页、强制多点才能 R5 |

---

## 2. Gap Ledger（A1 / A3 / A7）

### 2.1 入口

```python
# app/features/resource_map/gap_ledger.py
def build_gap_ledger(
    *,
    leaf_dir: Path,
    r1_dir: Path | None,
    pack: dict | None,
    object_keys: dict[str, str],
    coverage: dict | None,
) -> dict:
    """聚合 op 缺口；原子写 leaf_dir/先验/资源图/v1/缺口台账.json；永不 raise。"""
```

### 2.2 Schema（硬）`arw.resource_map.gap_ledger.v1`

| 字段 | 类型 | 约束 |
|------|------|------|
| `schema` | str | 固定上值 |
| `updated_at` | str | ISO8601 |
| `object_keys` | object | 可空 |
| `coverage_state` | str | 来自 pack.coverage.state，可空 |
| `ops[]` | list | 见下 |
| `summary.total/ready/blocked` | int | |
| `summary.catalog_miss` | bool | coverage miss 含 openapi **或** op 全无 hint 且 keys 非空却无 openapi 命中 |
| `summary.suggested_closure` | str | `slice` \| `full` \| `unknown` |

**ops[] 每项**：

| 字段 | 说明 |
|------|------|
| `op_id` / `title` | 非空其一 |
| `has_op_hint` | bool |
| `clickable` | `{text, selector, role}` 均可 null |
| `has_har` / `has_binding` / `has_gold` | bool；gold = 绑定行 gold_samples≥GOLD_SAMPLES_MIN 或单测夹具等价 |
| `unit_status` | `unit_verified` \| `unit_blocked` \| `unknown` |
| `block_reasons` | list[str] |
| `next_action` | 枚举：`none` \| `observe` \| `doc_fetch` \| `p1b_retry` \| `capture_scenario` \| `manual_har` \| `recapture` |
| `reasons` | 如 `catalog_miss` |

### 2.3 聚合源（优先级）

1. `pack.op_hints`  
2. `r1_dir/checked_actions.json` → `parallel_actions`  
3. `r1_dir` 内 `capability_units`（若有）  
4. `r1_dir/unit_bindings.json`  
5. 磁盘：`web_rea/v1/scenarios/{op_id}/`、`R1/har/*`  

同 `op_id` 合并；**禁止**为 catalog_miss 叶虚构 op。

### 2.4 next_action 规则（确定性）

```text
IF catalog_miss AND ops 空 → 叶级 summary 提示 observe/doc_fetch/p1b_retry（ops 可空列表）
IF NOT clickable.text|selector|role → observe（或 keep capture 若仅缺 selector 但有 text→仍可 capture_scenario）
IF NOT has_har OR NOT has_binding → capture_scenario
IF has_binding AND NOT has_gold → recapture
IF unit_verified AND has_gold → none
```

### 2.5 suggested_closure

```text
ready_non_noop = verified 且非 noop
blocked_non_noop = blocked 且非 noop
IF blocked_non_noop==0 AND ready_non_noop>0 → suggested_closure=full
ELIF ready_non_noop>0 → slice
ELSE unknown
```

---

## 3. Capture Plan（A2 / A10 / B5）

### 3.1 入口

```python
# app/features/resource_map/capture_plan.py
def ensure_capture_plan(
    *,
    leaf_dir: Path,
    ledger: dict,
    force_reset: bool = False,
) -> dict:
    """读或建 capture_plan.json；续捕保留 captured；返回 plan dict。"""

def select_active_op(plan: dict) -> dict | None:
    """返回唯一应 running 的 queue 项；若有 running 直接返回它；否则首个 pending。"""

def mark_op_status(plan: dict, *, op_id: str, status: str, **paths) -> dict:
    """推进状态；保证 running 至多 1 个。"""
```

### 3.2 Schema `arw.resource_map.capture_plan.v1`

```json
{
  "schema": "arw.resource_map.capture_plan.v1",
  "updated_at": "<iso>",
  "policy": {
    "one_action_one_observe": true,
    "read_before_write": true
  },
  "queue": [
    {
      "seq": 1,
      "op_id": "View",
      "title": "查看",
      "status": "pending",
      "scenario_path": null,
      "har_path": null,
      "binding_ok": false,
      "gold_ok": false,
      "reason": ""
    }
  ],
  "active_seq": null
}
```

`status` ∈ `pending|running|captured|failed|skipped`。

### 3.3 建队排序（read_before_write）

优先级（稳定排序，同级按 op_id 字典序）：

1. 只读类：`lookup` / `View` / `Query` / title 含「查询|查看|列表」  
2. 其它非写  
3. 写/导出：`Save|Submit|Delete|Export|Draft|分录|Entry` 等（子串匹配，大小写不敏）

仅纳入 ledger 中 `next_action∈{capture_scenario,recapture}` 或尚未 `has_binding` 的 op；已 `unit_verified` 且 `has_gold` → 可不入队或入队即 `skipped`+reason=`already_verified`。

### 3.4 续捕（A10）

- 默认 **不** `force_reset`：已有 plan 时合并新发现的 op（append pending），**保留**已 captured 的路径字段。  
- `force_reset` 仅当环境变量 `ARW_CAPTURE_PLAN_RESET=1` 或调用方显式传入。  
- 每次 R1（默认 drain）：循环 `select_active_op` → 标 `running` → Web-REA **单次只跑该 op** → `captured|failed|skipped`；写类默认 skipped（`ARW_WEB_REA_ALLOW_WRITES`）；预算/连续失败可中止续跑。  
- `ARW_CAPTURE_DRAIN=0`：回退为每 Job 仅一 op。

---

## 4. Web-REA 按 Plan 执行（B1–B4 / B6–B8 / A9）

### 4.1 改 `run_web_rea_orchestrate` 签名（兼容）

```python
def run_web_rea_orchestrate(
    *,
    r1_dir: Path,
    project_id: str,
    base_url: str = "",
    form_id: str = "",
    verb: str = "",
    op_manifest: list[dict] | None = None,
    cdp_endpoint: str | None = None,
    vendor_plugin: VendorPlugin | None = None,
    force_enabled: bool | None = None,
    capture_plan: dict | None = None,       # 新：若提供，L0 主动档仅跑 active op
    active_op_id: str | None = None,        # 新：可显式指定；优先于 plan.active
) -> dict:
```

### 4.2 L0 行为合同

| 条件 | 行为 |
|------|------|
| 关闸 | 同现网 skipped |
| **主路径**（`reverse_jobs` 传入 plan） | **仅** active op 调 `capture-browser-scenario`；目录 `scenarios/{op_id}/` |
| 无 clickable | 跳过主动；`no_selector`；可被动 list/inspect/observe（B4） |
| plan 空 / catalog 冷启动 | 被动观察 + `observe_candidates.json`；**不**批量主动点 |
| **无 plan 且为单测/兼容调用** | 保持：被动 + 既有 HAR 检视；**不**恢复「一次点全 ops」主动批量（计划 G4）；既有 `test_web_rea_orchestrate` 不依赖「全 ops 主动成功」则只更新期望为分栏/跳过原因 |

### 4.3 报告增补（B2）

在既有 `report.json` 增加（保持原 inventory）：

```json
{
  "capture_plan_ref": "<abs or leaf-rel path>",
  "active_op_id": "Save",
  "passive": { "used": ["list-browser-targets"], "skipped": {} },
  "active": {
    "used": ["capture-browser-scenario"],
    "per_op": { "Save": { "ok": true, "har_path": "...", "bindings": 1, "gold": 2 } },
    "skipped": {}
  },
  "closure_hint": { "suggested_mode": "slice", "blocking_ops": ["Export"] }
}
```

### 4.4 活证绑定（B3）— 续禁 OpenAPI path

- 从**本 op** scenario result / 新 HAR 抽 path → 写入 `unit_bindings.json` 行：  
  `op_id`, `api_binding{mode,method,path,recorded_response}`, `har`, `gold_samples`, `source=web_rea.scenario|web_rea.har`  
- **禁止**读取 pack.op_hints.meta_path 写入 api_binding.path。

### 4.5 写 op 金样合同（A9）

```python
# app/features/resource_map/gold_from_capture.py
def extract_gold_samples_from_capture(
    *,
    har_path: Path | None,
    scenario_result: dict | None,
    min_samples: int,
) -> list[dict]:
    """
    从响应 JSON/表格行确定性抽取 samples；不足 min_samples 返回已有（可空）。
    禁止合成假业务字段值。
    """
```

- 成功绑定后：`gold_samples = len(samples)` 写入 binding 行；若 `< min_samples` → plan 项可标 `captured` 但 `gold_ok=false`，ledger `next_action=recapture`。  
- `min_samples` 默认 `GOLD_SAMPLES_MIN`（从 `reverse_jobs` 或共享常量导入，避免魔法数分叉；允许 `app/features/projects/constants` 若已有则复用，**无则**在 resource_map 读 env `ARW_GOLD_SAMPLES_MIN` 默认 2）。

### 4.6 L5（B6）

优先使用 `plan.queue` 中已 `captured` 且存在的 `har_path`；否则回退现网 `_iter_har_files`。  
**与 §13.E3 衔接**：有合格 scenario Evidence（含 network response_body）时，优先 `environment-build` 该 Evidence，而非仅 HAR dry-run。

### 4.7 Scenario 构造须服从 §13.E1（P0）

`_build_scenario_for_op` / 写出的 `*.scenario.json` **必须**满足 §13.E1 硬字段（connect 优先、capture.network+response_body、detail=summary、secrets 仅 env 名）。本节旧「最小 click」描述被 §13 **覆盖增强**，不得回退成无 body 的空壳 scenario。

---

## 5. 观察回写与可点击性（A4 / A5）

### 5.1 观察候选

Web-REA 被动/冷启动写出：

`R1/web_rea/v1/observe_candidates.json`  
`schema=arw.web_rea.observe_candidates.v1`  
项：`{text, role, selector, source_ref:{channel:observe, rel_path, locator}}`

### 5.2 观察回写（对齐计划 A4 · 稳妥钉死）

计划 A4「proposer → Map 升格」在本 FD 的**等价落地**（禁止假业务面）：

1. Web-REA 写出 `observe_candidates.json`（含 `source_ref`；无则丢弃）。  
2. **不**经 promote 把观察结果升为新的 `validated` op_hint（防 catalog 外造 op）。  
3. **只补**：`gap_ledger.clickable`、`capture_plan` 的 text/selector/role、`build_op_manifest_patch` 可点击字段；不定案、不写 binding。  

→ 满足计划 A4；**明确不**用观察扩业务面集合。

### 5.3 M1 patch

`build_op_manifest_patch`：继续输出 text；若 ledger/plan 有 selector/role 则填入（现为 null）。`merge_op_manifest`：已有 selector **不覆盖**（保持现网）。

---

## 6. R5 结案（C1–C4）· **不破现网硬门**

### 6.1 Job payload 字段

```json
{
  "closure_mode": "full",
  "closure_suggested": "slice",
  "slice_unit_ids": ["<unit_id>", "..."],
  "gap_ledger_summary": { "ready": 1, "blocked": 7, "catalog_miss": false }
}
```

**解析优先级（钉死 · 对齐计划「建议≠默认执行」）**：

```text
1) request body.closure_mode 若 ∈ {full, slice} → 用之
2) else job payload.closure_mode 若 ∈ {full, slice} → 用之
3) else → closure_mode = "full"   # ≡ 现网：全单元门禁；禁止默认 slice
```

- `closure_suggested`：只来自 ledger `summary.suggested_closure`，写入 artifacts/payload **只读建议**，**绝不**单独改变相位。  
- `slice`：**仅**当调用方显式传入；并应带 `slice_unit_ids`（非空）。若 `closure_mode=slice` 且 ids 空 → 自动填「当前 unit_verified 且非 noop」；若仍空 → `r5_blocked` + `slice_empty`。

### 6.2 判定（改 `run_r5_code_and_live_verify` 单元门禁段）

```text
IF closure_mode != "slice":
    # 现网语义保留（默认路径）
    units_scope = 全部 units
    # 兼容：ARW_R5_FULL_COUNT_NOOP!=1 时，noop 不计入「撑满 full」——
    # 但 unit_blocked 的业务单元仍挡门（与现网「任一 blocked→r5_blocked」一致：
    #   业务 blocked 仍在 scope 内）
    # 钉死：默认 full 路径 = 现网同一条件：blocked_n>0 → r5_blocked
    # noop 排除仅用于「suggested_closure=full」的建议算法，不改变默认 R5 硬门
    USE_LEGACY_GATE = True
ELSE:
    USE_LEGACY_GATE = False
    units_scope = filter by slice_unit_ids（规则见上）
    IF NOT ARW_R5_FULL_COUNT_NOOP: 从 scope 排除 noop
    IF scope 内存在 unit_blocked → r5_blocked
    ELSE → 现网成功相位路径 + payload.closure_mode=slice

IF USE_LEGACY_GATE:
    # 一字不改现网：blocked_n = units_summary.blocked；>0 → r5_blocked
    保持 reverse_jobs 现有分支
```

报告/payload 必须含：`closure_mode`（默认 `full`）、`closure_suggested`、`slice_unit_ids`、`gap_pending_ops`。

### 6.3 文案

- 未显式 slice：行为与文案与现网一致（可附「建议切片结案」只读提示）。  
- 显式 slice：显示「切片结案（非全功能）」；禁止译成全功能完成。

### 6.4 流草稿（A6 · 可选后置）

可另函数 `draft_flow_from_verified_units(units)->dict`，写入 profile 草稿；**不**自动 verify/injectable。本 FD 首包可实现为 no-op 导出 + 单测 skip，但函数文件占位推荐首包就做最小实现（nodes=已 verified op 线性边）。

---

## 7. 挂钩 `reverse_jobs` / FE

### 7.1 `run_leaf_reverse_pipeline` 插入顺序（钉死 · 对齐现网行序）

现网锚点：`ensure≈436` → `checked_actions≈483` → `capture_form≈603` → `web_rea≈835` → expand/bind/M3。

```text
A. ensure_leaf_resource_map                    【已有·保留位置】
B. standby / 业务流选择 / 写 checked_actions   【已有·保留】
C. ★ 此处才：build_gap_ledger（pack ∪ checked ∪ 已有 r1）
D. ★ ensure_capture_plan（续捕）
E. capture_form_scenario + HAR/gold 对照       【已有·保留】
F. select_active_op → mark running
G. run_web_rea_orchestrate(plan, active_op_id)
H. mark_op_status + extract_gold + 写 bindings
I. build_gap_ledger 再刷；artifacts 摘要
   （gap_ledger_path, capture_plan_path, closure_suggested, capture_active_op）
J. expand/bind/M3                              【已有·保留】
```

**禁止**在 `checked_actions` 写入之前建最终 plan（可先空跑 ledger，但 `ensure_capture_plan` 必须以 C 步为准）。  
C–I **全部** try/except：失败记 `artifacts["gap_plan_error"]=ExcName`，不打穿 R1。

### 7.2 FE（最小）

- **不**新增页面。  
- 只读：「下一步取证：{op}」「建议结案：{closure_suggested}」（非自动改 R5）。  
- R5：**默认不传 body** → 后端 `full`（现网硬门）。可选控件显式传 `closure_mode=slice` + ids（非必填）。

### 7.3 API

`POST .../jobs/{id}/r5` body 可选：

```json
{ "closure_mode": "full" | "slice", "slice_unit_ids": ["..."] }
```

无字段 → **`full`（现网）**。

---

## 8. 配置 / reasons / LLM（A8）

| 环境变量 | 默认 | 含义 |
|----------|------|------|
| `ARW_WEB_REA_ENABLED` | 现网 on | 关闸回退 |
| `ARW_RESOURCE_MAP_ENABLED` | 现网 on | 关闸无 ledger/plan（或 ledger 空跳过） |
| `ARW_CAPTURE_PLAN_RESET` | 0 | 1=重建 plan |
| `ARW_R5_FULL_COUNT_NOOP` | 0 | 仅影响 `closure_suggested` 算法是否把 noop 当 ready；**不**改变默认 R5 硬门 |
| `ARW_GOLD_SAMPLES_MIN` | 2 | 与 GOLD_SAMPLES_MIN 对齐 |
| `ARW_RESOURCE_MAP_LLM_PROPOSER` | 0（关） | **A8**：若开，proposal 须 `drafted_by=llm` + `source_ref`；**不得**单独 validated（延续 resource_map FD-v0.4.4） |
| （§13 增补） | 见 **§13.6** | `ARW_WEB_REA_SCENARIO_DETAIL` / `REQUIRE_RESPONSE_BODY` / `PREFER_CDP_CONNECT` / `AGENTENV` / `HAR_INVENTORY` / `DEEP` |

reasons 字符串（稳定，供单测）：  
`catalog_miss` · `no_selector` · `capture_failed` · `gold_insufficient` · `slice_empty` · `plan_exhausted` · `web_rea_disabled` · `missing_response_body` · `body_over_limit` · `scenario_schema_mismatch` · `cdp_unreachable_fallback_launch` · `cdp_no_target_fallback_launch` · `cdp_connect_scenario_failed_fallback_launch` · `agentenv_skipped` · `deep_disabled` · `body_limits_legacy`

---

## 9. 文件与函数清单（落码勾销）

### 9.1 新建（均在已有目录，**不新建顶层目录**）

| 路径 | 职责 |
|------|------|
| `app/features/resource_map/gap_ledger.py` | build/read/write ledger |
| `app/features/resource_map/capture_plan.py` | ensure/select/mark |
| `app/features/resource_map/gold_from_capture.py` | extract gold |
| `app/features/projects/closure.py` | resolve_closure_mode · filter_units_for_closure · suggested_closure |
| `tests/test_gap_ledger.py` | |
| `tests/test_capture_plan.py` | |
| `tests/test_closure_mode.py` | |
| `tests/test_gold_from_capture.py` | |
| `tests/test_web_rea_plan_driven.py` | |

### 9.2 修改

| 路径 | 改动 |
|------|------|
| `resource_map/__init__.py` | ensure 末尾可调 ledger（可选）或仅由 reverse_jobs 调 |
| `resource_map/inject.py` | patch 填 clickable |
| `resource_map/README.md` | 增 ledger/plan |
| `adapters/rea/web_orchestrate.py` | plan 驱动 L0；报告分栏；observe_candidates；**§13 E1–E5** |
| `adapters/rea/scenario_contract.py` | **新** §13.E1 构造/校验 scenario JSON |
| `adapters/rea/har_inventory.py` | **新** §13.E2 HAR 模板库存 |
| `adapters/rea/agentenv_bridge.py` | **新** §13.E3 environment-build/export + withheld |
| `adapters/rea/evidence_refs.py` | **新** §13.E1 evidence_id / 本地引用归一 |
| `adapters/rea/README.md` | 同步 §13 |
| `reverse_jobs.py` | §7.1 挂钩；artifacts 摘要 |
| `reverse_jobs.run_r5_*` / `service.r5` / `controller` | closure body |
| `前端 reverseJobModel.ts`（可选最小） | 只读摘要文案 |
| 计划文档附录勾销 | 实施后改「已落地」 |

### 9.3 不改

- R2/R3 裁决语义；`GOLD_SAMPLES_MIN` 门禁数值可共享但不得放宽「无样也绿」  
- `capture_scenario.py` 厂商开单主逻辑（旁路保留）  
- 禁止新建 `src/` 外顶层模块目录  

---

## 10. 单测验收矩阵（必须全绿才算 FD 落地）

| ID | 断言 |
|----|------|
| T-A1 | S0 叶：ledger.catalog_miss=true，ops 不虚构 openapi op |
| T-A2 | 多 op 建队：同时 running≤1；读类 seq 小于写类 |
| T-A3 | 续捕：第二次 ensure_capture_plan 保留 captured |
| T-A9 | 夹具 HAR 含 2 行 → gold≥2；空体 → gold_ok false 不编造 |
| T-B1 | orchestrate+plan：只生成 1 个 active op 的 scenario 目录 |
| T-B2 | report 含 passive/active |
| T-B3 | binding.path 不来自 meta_path |
| T-B8 | WEB_REA=0 → skipped，无 plan 副作用强制 |
| T-C1 | **默认无 body → closure_mode=full**；与现网任一 blocked→r5_blocked 一致 |
| T-C2 | 显式 full + 业务 blocked → r5_blocked（noop 不撑满 suggested_closure） |
| T-C3 | **显式** slice + lookup 已绿 → 可过单元门；报告标 slice |
| T-C4 | `test_units_advance_and_r5` 等旧门禁用例 **不改断言仍绿**（因默认 full） |
| T-REG | `test_web_rea_*` · `test_resource_map_*` · 逆向包 · deep_check 绿；新增 plan/ledger/gold/closure 测 |
| T-E1 | scenario JSON 含 network+response_body；缺则校验失败不静默 |
| T-E1b | report/ledger 含 evidence_ref 或 har_path；summary detail 标志位 |
| T-E1c | cdp 可达且有 target 时 scenario 为 connect + **非空 target_id** |
| T-E1c2 | connect 调用失败夹具 → 仅一次 launch 回退；reasons 含 `cdp_connect_scenario_failed_fallback_launch` |
| T-E1d | scenario 含 `capture.limits` 且 `max_network_body_bytes≥262144`（非 `BODY_LIMITS=legacy`） |
| T-E1e | 夹具 body unavailable → 不得 has_gold/captured 成功；`evidence_ref.limitations` 非空 |
| T-E2 | 夹具 HAR → inventory 按 method×path-template 分组；含 limitations 字段 |
| T-E3 | 有 body 的 capture → environment-build 被调用或显式 skipped+reason；withheld 列表可空 |
| T-E3b | 无 body → agentenv skipped=`missing_response_body`，不假绿 |
| T-E4 | 静态 bundle 结论可写入 ledger 备注；不单独 validated binding |
| T-E5 | 默认关；`ARW_WEB_REA_DEEP=1` 才出现 deep steps |
| T-E-REG | WEB_REA=0 时 §13 全跳过；R5 默认 full 旧测仍绿 |

---

## 11. 闭环自检（文档复盘 · 实施前）

| 检查项 | 结论 |
|--------|------|
| 缺口可见？ | Ledger ✓ |
| 下一刀清晰？ | Plan + next_action ✓ |
| 一动作一观测？ | active 单 op ✓ |
| 活证定案？ | binding+gold from capture ✓ |
| 贫资料诚实？ | catalog_miss，不造 op ✓ |
| 结案不偷换？ | 默认 full≡现网；建议 slice 只读；显式 slice 才放宽 ✓ |
| noop 不撑满建议？ | suggested_closure 算法排除 noop ✓ |
| 续捕？ | A10 ✓ |
| 建 plan 时机？ | checked_actions **之后** ✓ |
| 不增必填 UI？ | G9 + §7.2 ✓ |
| 不伤主链/R5 硬门？ | 默认 full + 软失败 + 关闸 + T-C4 ✓ |
| R6？ | 非目标 ✓ |
| 材料「自动变够」？ | **非承诺** ✓ |
| D5 bundle？ | 可选；不挡闭环（计划本可选）✓ |
| Web-REA 最强 P0–P2？ | **§13 全量规格已钉**；默认不破主链 ✓ |
| §1.1 与 §7.1/现网行序一致？ | **v1.2.2 已钉**（checked 在 ledger/plan 前）✓ |
| connect 有 target_id + 失败回退？ | **§13.1.2c / E-G7** ✓ |

### 11.1 终轮兜底审核指纹（2026-11-10 · 机读 · 禁止捏造）

| 指纹 | 实据 |
|------|------|
| 插入序 | `reverse_jobs.py`：ensure≈436 → checked≈483 → `capture_form_scenario`≈603 → `run_web_rea_orchestrate`≈835 |
| R5 硬门 | `blocked_n = units_summary.blocked`；`>0` → `phase=r5_blocked`（约 1994–2053 行） |
| Agent 不定案 | `resource_map/pack.py`：`forbid_openapi_path_binding: True`；`promote` 唯一定案；proposer 只出 proposals |
| Web-REA 默认 | `web_rea_config`：enabled 默认 True；`DEFAULT_TIERS=L0–L5`；`LOCKED_WEB_CLI==46` |
| 现网 scenario 缺口 | `_build_scenario_for_op` 仅 `baseURL/name/secrets/steps`，**无 capture.network.response_body**（本机打印确认） |
| 基线测 | `test_web_rea_orchestrate` + `test_resource_map_*` → **27 passed**（6.10s） |
| 官方对齐 | scenario 须 `response_body` 才有 AgentEnv state；connect 需 loopback CDP + target；limits 默认偏小须显式抬高 |
| 业界同构 | HAR+body→库存/客户端（Hermes/derive-client）；discover→curate→generate（mitm2openapi）≡ Agent 提议 / 活证定案 |

**复盘结论（v1.2.2）**：站位最优；Web 轨规格达官方最强可用组合；默认落地不破链。发现并已一步修正：§1.1 漏 checked、connect 缺 target_id/回退。

**实施状态（2026-11-10）**：已按本文落码；核心单测 **51 passed**（web_rea / resource_map / gap·plan / closure / units·r5 / evidence）。准生产：关闸可回退；默认 R5 full 硬门保留。

---

## 13. Web-REA 最强能力增强（WP-E · 仅 Web · 全量规格）

**范围**：只增强 **Web** 轨 REA（被动观察 / scenario / HAR Evidence / AgentEnv / 静态 Web 包图）。不扩展原生二进制引擎。  
**原则**：全部挂在现有 `web_orchestrate` / R1 证据旁路；**失败只记 reason**；`ARW_WEB_REA_ENABLED=0` 时 §13 与编排一并跳过；**不改** R2–R5 默认硬门。  
**真源**：REA `browser-scenario-contract` · `browser-observation` · `agent-environments` · skill「Plan broader investigations」· 本会话 P0–P2 差距表。

### 13.0 与主闭环关系

```text
Capture Plan 选出 active op
    → §13.E1 构造「最强」scenario（connect + network body + summary）
    → capture-browser-scenario
    → §13.E1 归一 evidence_ref → ledger / plan / bindings
    → §13.E2 HAR/网络库存投影（观察面≠完整服务端合同）
    → §13.E3 AgentEnv build（有 body 才建；withheld 列表）
    → （可选）§13.E4 静态 bundle 结论回写 next_action 提示
    → （可选深档）§13.E5 ARW_WEB_REA_DEEP=1
主链 expand/bind/R5 不变
```

### 13.1 E1 · P0 Scenario 合同 + 真会话 + Evidence 引用（必做）

#### 13.1.1 模块

`adapters/rea/scenario_contract.py`

```python
def build_strong_web_scenario(
    *,
    base_url: str,
    op: dict,
    cdp_endpoint: str,
    cdp_reachable: bool,
    secret_user_env: str = "ARW_WEB_USER",
    secret_password_env: str = "ARW_WEB_PASSWORD",
) -> dict | None:
    """无 clickable → None；有则返回可过官方 schema 的 scenario dict。"""

def validate_strong_web_scenario(scenario: dict) -> list[str]:
    """返回缺失字段 reasons；空列表=通过。"""
```

#### 13.1.2 硬字段（缺一不可 · 否则主动档跳过并 reason）

| 字段 | 合同 |
|------|------|
| `browser.mode` | 见 **§13.1.2c**（connect 优先 + `target_id` + 失败回退 launch） |
| `start_url` / `baseURL` | 非空 HTTP(S)；官方形态优先 `{ "url": "..." }` |
| `actions` / `steps` | ≥1；一 op 一主动作（可含前置 navigate/wait）；对齐一动作一观测 |
| `capture.events` | **必须含** `network` |
| `capture.network.response_body` | **必须 true**（AgentEnv/金样强依赖；官方：无 body 则环境无 state） |
| `capture.network.request_body` | **默认 true**（写 op / 金样入参依赖；可被 op 显式关） |
| `capture.limits` | **必须显式写出**（禁止依赖官方默认偏小体积分档导致「看似有 body、实则 truncated/unavailable」） |
| `capture` 可选 | `dom` / `accessibility` 当 next_action 需点选补全时开 |
| CLI/`--detail` | 默认 **`summary`**；完整父 Evidence 落到 `scenarios/{op}/evidence/` 或 result 内 retained 引用 |
| `secrets` | 只写 env **名**，禁止明文密码 |
| 词表 | 优先官方 `actions` + `locator`；现网兼容 `steps`/`selector` 时由 `scenario_contract` **归一**后再交给 CLI；归一失败 → reason=`scenario_schema_mismatch`，主动档跳过 |

#### 13.1.2c `browser.mode=connect` 合同（钉死 · 对齐 browser-scenario-contract）

> 实据：官方 connect **仅接受 loopback 显式端口 CDP**，且须带 **`target_id`**（先 `list-browser-targets`）；launch 使用临时 profile，**不能**复用已登录会话。  
> 实据：上游曾报告 connect 在部分版本对可用 CDP 仍 `execution_failure`、同形 launch 成功（morluto/rea#7167）→ **不得**把「prefer connect」写成无回退的硬失败。

| 步骤 | 合同 |
|------|------|
| 1 | `cdp_reachable(endpoint)`；否 → 直接 `launch` + reason=`cdp_unreachable_fallback_launch` |
| 2 | 是 → `list-browser-targets` 取 `target_id`；无可用 target → `launch` + reason=`cdp_no_target_fallback_launch` |
| 3 | 写出 scenario：`browser.mode=connect` + `cdp_endpoint` + **`target_id`** |
| 4 | `capture-browser-scenario` 若失败且 reason/返回码像 connect 执行失败 → **同 op 一次**改写为 `launch`（须有 `executable_path` 配置源）重试，reason=`cdp_connect_scenario_failed_fallback_launch` |
| 5 | launch 仍失败 → 主动档失败记名；**被动观察 / 旧 HAR 检视 / 厂商旁路**照常 |

禁止：无 `target_id` 的「空壳 connect」；禁止无限重试；禁止把 connect 失败标成 captured 成功。

#### 13.1.2b `capture.limits` 体积分档（钉死 · 对齐 REA agent-environments）

> 官方默认常为：`max_network_body_bytes≈64KiB`；超限 → body `unavailable` / content event 整段丢失 → AgentEnv **无 state 可服**、金样抽行失败。  
> 本平台 **不得**静默吃默认；`build_strong_web_scenario` 必须写入下列下限（可用环境变量抬高，**禁止压低到低于下表**除非显式 `ARW_WEB_REA_BODY_LIMITS=legacy` 且 reason 记名）。

| 字段 | 平台默认下限 | 含义 |
|------|-------------|------|
| `max_network_body_bytes` | **262144**（256 KiB） | 单响应可保留正文上限 |
| `max_network_body_allocation_bytes` | **12582912**（12 MiB） | 含 base64/红账膨胀后的分配预算 |
| `max_event_allocation_bytes` | **12582912** | 单事件（含 headers+content）预算 |
| `max_total_event_allocation_bytes` | **67108864**（64 MiB） | 整场 scenario 事件总预算 |

落盘与诚实声明（强制）：

1. scenario JSON 内写出上述 `capture.limits`（与 CLI 入参一致）。  
2. 捕获后若 Evidence/omissions 出现 `unavailable` / `network-content` 省略 / `truncated` 等价标记 →  
   - `evidence_ref.limitations[]` **必含**可读短句（如 `response_body_unavailable_over_limit`）；  
   - ledger/plan：**禁止**标 `has_gold=true` / `captured` 成功若该 op 依赖的业务响应体缺失；改为 `failed|partial` + `next_action=recapture` + reason=`missing_response_body|body_over_limit`。  
3. AgentEnv（E3）：`has_response_body` 判定须排除「仅有 metadata、body unavailable」；否则 `skipped` + `missing_response_body`。  
4. report 增补可选字段：`body_limits_applied: {…}`（便于单测对账）。

#### 13.1.3 Evidence 引用归一 · `evidence_refs.py`

每 op 成功后写入（plan 项 + ledger 项 + report.active.per_op）：

```json
{
  "evidence_ref": {
    "kind": "rea_evidence_id|local_path",
    "evidence_id": "<若CLI返回>",
    "parent_evidence_id": "<若有>",
    "local_paths": [".../result.json", ".../*.har"],
    "limitations": []
  }
}
```

无官方 ID 时允许仅 `local_paths`（kind=`local_path`），**禁止**空引用却标 captured 成功。  
`limitations` 可空数组；有体缺失/截断/红账清空时 **非空**（见 §13.1.2b）。

#### 13.1.4 不破链

- 构造/校验失败 → 跳过主动，被动与旧 HAR 检视仍可跑。  
- 不改变 `capture_form_scenario` 厂商旁路。  
- 抬高 `capture.limits` **只影响本平台写出的 scenario**；不改官方 CLI 全局默认、不改 R5 硬门。

### 13.2 E2 · P1 HAR / 网络库存投影

#### 13.2.1 模块

`adapters/rea/har_inventory.py`

```python
def build_har_inventory(har_paths: list[Path], *, op_id: str | None = None) -> dict:
    """
    schema=arw.web_rea.har_inventory.v1
    按 method × origin × path_template 分组；附 record_ordinals、limitations、unknowns。
    声明：此为客户端观察面，非完整服务端合同。
    """
```

落盘：`R1/web_rea/v1/inventory/{op_id|session}.json`  
优先调用现网已接的 `inspect-web-network-capture` 输出再投影；CLI 失败则确定性本地 HAR 浅解析（仍写 limitations）。

#### 13.2.2 Agent 消费

Ledger 可增加 `inventory_ref`；**不得**把 inventory 的 path 直接当 verified binding（仍须 B3 活证规则）。

### 13.3 E3 · P1 AgentEnv（能力 ≤ 录制）

#### 13.3.1 模块

`adapters/rea/agentenv_bridge.py`

```python
def try_build_agentenv(
    *,
    rea_bin: str,
    capture_evidence_or_har: Path,
    out_dir: Path,
    has_response_body: bool,
) -> dict:
    """
    has_response_body=False → skipped reason=missing_response_body
    否则：environment-build（可先 dry-run）→ 成功再 export；
    解析报告中的 withheld / unsupported ops → 写入 agentenv_report.json
    失败不抛到主链。
    """
```

落盘：`R1/web_rea/v1/agentenv/{op_id|/session}/`  
report 字段：`ok|skipped` · `reason` · `withheld_ops[]` · `bundle_path`

#### 13.3.2 产品口径（钉死）

- AgentEnv **不能**声称支持录制未证明的写效果。  
- withheld → 可回写 ledger `next_action=recapture` 提示「需补录该写效果」。  
- 不自动改 R5 相位。

### 13.4 E4 · P1 静态 Web 包图 → 提示（不定案）

在 L1 `analyze-web-bundle` / `export-web-scripts` 成功时：

- 写 `R1/web_rea/v1/static_hints.json`（模块/路由摘要 + source 路径）  
- 可合并进 ledger `reasons` 或 `static_hint` 字段  
- **禁止**据此写入 `api_binding.path` 或 unit_verified  
- 可选：若静态已覆盖某只读问题，plan 项 `reason=static_partial`（仍允许人要求 runtime 复核）

### 13.5 E5 · P2 深档（默认关）

仅当 `ARW_WEB_REA_DEEP=1`（或项目 web_rea.json `deep:true`）：

| 工具 | 用途 |
|------|------|
| `observe-web-execution` | 深执行观察 |
| `inspect-web-event-listeners` | 监听器 |
| `compare-web-captures` / `compare-web-screenshots` | 多捕获对比 |
| SW 策略 | scenario `environment.service_workers` 按项目配置 allow/block |
| `after_each_step` | 多步中间态（仍建议每 Job 一业务动作） |

默认 off，避免拖慢主路径；失败只记 reason。

### 13.6 配置增补

| 环境变量 | 默认 | 含义 |
|----------|------|------|
| `ARW_WEB_REA_SCENARIO_DETAIL` | `summary` | scenario/CLI detail |
| `ARW_WEB_REA_REQUIRE_RESPONSE_BODY` | `1` | 1=无 body / body unavailable 不得标 captured 成功 |
| `ARW_WEB_REA_PREFER_CDP_CONNECT` | `1` | 1=CDP 可达用 connect |
| `ARW_WEB_REA_AGENTENV` | `1` | 0=跳过 E3 |
| `ARW_WEB_REA_HAR_INVENTORY` | `1` | 0=跳过 E2 |
| `ARW_WEB_REA_DEEP` | `0` | P2 深档 |
| `ARW_WEB_REA_MAX_NETWORK_BODY_BYTES` | `262144` | 覆盖 §13.1.2b 单响应正文上限（可抬高） |
| `ARW_WEB_REA_BODY_LIMITS` | `strong` | `strong`=表内下限；`legacy`=允许贴近官方默认但须 reason 记名 |

### 13.7 破链门禁（§13 专用）

| # | 门禁 |
|---|------|
| E-G1 | 不改 R2–R5 默认 full 硬门 |
| E-G2 | 任意 E1–E5 异常 → artifacts 记名，不打穿 R1 |
| E-G3 | 关闸 ≡ 今日无 Web-REA |
| E-G4 | 禁止 OpenAPI/meta_path → binding |
| E-G5 | AgentEnv/inventory 失败不得假绿 unit |
| E-G6 | 不新增必填操作台 |
| E-G7 | connect 必须带 `target_id`；connect 失败只允许 **一次** launch 回退并记 reason |

### 13.8 落码勾销（§13）

| ID | 状态 |
|----|------|
| E1 scenario_contract + evidence_refs | **已落地** |
| E2 har_inventory | **已落地** |
| E3 agentenv_bridge | **已落地** |
| E4 static_hints | **已落地**（占位 + L1 旁路） |
| E5 deep tier | **已落地**（默认关 `ARW_WEB_REA_DEEP`） |

---

## 12. 签署

> 实现以本文 **FD-v1.2.2** 为准（主闭环 §1–§10 + **§13**，含 limits + **connect target_id/回退**）。  
> 计划口径 **v1.3**。  
> **未授权前：禁止业务码落笔。**
