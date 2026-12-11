# REA · 资料切片与活证印证闭环 · 功能开发技术文档（FD）

**版本**：FD-CORR-v1.2.1 · 2026-11-11（相对 v1.2：§8 关闸与 §4.5 对齐含 J；与整改 WP-B3/C1 验收措辞统一）  
**策略真源**：[`REA-资料切片与活证印证闭环-整改方案-2026-11-11.md`](./REA-资料切片与活证印证闭环-整改方案-2026-11-11.md)（**整改-v1.1**）  
**既有平台 FD**：[`REA-平台通用逆向闭环-功能开发技术文档-FD-v1.0-2026-11-10.md`](./REA-平台通用逆向闭环-功能开发技术文档-FD-v1.0-2026-11-10.md)（FD-v1.3 · drain/§13）  
**本文角色**：把整改-v1.1 **无折扣**落成可编码规格；AI/工程师 **1:1** 按本文落位；**冲突时以整改 H1–H10 + 本文硬合同为准**（覆盖平台 FD §6「默认 full」）。  
**编码门禁**：**用户审过本文并明确授权前 → 禁止改业务码。**（本文落地 ≠ 已授权）  
**授权口令**：`确认资料印证闭环整改，可以开始`

**产品意图（钉死）**：

```text
叶级资料切片（candidate only）→ 强制刷新建队 → REA 自取活证
→ 采前对照 / 采后印证 → 默认 slice 渐进结案 → 再落地
人不填空；不因写类缺证否决已成 lookup
```

**基线实据（2026-11-11 · 禁忽略）**：

| 项 | 值 |
|----|-----|
| 审计脚本 | `audit_data_rea_corroboration_readiness.py` v1.1 · **gap_count=17** · `code_loop_ready=false` |
| 核心 pytest | **64 passed**（drain/ledger/plan/closure/web_rea/r5…） |
| deep_reverse_chain_check | **全绿**（含 drain） |
| 样例叶 | disk `ops=0`；units=10；rebuild `ops=10/pending=7`；clickable **10/10 null**；R5 `closure=full` + blocked=7/10 |
| 代码序 | `build_gap_ledger` **早于** `write_capability_units`（陈旧空队根因） |

---

## 0. 阅读地图（落码顺序 = 章节顺序 = 实施顺序）

| 序 | 章 | 内容 | 对应整改 |
|----|----|------|----------|
| 1 | §1 | 总架构 · **爆破半径** · 插入序 | — |
| 2 | §2 | B0 强制刷新 + B1 并集 + B3 clickable | B0/B1/B3 |
| 3 | §3 | Capture Plan / B2 / B5 冷启动 | B2/B5 |
| 4 | §4 | WP-A 切片 Pack + SQL/OpenAPI/规则 | A1–A5 |
| 5 | §5 | 编排采前对照 + 印证引擎 | B4/C4/C4b/C5 |
| 6 | §6 | 结案默认 slice + 印证门 | D0–D5/H8/H10 |
| 7 | §7 | reverse_jobs（含捕后回绑 J）/ artifacts / FE | 挂钩 |
| 8 | §8 | 配置 / reasons / 回退 | — |
| 9 | §9 | 文件与函数清单（仅准改这些） | — |
| 10 | §10 | 单测矩阵 + **无关功能锁** | — |
| 11 | §11 | 闭环自检 | — |
| 12 | §13 | **落地 DoD** | 完成定义 |

> **落码包**：§2→§3→§4→§5→§6→§7 → §10 全绿 → 审计 exit 0 → §13 DoD 勾满。

---

## 1. 总架构与爆破半径

### 1.1 目标数据流（单次 R1 · **纠正现网错序**）

```text
run_leaf_reverse_pipeline
  A. ensure_leaf_resource_map              【已有·保留 · 可顺带 A2 SQL】
  B. standby / 业务流 → checked | reference【已有·保留】
  C. （可选）早建 draft ledger             【可空；不得当终态派队】
  D. capture_form / HAR/gold 对照          【已有·保留】
  E. ★ expand_capability_units（骨架）+ 初写  【上移：供 B0/B1 有 op 源】
       └─ 初绑可跑，但 **不得**当作捕后终态
  F. ★ build_corroboration_pack (A1–A5)    【新·软失败】
  G. ★ build_gap_ledger（B0/B1/B3）        【必须在 E 之后】
  H. ★ ensure_capture_plan                 【吃 G】
  I. ★ drain → run_web_rea_orchestrate     【B4/C4b 读 Pack；队内一 op】
       └─ 每 op captured 后 corroborate    【C4】
  J. ★ bind_units_evidence + M3 + write_capability_units
                                           【强制 · 捕后回绑 · 防伤同链】
  K. ★ build_gap_ledger 再刷 + artifacts   【含 disk/rebuild / 印证摘要】
  L. 既有 status=needs_human 收尾          【相位集合不改】
…
run_r5_code_and_live_verify
  └─ 默认 closure_mode=slice（≡ progressive）
     仅显式 full → 任一 blocked 死刑
```

**相对现网关键纠正**：现网在 ~848 建 ledger、~1091 才写 units → 盘面 `ops=0`（且 Job 会 `reset` R1…R6）。本 FD 要求：**骨架 units 先落盘 → 终态 ledger/plan → drain**；**drain 后再 bind+write units**（J），禁止「只捕前绑、捕后不回写」。允许早期 draft ledger 仅调试，**禁止**用 draft 空队驱动 drain。

### 1.2 落盘根（禁止第三套证据根）

```text
{叶}/先验/印证包/v1.json                       # 新 · 唯一 Pack 名（禁用假设.json 作 Pack）
{叶}/先验/资源图/v1/包.json                    # 改 · sql_match 断点
{叶}/先验/资源图/v1/缺口台账.json               # 改 · 并集/clickable/印证字段
{叶}/先验/资源图/v1/捕获计划.json               # 已有
{Job R1}/web_rea/v1/scenarios/{op_id}/…      # 已有
{Job R1}/web_rea/v1/corroboration/{op_id}.json  # 新（Job 内英文段保留）
{Job R1}/web_rea/v1/report.json              # 增 corroboration_ref
```

### 1.3 子系统边界（可以 / 不可以）

| 模块 | 可以 | **不可以** |
|------|------|------------|
| `corroboration_pack.py` | 写 Pack candidate；修 pack.sql_match 提案 | 写 binding；虚构 path；新建顶层目录 |
| `gap_ledger.py` | 并集源、title→text、next_action | 调 REA CLI；清空有源 ops |
| `capture_plan.py` | 入队/续捕 | 并行 running；无故 force_reset |
| `corroborate.py` | 活证×Pack 打分；回写 ledger 字段 | OpenAPI path→binding；无 body 假绿 |
| `web_orchestrate` | 读 Pack 作 hints；写 corroboration_ref | 预填 binding.path；混采多 op |
| `closure.py` / R5 | 默认 slice；progressive 别名；显式 full | 把 slice 文案写成「整叶完成」；取消 blocked 诚实 backlog |
| FE | 只读摘要 | 新必填页 |

### 1.4 爆破半径 · **无关功能锁死（强制）**

| 锁 ID | 禁止改动的范围 | 理由 |
|-------|----------------|------|
| X1 | R2/R3 裁决相位集合、人确状态机 | 禁假绿既有合同 |
| X2 | `GOLD_SAMPLES_MIN` 数值放宽、无样变绿 | G5 |
| X3 | `forbid_openapi_path_binding` / 活证投影规则放宽 | G3/H2 |
| X4 | drain 队内串行、§13 E1 response_body 合同回退 | 已绿基线 |
| X5 | 爬虫 / prior_library 入库主链 / webapi_catalog 分类真源 | 无关本闭环 |
| X6 | `src/apps/web-admin/**`（除非另授权 WebDev） | WEB 托管边界 |
| X7 | FactoryOS `src/server/os_core/**`、平台 gate stamp | 非本工程树业务 |
| X8 | 厂商 `capture_scenario` 开单主逻辑 | 旁路保留 |
| X9 | 未列入 §9 的文件「顺手重构」 | 控爆 |
| X10 | 新增仓库顶层目录 / 新必填操作台 | 结构门禁 + H6 |
| X11 | 省略 §1.1 **J 捕后回绑**（只骨架写 units） | 伤同链活证→units |
| X12 | 默认 `vendor≠""` 或金蝶开单进通用主路径 | 整改 **H5** |

**绝对门禁复述（与整改 H* 对齐，落码不得省略）**：

| ID | 门禁 |
|----|------|
| H1 | 仅 HAR/scenario Evidence 升 binding/金样 |
| H2 | 资料只作 candidate/score/hint；禁 path→binding |
| H3 | drain 队内一动作一观测 |
| H4 | slice 过门 ≠ 整叶完成；blocked=backlog |
| **H5** | **`vendor=""` 默认；金蝶仅为训练场/夹具** |
| H6 | 无新必填操作台 |
| H7 | 未授权禁改业务码 |
| H8 | 默认 `closure_mode=slice`；显式 full 才死刑 |
| H9 | units/side_ops/checked 在而 ledger.ops=0 → 缺陷 |
| H10 | 印证 skip 仅 `pack_miss_explicit` 三联 |

**软失败铁律**：本 FD 新增挂钩一律 `try/except` → `artifacts["…_error"]=ExcName`，**不得**打穿 R1 骨架落盘。

**回归锁（每里程碑必跑）**：

```text
pytest tests/test_drain_capture_queue.py \
       tests/test_gap_ledger_capture_plan.py \
       tests/test_closure_mode.py \
       tests/test_web_rea_plan_and_strong.py \
       tests/test_web_rea_orchestrate.py \
       tests/test_resource_map_core.py \
       tests/test_gold_rows_from_har.py \
       tests/test_units_advance_and_r5.py \
       tests/test_r5_capability_ct.py \
       tests/test_r5_package_init_local_db.py -q
scripts/deep_reverse_chain_check.py
scripts/audit_data_rea_corroboration_readiness.py --pytest
```

---

## 2. Gap Ledger 刷新 · 并集 · clickable（B0/B1/B3）

### 2.1 B0 · 强制刷新时机

**触发点（三处，缺一不可）**：

| 触发 | 动作 |
|------|------|
| **Job 取证前（终态）** | 见 §1.1 G：骨架 units + Pack 尝试后 `build_gap_ledger` |
| **`ensure_leaf_resource_map` 成功返回前** | 若叶上 R1 已有 units/checked/side_ops 任一 → **重建** `gap_ledger`（对齐整改 B0「每次 ensure」）；当时无 R1 源 → 写空 ledger + `leaf_next_hints`，**不得**假装齐套 |
| **drain / 捕后回绑之后** | §1.1 K 再刷 |

终态派队（`ensure_capture_plan` / `drain`）**只允许**吃 Job 序中的终态 ledger（G），禁止吃 draft/C。

**H9 验收**：夹具 `units>0` 时终态 `summary.total≥1`；禁止长期 `disk_ops=0 && units>0`。

### 2.2 B1 · 聚合源（硬顺序）

```text
1. pack.op_hints
2. r1/checked_actions.json → parallel_actions
3. r1/capability_units.json → units|items
4. r1/business_flow_reference.json → flow.side_ops
   （若存在 r1/business_flow.json 亦可读 side_ops；同 op_id 合并）
5. r1/unit_bindings.json
6. 磁盘 scenarios/{op_id}/ 与 har 库存（只补 has_har）
```

**规则**：

- `catalog_miss and not by_id` 仅当并集后 **确实空** 才 `ops=[]` + `leaf_next_hints`（接 B5）。  
- **禁止**在 by_id 已有 units/side_ops 时因 catalog_miss 清空。  
- **禁止**为 miss 虚构 OpenAPI path/op。  
- **op_id 别名合并（强制）**：`capability_units` 的 `unit_id`/`op_id`（如 `u.BD_OPERATOR.Save` / `Save`）与 `side_ops.id`（如 `Save`）必须归一到同一队内键：优先短业务 `op_id`；保留 `unit_ids[]` 别名列表，禁止拆成两个 pending 重复捕。

### 2.3 B3 · title→clickable

合并每 op 后：

```text
IF clickable.text|selector|role 全空 AND (title or name) 非空
  → clickable.text = title|name
IF 仍全空 → next_action=observe（该 op）；不得清空整队
ELIF 有 text|sel|role 且缺 har/binding → next_action=capture_scenario（既有规则）
```

### 2.4 入口签名（保持兼容）

```python
# app/features/resource_map/gap_ledger.py
def build_gap_ledger(
    *,
    leaf_dir: Path,
    r1_dir: Path | None,
    pack: dict | None,
    object_keys: dict[str, str] | None,
    coverage: dict | None = None,
) -> dict:
    """聚合 op 缺口；原子写 gap_ledger.json；永不 raise。"""
```

可增内部 helper：`_merge_side_ops_from_flow(r1_dir, by_id)`、`_ensure_clickable_from_title(op)`。

---

## 3. Capture Plan · 冷启动（B2/B5）

### 3.1 B2

`ensure_capture_plan(leaf_dir, ledger, force_reset=False)` 行为保持 FD-v1.3：续捕、单 running、read_before_write。  
本 FD 增量：ledger 已含 units/side_ops + clickable 后，本叶类 **pending≥1**（写类缺证时）。

### 3.2 B5 · 真零源

当终态 `ops==0`：

1. `summary.leaf_next_hints` 含 `observe`（可另含 `doc_fetch`/`p1b_retry`）  
2. `run_web_rea_orchestrate` 允许无 active 时走既有被动 list/inspect/observe  
3. 观察回写 **只**补 clickable/提案且必须 `source_ref`；无 ref 丢弃  
4. **禁止**用观察结果编造业务 op_id/path 进 validated binding  

---

## 4. 叶级 Corroboration Pack（A1–A5）

### 4.1 新建模块

```python
# app/features/resource_map/corroboration_pack.py
def build_corroboration_pack(
    *,
    project_dir: Path,
    leaf_dir: Path,
    object_keys: dict[str, str],
    form_id: str | None = None,
    titles: list[str] | None = None,
) -> dict:
    """生成 先验/印证包/v1.json；永不 raise；失败返回 ok=False+reason。"""
```

**唯一路径**：`{叶}/先验/印证包/v1.json`  
**Schema**：`arw.corroboration.pack.v1`（见整改 §3；字段齐全）

### 4.2 A2 · SQL 断点

在 `ensure_leaf_resource_map` / pack 构建路径：当 `sql_index.resolve_existing(project, f"T_{FORM}")`（或注册表名）命中时，**必须**写入 `pack.sql_match.tables_hit`；同时 Pack.`sql.status=hit`。  
若索引无表 → `sql.status=miss` + reason；**禁止**静默空 hit 同时声称已对齐。

改动点优先：`pack.py` / `promote.py` / ensure 挂钩；**不**改 `tables.json` 本体。

### 4.3 A3 · OpenAPI

- `has_exact_form` → `openapi.status=exact` + candidates（带 source_ref）  
- 否则 fuzzy（标题/模块关键词）→ `fuzzy`；仍无 → `miss` + reason  
- **禁止**把 fuzzy path 写入可调用 `op_hint.path` / binding  

### 4.4 A5 · 规则摘录（路径合同）

按序扫描**已存在**文件（不存在则跳过，不创建）：

1. `{叶}/prior/**/rules*.md` · `{叶}/prior/**/*规则*`  
2. `{项目}/先验资料数据/**/rules*.md` · `**/业务规则/**/*.md`  
3. `{项目}/注册文档.md` 中明确标注「规则」的段落（可选；须带 source_ref 行号/锚）

抽到 → `rules_excerpt[{text, source_ref, scope: leaf|project}]` + `rules_status=hit`；否则 `miss` + `[]`。**禁止**编造规则正文。

### 4.5 A4 · 挂钩（主路径 + 次路径）

| 时机 | 动作 |
|------|------|
| **主** | `reverse_jobs`：骨架 units 写入后、终态 ledger 前 → `build_corroboration_pack` |
| **次** | `ensure_leaf_resource_map` 成功且叶上已有 `object_keys`/form_id 时：可先写/刷新 Pack 的 SQL/OpenAPI 段；若当时尚无 units/side_ops，允许 `openapi/sql` 先落、`rules` 可 miss；**R1 出现 checked/units/side_ops 后必须再刷一次 Pack**（补 titles/候选） |
| 关闸 | `ARW_CORROBORATION=0`：跳过 Pack 与 C4；**仍执行 B0–B3/B5 与 J 回绑** |

`artifacts["corroboration_path"]` 必填（跳过时写 `skipped` + reason）。

---

## 5. Web-REA 采前对照 + 印证（B4/C4/C4b/C5）

### 5.1 C4b / B4 · 采前

`run_web_rea_orchestrate`：

1. 若叶上存在 Pack：读入；`report["corroboration_ref"]=path`  
2. 可将 `openapi.candidates` 摘要、`sql.tables_hit` 写入 scenario **非 binding** 字段（如 `notes`/`prior_hints`）  
3. **禁止** `api_binding.path = candidate.path`  

签名保持兼容；可增可选参 `corroboration_pack: dict | None = None`（由 reverse_jobs 传入，避免编排层乱扫盘亦可叶内自读）。

### 5.2 C4 · 印证引擎

```python
# app/features/resource_map/corroborate.py
def corroborate_live_vs_prior(
    *,
    op_id: str,
    pack: dict | None,
    evidence_ref: dict | None,
    har_path: Path | None,
    scenario_dir: Path | None,
) -> dict:
    """返回 openapi_score/sql_field_hit/limitations/ok；无 body → ok=False 不假绿。"""
```

落盘：`R1/web_rea/v1/corroboration/{op_id}.json`  
回写 ledger 对应 op：`corroboration_summary` / `openapi_score` 等（旧读者忽略未知键）。

**打分下限合同（禁捏造高精度）**：

| 字段 | 规则 |
|------|------|
| 前置 | 无可用 response body → `ok=false`，`limitations` 含 `corroboration_no_body`，**不写高分** |
| `openapi_score` | `0.0–1.0`；method+path-template 与某 candidate 全等 → ≥0.8；仅 method 或仅 path 模板粗匹配 → 0.3–0.7；无候选或无命中 → 0.0 + limitation |
| `sql_field_hit` | bool 或命中字段名列表；body/JSON 键与 Pack.`fields_hint`/表字段交集非空 → true；Pack sql miss → false + limitation（不假绿） |
| 低分门 | `openapi_score < 0.3` 且非 sql_hit → 触发 C5 `recapture\|manual_har` |
| 禁 | 用 candidate.path 改 `api_binding.path` |

### 5.3 C5

低分/矛盾 → `next_action=recapture|manual_har`；**不得**改 binding。

### 5.4 C1–C3 / C6

沿用 FD-v1.3 drain + §13 + 写闸；本 FD **不削弱**。

**C1 增量（SKIP 诚实）**：某 op 因不可点/`_build_scenario_for_op` 失败而未出有效 scenario 时：

- `scenarios/{op_id}/` 可缺，**或**仅有 `skip.json` / report.`per_op[op].ok=false`  
- **必须**写入稳定 reason（如 `no_clickable` / `scenario_skip`）且 `limitations` 非空  
- **禁止**空目录冒充已捕；**禁止**因单 op SKIP 清空整队

---

## 6. R5 结案与印证门（D0–D5）

### 6.1 D0 / D1 · `resolve_closure_mode`（**覆盖平台 FD §6**）

```text
优先级：request.closure_mode → job.payload.closure_mode → env ARW_CLOSURE_DEFAULT → "slice"
规范化：
  "progressive" → "slice"
  "full" | "slice" 原样
  其他非法 → 回退默认（slice，除非 ARW_CLOSURE_DEFAULT=full）
```

| 模式 | 行为 |
|------|------|
| **slice（默认）** | 仅对已 `unit_verified` 非 noop（及请求 slice_unit_ids）过门；blocked → backlog；报告标 `closure_mode=slice`；文案禁「整叶完成」 |
| **full（显式）** | 任一业务 blocked → `r5_blocked`（≡旧默认） |

**D1 产品验收钉死（本叶类）**：lookup 单元 `local_db`/`live` 样例已过，且仅写/导出类 `unit_blocked` → 默认路径 **不得**因 `units_not_all_verified:blocked=N` 把整次 R5 打成失败红（报告可列 backlog）；显式 `full` 仍红。

### 6.2 单测迁移（防破坏 · 必须显式改断言）

| 旧测（平台 FD T-C1/T-C4） | 本 FD 后 |
|---------------------------|----------|
| 「默认无 body → full」 | **改为**：默认 → `slice`；另测显式 full |
| 「旧门禁因默认 full 仍绿」 | 拆成：默认 slice 路径绿；`closure_mode=full` 路径保持死刑 |

**禁止**静默删测；**必须**改写期望并在 PR/提交说明写明「H8 覆盖默认结案」。

### 6.3 D3 · 印证门（升格/写可执行单元前）

允许宣称该 op 印证通过，当且仅当：

1. 存在 `corroboration/{op_id}.json` 且含分数/limitations，**或**  
2. `corroboration_skipped=pack_miss_explicit` **且** ① Pack 已生成 ② openapi/sql status 已为 miss ③ artifacts 可见 skip  

裸 `no_pack` → **拒绝**。无活证 → **不得** `unit_verified`。

### 6.4 D4 / D5

**D4**：`noop`（binding.mode=noop 或 op_id/title 标识）不得计入 `ready`/`业务全绿` 分子；不得单独把 `suggested_closure` 撑成 full。

**D5 artifacts 机读最小集**（写入 Job `artifacts` 或 `web_rea_summary` 同级字典 `corroboration_loop`）：

```json
{
  "disk_ops": 0,
  "rebuild_ops": 0,
  "pending": 0,
  "captured": 0,
  "backlog": [],
  "clickable_constructible_ratio": 0.0,
  "pack_openapi_status": "miss|exact|fuzzy|skipped",
  "pack_sql_status": "hit|miss|skipped",
  "corroboration_scores": {},
  "closure_mode": "slice|full",
  "rebind_done": true
}
```

`clickable_constructible_ratio` =（具备 text|selector|role 的 ops 数）/ max(total_ops,1)。B3 后相对「全 null」基线须 **>0**（本叶类验收：从 0 → ≥0.9 或显式 observe 占满不可点剩余）。

### 6.5 API

```json
{ "closure_mode": "full" | "slice" | "progressive", "slice_unit_ids": ["..."] }
```

无字段 → **slice**（非旧 full）。

---

## 7. `reverse_jobs` / FE 挂钩清单

### 7.1 必改钩子（伪码序）

```text
# 删除或降级：units 之前的「终态」ledger→plan→drain
# 改为：
expand_capability_units(...)           # 骨架
write_capability_units(...)            # 初写 · 供 B0 有源
build_corroboration_pack(...)          # ARW_CORROBORATION=0 可跳过
ledger = build_gap_ledger(...)         # B0 终态派队
plan = ensure_capture_plan(...)
drain_capture_queue(... orchestrate with pack hints ...)
# 每 op 成功：corroborate_live_vs_prior → 写 JSON
units = bind_units_evidence(...)       # ★ 捕后回绑（强制）
annotate_units_fields / summarize ...
write_capability_units(...)            # ★ 终态 units
build_gap_ledger(...)                  # 再刷
artifacts 摘要字段
```

软失败键名（稳定）：`corroboration_error` · `gap_plan_error` · `web_rea_error` · `rebind_error`（已有保留）。  
**X11**：缺捕后回绑 = 本 FD 不合格交付。

### 7.2 与既有 `soft_read_hypotheses` 共存

现网 R1 可软读叶 `先验/假设.json`（默认 off）。本闭环 **唯一**叶级切片弹药为 `先验/印证包/v1.json`。  
规则：不得把 `假设.json` 当 Pack 产物；`soft_read_hypotheses` 保持软失败旁路，**不**替代 Pack，**不**升 binding。

### 7.3 FE

不改页面结构；可选只读展示 `corroboration_loop` 摘要。R5 默认可不传 body（后端 slice）。

---

## 8. 配置 / reasons / 回退

| 变量 | 默认 | 含义 |
|------|------|------|
| `ARW_CORROBORATION` | `1` | `0`=跳过 Pack 生成与 C4 印证；**仍执行 B0–B3/B5 与 J 捕后回绑**（与 §4.5 一致） |
| `ARW_CLOSURE_DEFAULT` | `slice` | 紧急 `full` 回退旧默认 |
| `ARW_CAPTURE_DRAIN` | `1` | 不变 |
| `ARW_WEB_REA_ALLOW_WRITES` | `0` | 不变 |
| `ARW_WEB_REA_ENABLED` | 现网 on | 不变 |
| `ARW_CAPTURE_PLAN_RESET` | `0` | 不变 |

新增/沿用 reasons（稳定字符串）：  
`stale_ledger_before_units` · `side_ops_merged` · `clickable_from_title` · `pack_miss_explicit` · `corroboration_low_score` · `corroboration_no_body` · `openapi_fuzzy_not_binding` · `closure_default_slice`

---

## 9. 文件与函数清单（**仅准改这些**）

### 9.1 新建（已有目录内 · 不新建顶层）

| 路径 | 职责 |
|------|------|
| `app/features/resource_map/corroboration_pack.py` | A1–A5 Pack |
| `app/features/resource_map/corroborate.py` | C4 印证 |
| `tests/test_corroboration_pack.py` | T-CORR-A* |
| `tests/test_corroborate.py` | T-CORR-C* |
| `tests/test_gap_ledger_side_ops_clickable.py` | T-CORR-B*（可并入既有 test 文件） |

### 9.2 修改

| 路径 | 改动 |
|------|------|
| `app/features/resource_map/gap_ledger.py` | B1 side_ops；B3 title→text；catalog_miss 清空条件 |
| `app/features/resource_map/pack.py` / `promote.py` / ensure | A2 SQL hit 写入 |
| `app/features/resource_map/capture_plan.py` | 仅必要时配合 B2（无行为倒退） |
| `app/features/resource_map/__init__.py` / `README.md` | 导出与说明 |
| `adapters/rea/web_orchestrate.py` | B4/C4b ref+hints；**不**改 §13 硬字段 |
| `app/features/projects/reverse_jobs.py` | §7.1 重排序挂钩 |
| `app/features/projects/closure.py` | D0/D1 默认 slice + progressive |
| `app/features/projects/controller.py` / `service.py` | 文档串/默认说明 |
| R5 相关 `run_r5_*` 段 | 吃新默认；显式 full 保留 |
| `scripts/audit_data_rea_corroboration_readiness.py` | 实施后应对齐变绿项 |
| 整改/计划附录勾销句 | 实施后回写「已落地」 |
| 平台 FD-v1.3 | 实施后补丁句：默认结案以本 FD 为准（建议标 FD-v1.4 注记） |

### 9.3 明确不改

- 爬虫、`test_prior_library` 业务、OpenAPI 爬取管道  
- web-admin 业务页  
- `capture_scenario.py` 厂商主路径  
- R2/R3 人确相位  
- 仓库顶层新目录  

---

## 10. 单测验收矩阵

### 10.1 本闭环新增（必须全绿）

| ID | 断言 |
|----|------|
| T-CORR-B0 | 骨架 units 写入后 ledger.total≥1；模拟「先空后写」不得用空队 drain |
| T-CORR-B1 | 无 checked、有 side_ops 或 units → ops>0；不造 openapi path |
| T-CORR-B2 | 有并列写类缺证 → capture_plan pending≥1 |
| T-CORR-B3 | title 有、clickable 原空 → text=title |
| T-CORR-B5 | 真零源 → leaf_next_hints 含 observe；不崩 |
| T-CORR-A1 | 写出 `corroboration/v1.json`；schema 正确；禁 hypotheses 文件名 |
| T-CORR-A2 | resolve(T_FORM) 中 → pack.tables_hit 含表或显式 sql miss |
| T-CORR-A3 | 无 exact form → status fuzzy\|miss；candidate 无则不得假 path hint |
| T-CORR-A4 | R1 补 side_ops/units 后 Pack 被再刷（artifacts 可见第二次 path/时间或 refresh 标记） |
| T-CORR-A5 | 无规则源 → rules_status=miss 空数组；有夹具规则文件 → hit+source_ref |
| T-CORR-B0e | 仅调用 ensure 且 R1 已有 units → ledger 被重建（对齐整改「ensure 刷新」） |
| T-CORR-B1a | `u.*.Save` 与 side_ops `Save` 合并为单 op，不双 pending |
| T-CORR-C1 | 非空 plan drain 后：成功 op 有 `scenarios/{op_id}/`；SKIP op 有 reason+limitations（无空壳假捕） |
| T-CORR-C3 | report.`tiers_run` 可机读；无 body 时 L5 skip+reason |
| T-CORR-C4 | 有 body+候选 → score 文件符合 §5.2 下限；无 body → 不假绿 |
| T-CORR-C4b | report 含 corroboration_ref；binding.path 不来自 Pack |
| T-CORR-C5 | 低分 → next_action recapture\|manual_har |
| T-CORR-J | drain 投影 binding 后，终态 `capability_units` 含对应 evidence（捕后回绑） |
| T-CORR-D0 | `progressive`→`slice` |
| T-CORR-D1 | 默认 resolve → `slice` |
| T-CORR-D1b | lookup 已绿 + 写类 blocked → 默认 R5 **不**因 blocked=N 整段红；报告含 backlog |
| T-CORR-D2 | 显式 full + blocked → r5_blocked |
| T-CORR-D3 | 裸 no_pack skip 拒绝；pack_miss_explicit 三联通过 |
| T-CORR-D4 | noop 不计入 ready 分子 / 不撑满 suggested full |
| T-CORR-D5 | artifacts 含 §6.4 `corroboration_loop` 最小键 |
| T-CORR-B3r | B3 后 `clickable_constructible_ratio` 相对全 null 基线提升（本叶类 ≥0.9 或剩余全 observe） |
| T-CORR-H5 | 默认 web_rea vendor 空字符串（或配置真源等价） |
| T-CORR-REG | §1.4 回归锁 + 平台既有 T-D*/T-E*（若仓库有）不回归 |
| T-CORR-AUDIT | `audit_data_rea_corroboration_readiness.py --pytest` **exit 0**（脚本须按本 FD-v1.2 增断言） |

### 10.2 无关功能锁（破坏即不合格）

| ID | 断言 |
|----|------|
| T-LOCK-DRAIN | drain 默认开、写闸默认关；队内串行 |
| T-LOCK-E1 | scenario 仍含 network+response_body / limits |
| T-LOCK-G3 | OpenAPI path 不得进 binding（既有红线测） |
| T-LOCK-GOLD | 空体不得造金样 |
| T-LOCK-PHASE | R1 收尾仍 `needs_human` 骨架语义；不引入假 `succeeded` |
| T-LOCK-REBIND | 捕后 units 与 unit_bindings 对齐（防回归到「有 HAR 无单元证」） |

---

## 11. 闭环自检（实施前勾选）

| 检查项 | 目标 |
|--------|------|
| 空队根因？ | 骨架 units 后刷新 ✓ |
| 捕后回绑？ | §1.1 J + T-CORR-J ✓ |
| 无 checked 能否建队？ | side_ops∪units ✓ |
| 可点？ | title→text ✓ |
| 资料替代活证？ | **否** · H1 ✓ |
| 采前/采后？ | C4b + C4 打分下限 ✓ |
| 默认结案？ | slice · D1b lookup ✓ |
| 印证逃逸？ | 仅 pack_miss_explicit ✓ |
| H5 vendor？ | 默认空 ✓ |
| 无关功能？ | X1–X12 + T-LOCK* ✓ |
| 未授权改码？ | 禁止 ✓ |

---

## 12. 历史增强勾销（v1.0→v1.1）

捕后回绑 · H5 · A4 次路径 · A5 路径 · C4 打分下限 · D1b · C1/B2 测 · T-LOCK-REBIND —— 已并入正文，不再单列。

## 13. 落地完成定义（DoD · 一步到位）

**文档合同就绪**（本 FD-CORR-v1.2.1 + 整改-v1.1）当且仅当本节勾选可声明「可授权落码」。  
**代码落地完成**当且仅当授权后实现满足：

| # | DoD 项 | 机读 |
|---|--------|------|
| 1 | §1.1 A–L 序落地（含 J 回绑、K 再刷） | T-CORR-B0/J |
| 2 | ensure 触发 ledger 刷新 | T-CORR-B0e |
| 3 | B1 并集 + op 别名不双捕 | T-CORR-B1/B1a |
| 4 | B3 可构率提升 | T-CORR-B3/B3r |
| 5 | Pack A1–A5 + SQL 断点 | T-CORR-A* |
| 6 | 采前 ref + 采后印证 + SKIP limitations | T-CORR-C1/C4/C4b |
| 7 | 默认 slice + D1b + D3/D4 | T-CORR-D* |
| 8 | artifacts.`corroboration_loop` | T-CORR-D5 |
| 9 | 无关/同链锁 | T-LOCK-* |
| 10 | 回归 + 审计 exit 0 | T-CORR-REG/AUDIT |
| 11 | 平台 FD 补丁句（默认结案以本 FD 为准）已回写 | 文档 diff |
| 12 | 样例叶（业务员列表类）对照整改 §0：不再 disk_ops=0∧units>0；默认路径不因 blocked=N 整段红 | 叶盘 + live_verify |

**未授权改码前**：仅文档 DoD；代码 DoD=未开始。

## 14. 签署

> **本文 FD-CORR-v1.2.1 = 整改-v1.1 落码真源（含落地缺口一步闭合 + 终态措辞对齐）。**  
> AI 落地必须：§0 顺序、§9 白名单、§10 全绿、§13 DoD、不越 §1.4。  
> **未收到授权口令前：禁止改业务码。**

**授权口令**：`确认资料印证闭环整改，可以开始`
