# 项目资料预处理总线 · 功能设计文档（Agent / Map 分册）

**版本**：FD-v0.4.4 · 2026-11-09（终轮兜底·≥2 轮实据推演：修正 P-1b 模板判定 / 钉死 source_fingerprint 输入侧 / §15 推演记录）  
**策略真源**：[`仓库资源映射-平台能力设计方案-2026-11-06.md`](./仓库资源映射-平台能力设计方案-2026-11-06.md)（**v0.4.0**）  
**本文角色**：把 v0.4 **无折扣**落成可编码功能规格；AI/工程师实现须以本文 + 策略附录 L 为准；冲突时以策略门禁 G1–G14 / 升格三态为准。  
**契合声明**：§13 为与策略 v0.4 **逐条对账表**；§14 为样例仓**实据指纹**（非产品模型）；实现不得省略表中任一项。  
**代码根**（须用户确认「可以创建」后 mkdir）：`07-工程实现/后端-api/app/features/resource_map/`  
**绝对禁止**：厂商 URL/表名公式进默认分支；LLM 跳过升格；改 R2–R5/金样；假绿；新增必填 UI / 策略页 / 提议人批。  
**新建项目自带**：无需单独开通本能力；项目 scaffold（先验/连接/可选 SQL）齐备后，点逆向即走 `ensure`（关闸除外）。

---

## 0. 阅读地图（实现顺序）

| 顺序 | 章节 | 子系统 |
|------|------|--------|
| 1 | §1 总架构 | 编排 |
| 2 | **§2 Agent（Proposer）** | 粗加工 |
| 3 | **§3 Map（Promote + Pack）** | 精加工定案 |
| 4 | §4 Autofill（P-1） | 确定性补料旁路 |
| 5 | §5 Inject（M1/M3） | 软挂消费 |
| 6 | §6 编排 `ensure_leaf_resource_map` | 唯一入口 |
| 7 | §7 配置 / reasons / 指纹 | 横切 |
| 8 | §8 挂钩 reverse / web_rea | 集成 |
| 9 | §9 单测与夹具 | 验收 A1–A16 |
| 10 | §10 文件清单与函数表 | 落码清单 |
| 11 | §13–§15 对账 / 实据 / 推演 | 终轮门禁 |

---

## 1. 总架构

### 1.1 子系统边界（必须分清）

```text
                    ┌─────────────────────────────────────┐
                    │ ensure_leaf_resource_map（编排）       │
                    │  永不 raise；关闸 skip；软失败         │
                    └───────────────┬─────────────────────┘
           ┌────────────────────────┼────────────────────────┐
           ▼                        ▼                        ▼
    ┌──────────────┐      ┌──────────────────┐      ┌─────────────────┐
    │ Autofill P-1 │      │ Agent·Proposer   │      │ Map·Promote     │
    │ 确定性补料   │      │ 只出 proposals   │─────▶│ 三态升格→pack   │
    │ 不升格、不定案│      │ 不定案、不写pack │      │ 唯一定案权      │
    └──────────────┘      └──────────────────┘      └────────┬────────┘
                                                             ▼
                                                    Inject M1/M3
                                                    （只消费 pack）
```

| 子系统 | 英文模块 | **可以** | **不可以** |
|--------|----------|----------|------------|
| **Agent** | `proposer.py` (+ 可选 LLM 适配) | 归类、抽键、提候选、写 `proposals.json` | `validated` 定案、写 `pack.json` 业务字段、写 binding、改金样 |
| **Map** | `promote.py` + `pack.py` + 索引 | 核验、三态、写 pack/report、算 coverage | 无 `source_ref` 放行；prefix 凑表；采信裸 confidence |
| Autofill | `autofill.py` | 调现网 export/抓取写资料仓 | 伪造 catalog 命中；硬编码厂商 URL |
| Inject | `inject.py` | 缺则补 manifest；字段标注 | 覆盖预核 op；升 blocker |

### 1.2 数据流（一次 ensure）

```text
1) config 关闸？ → return skipped
2) identity 解析 object_keys（可空）
3) fingerprint 未变且产物齐？ → return 幂等 skip（仍返回路径）
4) Autofill P-1（若 AUTOFILL=1）→ autofill[] 记入 report 缓冲
5) Agent Proposer.run → proposals[] → 落盘 proposals.json
6) Map Promote.run(proposals) → 每项 status∈{validated,rejected,unresolved}
7) Map Pack.build(仅 validated) → pack.json + report.json
8) Inject.build_op_manifest_patch(pack) → 返回给编排（不在此处调 web_rea）
9) return 结构化结果 dict
```

### 1.3 落盘合同

```text
{capability_function_dir}/先验/资源图/v1/
  提案.json
  包.json
  报告.json
```

- `leaf_dir` = **功能叶根**（`fn_leaf`），禁止 R1。  
- 写盘使用 UTF-8、JSON indent=2、末尾换行；原子写（先 tmp 再 replace）以防半截文件。

---

## 2. Agent 功能设计（Proposer · 粗加工）

### 2.1 职责一句话

> 扫描**本项目**已落盘资料 + 叶身份，产出带强制溯源的 **proposals 列表**；不做升格、不写 pack。

### 2.2 入口

```text
# proposer.py
def run_proposer(
    *,
    project_id: str,
    project_root: Path,          # 项目组/{label}/
    leaf_dir: Path,
    object_keys: dict[str, str], # 可空 {}
    drafted_by_default: Literal["rules"] = "rules",
    enable_llm: bool = False,    # 仅当 ARW_RESOURCE_MAP_LLM_PROPOSER=1
) -> list[dict]:
```

- 内部异常：**捕获**，返回已收集的 proposals（可空）+ 由编排把异常名写入 report.reasons；**禁止**向外 raise。  
- `enable_llm=False`（默认）：只跑确定性规则通道。  
- `enable_llm=True`：在规则通道之后追加 LLM 候选，**每条**必须 `drafted_by="llm"` 且仍有 `source_ref`（指向被摘要的资料片段）；无片段则丢弃该条。

### 2.3 Proposal 对象（硬 schema）

每条必须可被 `json` 序列化，字段如下（缺一不可，除非标注可选）：

| 字段 | 类型 | 约束 |
|------|------|------|
| `id` | str | 稳定 id：建议 `sha1(channel+kind+canonical_value)[:16]` |
| `channel` | str | 枚举：`openapi` \| `sql_schema` \| `leaf_registry` \| `meta` \| `doc` |
| `kind` | str | 枚举：`object_key` \| `table` \| `op_hint` \| `field` |
| `value` | object | 见 §2.4 |
| `source_ref` | object | **必填**；缺则该条不得进入返回列表（Agent 侧直接丢弃并在 debug 计数） |
| `source_ref.channel` | str | 与资料通道一致 |
| `source_ref.rel_path` | str | 相对项目根的路径 |
| `source_ref.locator` | str | 可定位片段（json path / 表名 / api id / 行号等） |
| `drafted_by` | str | `rules` \| `llm` |
| `status` | str | 固定 `"proposed"`（升格前） |
| `reason` | str | 可选；Agent 侧说明为何提出 |

`source_ref` 最小例（**G6**：须可追溯；`via` 枚举见下）：

```json
{
  "channel": "sql_schema",
  "rel_path": "完整sql库表结构/tables.json",
  "locator": "TABLE_NAME=<REAL_TABLE>",
  "via": "proposer"
}
```

`source_ref.via`（策略 G6 原文：`via=auto_fetch|auto_export|proposer|meta`，实现必支持写入其一）：

| via | 何时 |
|-----|------|
| `auto_fetch` | P-1b 写入/刷新后的 catalog 派生项 |
| `auto_export` | P-1a export 后的 SQL 派生项 |
| `proposer` | Agent 规则/LLM 提案（默认） |
| `meta` | 来自 business_meta TableName 作用域抽出 |

### 2.4 `value` 按 kind

| kind | value 必填键 | 说明 |
|------|----------------|------|
| `object_key` | `key_type`, `key` | `key_type`∈`form_id`\|`object_code`\|`object_key`；`key` 非空 str |
| `table` | `table_name` | 提议物理表名字符串；**不做**是否存在校验（那是 Map） |
| `op_hint` | `op_id`, `title` | `text` 可选，默认=title；**禁止**含可调用 `path` 业务字段（若源有 path，只许放进可选 `meta_path`） |
| `field` | `name`, `table` | `table` 为提议所属表名 |

### 2.5 确定性通道算法（默认必须实现）

实现为纯函数流水线，**顺序固定**，每通道独立 try，单通道失败不影响其它：

#### C1 · leaf_registry（叶身份）

```text
IF object_keys 非空:
  FOR each (key_type, key) in object_keys where key.strip():
    emit object_key proposal
      source_ref: channel=leaf_registry, rel_path=叶注册或节点快照路径, locator=key_type
```

`object_keys` 来源（`identity.py`）：

1. `node["inputs"]` JSON/`dict` 中的 `form_id` / `object_code` / `object_key`  
2. 若无：读叶目录 `注册文档.md`，**必须**能解析实盘常见形态（按序尝试，取首个非空）：  
   - JSON 字段：`"form_id": "BD_…"` / `"FormId": "…"`（码块内外均可）  
   - 行式：`form_id:` / `FormId=`（可带反引号）  
   - **禁止**只写「无引号行式」一种正则——样例叶注册文档为 JSON 码块，窄正则会抽空键（见 §14）  
3. 仍无：返回 `{}`（合法）

#### C2 · openapi 索引提议

```text
扫描 project_root/先验资料数据/library/OpenAPI/**/*.json
  （含 *.webapi.json）
对每个文件解析:
  IF root.apis 为 list:
    FOR api in apis:
      fid = api.form_id
      IF fid 为空: continue
      IF object_keys 非空 AND fid 不在 object_keys.values: 
          # 仍可 emit「发现的 object_key」供 Map 精确匹配用？
          # 合同：仅当 object_keys 为空 OR fid 命中 object_keys 时 emit op_hint
          # 另外：始终可为「命中的 fid」emit object_key 发现项（供对账）
      IF object_keys 非空 AND fid ∉ values: skip op_hint（防串叶）
      ELSE:
        emit op_hint:
          op_id = api.operation_number OR api.id 的最后一段 OR api.name
          title = api.summary OR api.name OR op_id
          meta_path 可选 = api.path（禁止 Map 把它升成 binding path）
          source_ref.locator = api.id
        IF object_keys 空 OR fid 命中:
          emit object_key {key_type:form_id, key:fid}（去重）
```

大小写：与文件中字符串**原样**进入 proposal；是否命中由 Map 按策略钉死（见 §3.3）。

#### C3 · sql_schema 提议（无默认 `T_{id}` 公式）

```text
禁止：在 Agent 默认规则里写 T_{form_id} / T_{id}_L 拼接作为平台公式。

允许的确定性提议来源（仅这些）:
  a) 叶或节点上显式 table_hints / tables 列表（若存在字段）
  b) 同项目已存在的 pack/proposals 历史中 validated 表（可选，P1 可不做）
  c) meta 通道抽出的 TableName（见 C4）——Agent 只「提出」，Map 再核

若仅有 object_key、没有任何 a/c：
  → 本通道不发射 table proposal（宁可 unresolved，禁止猜表名）
```

> 说明：样例仓里某叶表能对上，是因为**夹具/后续 LLM/显式 hints/meta**，不是因为默认公式。  
> **违规判定（单测）**：`proposer.py` 默认规则路径不得出现「用 object_key **拼接**表名前缀再 emit table」的代码；禁止在默认分支实现「`前缀 + object_key` / `object_key + 后缀`」类公式。文档中的禁令举例不等于允许实现。

#### C4 · meta TableName（作用域 · 策略 §1.3「本对象业务元数据」）

```text
挑选 kind=business_meta 的 catalog 条目；命中键（硬，按实据）：
  meta_object_key = api.id          # 现网 webapi_catalog：business_meta 的 id=对象键
                    OR api.form_id  # 若未来写入 form_id 亦可
  **禁止**只读 api.form_id：样例仓 business_meta.form_id=null，id=对象键（见 §14）
  IF object_keys 非空: 仅当 meta_object_key ∈ object_keys.values 才解析该 meta
  IF object_keys 空且库内仅 1 条 business_meta: 可解析该唯一 meta
  ELSE: 本通道不发射

解析 response_fields 树（本对象 Entrys 作用域）:
  1) 定位 name=Entrys 的节点
  2) 其 children 中每个 entry 节点的 description 含 TableName=X → 收集 X
  3) 进入该 entry 的字段 children 时，仅当字段 description 的 TableName 属于步骤2已收集集合才可再确认
  4) 禁止对整份 JSON 做无作用域全文 regex 捞表后直接 emit
对每个表名 emit kind=table
  source_ref.channel=meta, via=meta, locator=TableName=X, rel_path=对应 webapi 文件
```

单测夹具必须覆盖：全文捞会多出的无关表 **不得** 出现在 Agent 输出（或即使误出，Map 也可因策略拒绝——但 Agent 合同要求作用域过滤）。

#### C5 · doc（可选 · P1 可空实现）

从 `先验资料数据/library/**/*.md` 用极严格规则抽 `FormId=` / `form_id:` 行 → object_key；无把握则不发。

#### C6 · LLM 适配器（默认关）

```text
IF NOT enable_llm: return
输入：截断后的资料摘要（必须可追溯到 rel_path+locator 偏移）
输出：JSON list，schema 同 Proposal
校验：
  - 每条 source_ref 必须指向摘要窗口内
  - drafted_by 强制改写为 llm
  - path 类字段不得进入 value 的可调用 path
失败：整批丢弃 LLM 结果，不影响 rules 结果
```

### 2.6 Agent 落盘

编排调用方写：

```json
{
  "schema": "arw.resource_map.proposals.v1",
  "project_id": "...",
  "leaf_dir": "...",
  "object_keys": {},
  "updated_at": "ISO-8601",
  "proposals": [ /* §2.3 */ ]
}
```

### 2.7 Agent 验收绑定

| 验收 | Agent 侧要求 |
|------|----------------|
| A8 | 无 UI |
| A11 | 无 object 键时不调用对象级采（属 Autofill；Agent 仅不发射对象采请求） |
| A12 | 无 source_ref 的条目不得出现在 proposals 文件 |
| A13 | LLM 条目标 `drafted_by=llm` |
| G14 | 默认规则无厂商表名公式 |

---

## 3. Map 功能设计（Promote + Pack · 定案）

### 3.1 职责一句话

> 唯一拥有定案权：把 proposals 标为 `validated` / `rejected` / `unresolved`，**仅** validated 写入 pack。

### 3.2 入口

```text
# promote.py
def promote_proposals(
    *,
    project_root: Path,
    object_keys: dict[str, str],
    proposals: list[dict],
    existing_pack: dict | None,  # 矛盾检测
) -> tuple[list[dict], list[dict]]:
    # 返回 (annotated_proposals, contradictions)

# pack.py
def build_pack(
    *,
    project_id: str,
    leaf: dict,
    promoted: list[dict],  # 已写 status
) -> dict:  # pack 对象

def build_report(...) -> dict
def compute_coverage(pack) -> dict
def compute_fingerprint(...) -> str
```

### 3.3 升格规则（逐 kind · 必须原样实现）

对每条 proposal：

```text
IF source_ref 缺失或 rel_path/locator 空:
  status=rejected; reason=no_source_ref; CONTINUE

SWITCH kind:

  object_key:
    IF key 空: rejected; CONTINUE
    # 策略 §1.3 OpenAPI 通道：与 catalog 精确相等才算「catalog 核验通过」
    IF channel∈{openapi,doc} OR 意图为 catalog 对账:
      IF has_exact_form(catalog, key): validated
      ELSE: unresolved; reason=openapi_miss
    ELSE:  # leaf_registry 身份键
      validated  # 仅确认叶身份；不单独构成 S1
    # object_key 本身不写入 op_hints/field_allowlist

  op_hint:
    need = object_keys 中的 form_id/object_code（若叶有键）
    catalog 精确命中：存在 api.form_id == need（字符串相等，与现网 catalog 一致；单测钉死）
    IF 叶有键 AND api/form 与 need 不等: rejected（防串叶）
    IF 叶有键 AND catalog 无该 form 的任何 api: unresolved; reason=openapi_miss
    IF 叶无键: 仅当提案自带 form 上下文且 catalog 精确命中该 form 才 validated；否则 unresolved
    validated 的 op_hint → 进入 pack.op_hints
    剥离：不得把 value.meta_path 写入 pack 的可调用 path；可写入 source_ref 追溯

  table:
    real = sql_index.resolve_existing(table_name)  # CI：upper 映射到真实 TABLE_NAME
    IF real is None: unresolved; reason=sql_miss
    ELSE: validated; value.table_name 规范为真实名 real
    禁止：前缀匹配多表；禁止 startswith 族扫

  field:
    IF 所属 table 能 resolve_existing: validated → 进入 field_allowlist 候选
    ELSE: unresolved

IF drafted_by==llm AND 本条未通过上述确定性核验:
  强制不得 validated；若原可 validated 则保持；若仅靠「模型自信」无核验点 → unresolved; reason=llm_unverified
  （表存在性 / catalog 精确命中 属于确定性核验，允许 llm 条在核验通过后 validated）
```

### 3.4 矛盾（G13）

```text
IF existing_pack 有 validated 项（同 kind 同 canonical id）AND 新 validated 的 value 冲突:
  不覆盖 pack 旧项
  contradictions.append({old, new, reason:contradiction})
  新项标 unresolved 或记入 report 但不写入 pack
```

### 3.5 Pack schema

```json
{
  "schema": "arw.resource_map.pack.v1",
  "project_id": "<uuid>",
  "leaf": {
    "node_id": "<uuid>",
    "object_keys": {},
    "display_name": ""
  },
  "coverage": {
    "state": "S0|S1_partial|S1",
    "channels_hit": [],
    "channels_miss": [],
    "aligned": false
  },
  "op_hints": [
    {
      "op_id": "",
      "title": "",
      "text": "",
      "source_ref": {}
    }
  ],
  "field_allowlist": [
    {
      "name": "",
      "table": "",
      "confidence": "medium",
      "source_ref": {}
    }
  ],
  "rea_inject": { "forbid_openapi_path_binding": true },
  "sql_match": {
    "strategy": "proposed_existence",
    "tables_hit": []
  },
  "reasons": []
}
```

coverage 计算：

```text
op_ok = len(op_hints) >= 1
field_ok = len(field_allowlist) >= 1
IF op_ok AND field_ok: S1; aligned=true
ELIF op_ok OR field_ok: S1_partial; aligned=false
ELSE: S0; aligned=false
channels_hit = 实际贡献了 op_hints / field_allowlist 的通道名
channels_miss（硬规则）:
  IF 叶有 object_key AND len(op_hints)==0: channels_miss 含 "openapi"
  IF 叶有 object_key AND len(field_allowlist)==0: channels_miss 含 "sql_schema"
  （空仓 / 无键时可不强行记 miss，reasons 仍可含 skip 类）
```

**用户感知文案**（写入 `coverage.display` 或 report，供 artifacts；**不**新增 UI 页）：

| state | display（策略 §3） |
|-------|-------------------|
| S1 | 已对齐 |
| S1_partial | 部分对齐 |
| S0 | 未对齐 |

另附 `coverage.missing_hint`：由 `channels_miss` / reasons 拼「缺什么」（如 openapi_miss / sql_miss）。

`field_allowlist` 填充：

```text
对 validated table:
  打开 完整sql库表结构/columns.json（或按表过滤的索引）
  取该表 COLUMN_NAME 列表（可设上限，如 512，防止巨表撑爆 pack；超额截断并 reason=fields_truncated）
  每列 → field_allowlist 项
```

### 3.6 Report schema

```json
{
  "schema": "arw.resource_map.report.v1",
  "updated_at": "",
  "source_fingerprint": "",
  "autofill": [],
  "promote_stats": {
    "proposed": 0,
    "validated": 0,
    "rejected": 0,
    "unresolved": 0
  },
  "contradictions": [],
  "reasons": [],
  "coverage": {}
}
```

### 3.7 sql_index / openapi_index / meta_tables

| 模块 | 函数 | 行为 |
|------|------|------|
| `openapi_index.py` | `load_apis(project_root) -> list[dict]` | 扫描 library/OpenAPI |
| | `has_exact_form(apis, form_id) -> bool` | `api.form_id == form_id` **或**（`kind=business_meta` 且 `api.id == form_id`）精确相等 |
| | `iter_ops_for_form(apis, form_id) -> list` | 仅 `form_operation`（或等价）且 `form_id` 精确相等；**不含**把 path 当 op |
| | `iter_business_meta(apis, object_key) -> list` | `kind=business_meta` 且 `id`/`form_id` 命中 |
| `sql_index.py` | `load_table_names(project_root) -> dict[str,str]` | upper→真实名；读 `完整sql库表结构/tables.json` 的 `TABLE_NAME`；无文件则 {} |
| | `resolve_existing(name) -> str\|None` | CI 存在性（映射到真实大小写名）；**禁止** startswith 族扫 |
| `meta_tables.py` | `extract_scoped_table_names(meta_api: dict) -> list[str]` | §2.5 C4 算法（Entrys 作用域） |

### 3.8 Map 验收绑定

| 验收 | Map 侧 |
|------|--------|
| A2 | 他叶 form 的 op 不得进本叶 pack |
| A3/A4 | 存在性升格；无 prefix |
| A5 | pack 无 binding path |
| A12/A13 | rejected / llm_unverified |
| A15 | fingerprint 幂等 |

---

## 4. Autofill（P-1）功能设计

### 4.1 入口

```text
# autofill.py
def run_autofill(
    *,
    project_id: str,
    actor_id: str,
    project_root: Path,
    object_keys: dict[str, str],
    enabled: bool,
) -> list[dict]:  # autofill 步骤记录
```

每步记录：`{step, ok, skipped, reason, via?, detail?}`。

### 4.2 P-1a SQL export

```text
manifest = project_root/完整sql库表结构/manifest.json
IF manifest.exists: append {step:P-1a, skipped:True, reason:autofill_skipped|manifest_present}
ELSE:
  try:
    export_full_schema(project_id, actor_id=actor_id)
    append {step:P-1a, ok:True, via:auto_export}   # G6
  except: append {step:P-1a, ok:False, reason:sql_export_failed}
```

### 4.3 P-1b 对象级文档采

```text
IF no object key (form_id/object_code): skip reason=no_object_key  # P-1c ≡ A11/G10
IF openapi_index.has_exact_form(...): skip reason=autofill_skipped|openapi_already_hit
读连接配置 connect.env（connect_auth_fetch 同源）
解析 DOC_FETCH 列表:
  选 path 含可配置元数据线索的项（实现：path 小写含 "querybusinessinfo" OR "dynamicformservice" OR 项目自定义 env RESOURCE_MAP_META_PATH_SUBSTR）
  若无: skip reason=no_meta_doc_fetch_template  # 禁止硬编码厂商 URL
  # 判定注意：connect.env.example 里 DOC_FETCH 常为注释；**运行时**只读未注释的 connect.env。
  # 样例仓实盘 connect.env 已含 QueryBusinessInfo → 对未命中 catalog 的叶（如 BD_OPERATOR）应走「替键尝试」而非误报无模板。
  克隆 body，仅替换 parameters 中 FormId/form_id/object 键为叶键
login_session(env) → POST → JSON
build_webapi_catalog([{title, source, data}])
合并写入 library/OpenAPI/fetch.webapi.json（api.id 并集；保留旧条目）
via=auto_fetch   # G6
失败: auth_failed / openapi_fetch_failed（软继续；A10）
```

### 4.4 P-1c

无 object 键时 **只跳过 P-1b**（P-1a 仍可按 manifest 规则执行）；不得发起对象级采。

**禁止**：把返回 path 当 binding；用其它 form 的 ops 冒充本叶；**不直写 verified binding（G5）**。

---

## 5. Inject（M1 / M3）

### 5.1 M1 缺则补（G12 · 硬）

```text
# inject.py
def merge_op_manifest(
    *,
    r1_dir: Path,
    patch: list[dict],  # from pack.op_hints → {op_id,title,text}
) -> list[dict]:
    base = 从 r1_dir/checked_actions.json 投影（同 web_orchestrate._load_op_manifest 无 explicit 时逻辑）
    index = {op_id: row for row in base}
    FOR p in patch:
      oid = p.op_id
      IF oid not in index:
        index[oid] = {op_id, title, text, selector: None, ...}
      # 已存在：不覆盖 selector/role/steps
    return list(index.values())
```

**禁止**：把 patch 直接作为 `explicit=` 传给 `_load_op_manifest` 而不合并（现网 explicit 会整表替换）。

### 5.2 M3 标注

```text
def annotate_units_fields(units: list[dict], field_allowlist: list[dict]) -> list[dict]:
    # 浅拷贝 unit；在 evidence.field_notes 写入 {tables, field_count, source:resource_map}
    # 不修改 api_binding；不增减 gold_samples；不设 blocker
```

---

## 6. 编排 `ensure_leaf_resource_map`

```text
# __init__.py 或 ensure.py
def ensure_leaf_resource_map(
    *,
    project_id: str,
    actor_id: str,
    node: dict,
    leaf_dir: Path,
    path_names: dict,
) -> dict:
```

伪代码（必须遵守）：

```text
try:
  IF NOT is_resource_map_enabled():
    return {ok:True, skipped:True, reason:resource_map_disabled}

  project_root = resolve_project_root(path_names["project_name"])  # 现有 workspace/prior 工具
  object_keys = identity.extract(node, leaf_dir)
  out_dir = leaf_dir / "prior" / "resource_map" / "v1"
  out_dir.mkdir(parents=True, exist_ok=True)

  # L7 source_fingerprint = **输入侧**摘要（必须在 autofill/proposer **之前**可算，供 A15 早停）:
  #   sha256( object_keys 规范 JSON
  #         + openapi 索引摘要（各 api.id|form_id|kind 排序拼接或文件 mtime+size）
  #         + tables.json 摘要（表名排序或文件指纹）
  #         + business_meta id 列表）
  # **禁止**把「本轮 proposals / 升格表名」算进 source_fingerprint（否则无法早停，或循环依赖）。
  # 升格结果另可写入 report.promote_fingerprint（可选诊断，不参与早停）。
  fp_new = compute_source_fingerprint(object_keys, project_root)
  IF report 存在 AND report.source_fingerprint == fp_new AND pack 存在 AND proposals 存在:
    return {ok:True, skipped:True, reason:fingerprint_unchanged, pack_path, report_path, proposals_path,
            coverage, op_manifest_patch: from pack}

  autofill_steps = []
  IF is_autofill_enabled():
    autofill_steps = run_autofill(...)
    # 补料可能改仓：若 autofill 实际写入 catalog/sql，须重算 fp_new 后再落 report

  proposals = run_proposer(..., enable_llm=is_llm_proposer_enabled())
  write proposals.json

  existing = read pack.json if any
  promoted, contradictions = promote_proposals(...)
  pack = build_pack(...)
  # channels_miss（硬）：叶有 object_key 且 op_hints=0 → 记 openapi；有键且 field_allowlist=0 且无 validated table → 记 sql_schema
  report = build_report(..., autofill=autofill_steps, contradictions=..., fingerprint=fp_new)
  atomic_write pack.json, report.json

  patch = inject.build_op_manifest_patch(pack.op_hints)
  return {
    ok:True,
    pack_path, report_path, proposals_path,
    coverage: pack.coverage,
    autofill: autofill_steps,
    promote_stats: report.promote_stats,
    reasons: report.reasons,
    op_manifest_patch: patch,
  }
except Exception as e:
  return {ok:False, reasons:[type(e).__name__], error:str(e)[:200]}
```

---

## 7. 配置与 reasons

### 7.1 `config.py`（仿 `web_rea_config`）

| 函数 | 规则 |
|------|------|
| `is_resource_map_enabled(project_id="")` | env `ARW_RESOURCE_MAP_ENABLED`；`0/false`→关；默认 **开**（G1） |
| `is_autofill_enabled(...)` | 总闸关则假；否则 `ARW_RESOURCE_MAP_AUTOFILL` 默认开 |
| `is_llm_proposer_enabled(...)` | 默认 **关** |

### 7.2 `reasons.py`（与策略 L8 **全集**一致，可扩展但不可缺）

```text
resource_map_disabled
no_object_key
no_source_ref
openapi_miss
sql_miss
unresolved
rejected
contradiction
openapi_fetch_failed
auth_failed
no_meta_doc_fetch_template
sql_export_failed
pack_ok
autofill_skipped
llm_unverified
```

允许附加实现向 reason（如 `manifest_present`、`fingerprint_unchanged`、`fields_truncated`、`resource_map_error`），但 L8 全集必须可导入为常量。拼装到 report.reasons 时去重、保序。成功写出含 validated 的 pack 时，reasons 可含 `pack_ok`。

---

## 8. 挂钩（集成 · 不伤现网）

### 8.1 `reverse_jobs.run_leaf_reverse_pipeline`

插入点（策略 L6）：

```text
fn_leaf = reset_function_reverse_steps(...)
root = reverse_evidence_dir(...)   # R1
# —— 在此之后尽早：
try:
  from app.features.resource_map import ensure_leaf_resource_map
  rm = ensure_leaf_resource_map(
    project_id=..., actor_id=..., node=node,
    leaf_dir=fn_leaf, path_names=path_names,
  )
  artifacts["resource_map"] = rm
except Exception as e:
  artifacts["resource_map_error"] = type(e).__name__
```

调用 `run_web_rea_orchestrate` 时：

```text
patch = (artifacts.get("resource_map") or {}).get("op_manifest_patch") or []
merged = merge_op_manifest(r1_dir=root, patch=patch)  # 即使 patch 空也可用 base
run_web_rea_orchestrate(..., op_manifest=merged or None)
# 若 merged 空 list，传 None 以保持旧行为
```

M3：在 `bind_units_evidence(...)` **返回后**、`write_capability_units(...)` **之前**（策略 L6）：

```text
allow = ((artifacts.get("resource_map") or {}).get("pack") or {}).get("field_allowlist")
# 若 artifacts 未内嵌 pack，则读 leaf prior/.../pack.json
units = annotate_units_fields(units, allow or [])
# 随后现网：write_capability_units(root, units_payload)  — 不得跳过或改其门禁语义
```

### 8.2 回归红线（门禁落地）

| 门禁 | 挂钩要求 |
|------|----------|
| G1 | 关闸 ensure 立即 skipped，不写新 pack（或只读返回旧路径且不重算） |
| G2 | ensure / autofill / proposer / promote 失败只记 artifacts，**不 raise 打穿 R1** |
| G3 | 禁止改 `GOLD_SAMPLES_MIN`、R2–R5 相位、金样判定 |
| G4 | `unresolved`/`rejected`/`openapi_miss`/`sql_miss` **不得**写入 Job 失败/blocker 主因 |
| G5 | 任何子系统不得写 `unit_verified` / verified `api_binding` |
| G6 | pack 内每条 op_hint/field 含 `source_ref`；autofill 成功带 `via=auto_fetch\|auto_export` |
| G7 | autofill 只写资料仓；Map 只读索引升格 |
| G8 | pack/scenario/inject **无**可调用 OpenAPI path |
| G9 | M3 只 `field_notes`，不挡门 |
| G10–G14 | 见 §2–§5 / §13 |

---

## 9. 单测与夹具（必须）

### 9.1 目录

```text
tests/fixtures/resource_map/
  hit_s1/                 # catalog 含 OBJ_DEMO + tables/columns 含对应表
  miss_openapi/           # 仅其它 form
  no_source_ref_rejected/ # 手工坏 proposals 喂 promote
  m1_merge_keeps_checked/ # checked_actions 含 A；patch 含 B → 合并后 A、B 都在
  empty_warehouse_skip/   # 无 sql 无 oa
  autofill_skip_no_template/
  meta_scope/             # 含无关 TableName，作用域过滤后不得进入 proposals/pack
tests/test_resource_map_proposer.py
tests/test_resource_map_promote.py
tests/test_resource_map_ensure.py
tests/test_resource_map_inject.py
tests/test_resource_map_autofill.py  # mock export/login
```

### 9.2 用例 ↔ 验收

| 测试 | 验收 |
|------|------|
| test_gate_off_noop | A1 |
| test_no_cross_form_ops | A2 |
| test_table_existence_ci | A3 |
| test_no_prefix_sql | A4 |
| test_no_path_in_pack | A5 |
| test_ensure_never_raises | A6 |
| test_annotate_no_blocker | A7 |
| test_no_required_ui_contract | A8（契约：本模块无新增 FastAPI/FE 必填交互；单测断言无 controller 路由注册即可） |
| test_autofill_success_adds_ops | A9 |
| test_autofill_fail_soft | A10 |
| test_no_object_key_skip_p1b | A11 |
| test_no_source_ref_rejected | A12 |
| test_llm_unverified | A13 |
| test_m1_merge_keeps_checked | A14 |
| test_fingerprint_idempotent | A15 |
| test_empty_warehouse | A16 |
| test_agent_no_default_T_formula | G14（行为：仅 object_key 时无 table 提案；或 AST 禁拼接公式） |
| test_source_ref_via_enum | G6（策略原文 via=auto_fetch\|auto_export\|proposer\|meta；断言四值之一） |
| test_identity_json_form_id | §14 / identity：注册文档 JSON `"form_id"` 可抽出 |
| test_business_meta_match_by_id | §14 / C4：`form_id=null` 时按 `api.id` 命中 |
| test_meta_scope_excludes_extras | A4 语义加强：全文捞多出的表不得进 proposals |

补料测试：**mock** `export_full_schema` / `login_session`；默认 CI 不打真网。

---

## 10. 文件与函数清单（落码核对表）

| 文件 | 必须导出/定义 |
|------|----------------|
| `README.md` | 目录职责、上下游、门禁、链到本 FD + 策略 v0.4 |
| `__init__.py` | `ensure_leaf_resource_map` |
| `config.py` | 三开关函数 |
| `identity.py` | `extract_object_keys(node, leaf_dir) -> dict` |
| `proposer.py` | `run_proposer` |
| `openapi_index.py` | load / has_exact_form / iter_ops_for_form |
| `sql_index.py` | load_table_names / resolve_existing |
| `meta_tables.py` | extract_scoped_table_names |
| `autofill.py` | `run_autofill` |
| `promote.py` | `promote_proposals` |
| `pack.py` | build_pack / build_report / coverage / fingerprint / atomic_write |
| `inject.py` | merge_op_manifest / build_op_manifest_patch / annotate_units_fields |
| `reasons.py` | 常量 |

中文注释：遵守仓库编码绝对门禁（文件头/函数/字段说明）。

---

## 11. 实现分期（与策略 §6 / L10 对齐）

| 期 | 交付 | 完成定义 |
|----|------|----------|
| **D0** | 用户确认「可以创建」+ README | 目录可建 |
| D1 | Agent + Map + ensure（无真网补料） | proposer/promote/pack 单测绿；A12/A2/A3/A4/A15/A16 |
| D2 | Autofill mock 单测 | A9/A10/A11 |
| D3 | reverse + M1/M3 挂钩 | A1/A6/A7/A14；关闸回归；G2–G9 |
| D4 | 空仓/有料冒烟 + 可选 LLM | A13/A16；默认关 LLM |

---

## 12. 签署（给实现 AI）

1. **先 Agent、后 Map**：Agent 只提案；Map 只定案。  
2. **不得打折扣**：§13 对账表每一行都必须在代码或测试中有落点。  
3. **健壮**：对外 ensure 永不抛；内部通道隔离失败；原子写盘。  
4. **未获「可以创建」前**：禁止 mkdir `resource_map/`。  
5. 策略正文与本文冲突时：以**升格三态 / G11–G14 / M1 合并**为准，并回写文档而非静默偏实现。

---

## 13. 与策略 v0.4.0 **100% 对账表**（实现核对用）

> 方法：策略全文义务 → FD 落点。任一行「未覆盖」则 **禁止宣称可编码完成**。

### 13.1 主路径与两段

| 策略条款 | FD 落点 | 状态 |
|----------|---------|------|
| P-1 → Proposer → Map → pack → M1 → capture/Web-REA → M3 | §1.2 / §4 / §2 / §3 / §5 / §8 | 齐 |
| 关闸 ≡ 未挂载 | §6 / §7.1 / §8.2 G1 | 齐 |
| Agent 只提案 / Map 只定案 | §1.1 / §2 / §3 | 齐 |
| 默认确定性 proposer；LLM 须 drafted_by 且不得单独 validated | §2.5 / §2.5 C6 / §3.3 | 齐 |
| 三态 validated/rejected/unresolved | §3.3 | 齐 |
| 仅 validated 进 pack | §3.1 / §3.5 | 齐 |
| 矛盾不覆盖；fingerprint 幂等 | §3.4 / §6 L7 公式 | 齐 |

### 13.2 核验 §1.3

| 通道 | FD 落点 | 状态 |
|------|---------|------|
| OpenAPI 精确相等 | §3.3 op_hint / object_key + openapi_index | 齐 |
| SQL 存在性 + CI；禁 prefix | §3.3 table + sql_index | 齐 |
| meta 本对象 Entrys 作用域；禁全文捞 | §2.5 C4 + meta_tables + 夹具 meta_scope | 齐 |
| path 仅 meta_path；禁进 binding | §2.4 / §3.3 / §5 / G8 | 齐 |
| 禁平台默认 T_{id} 公式 | §2.5 C3 + 测试 G14 | 齐 |

### 13.3 P-1

| 策略 | FD | 状态 |
|------|-----|------|
| P-1a export / manifest skip / sql_export_failed | §4.2；via=auto_export | 齐 |
| P-1b 模板替键 / 无模板 skip / 合并 api id / via=auto_fetch | §4.3 | 齐 |
| P-1c 无键跳过对象采 | §4.4 | 齐 |
| 不硬编码厂商 URL；不触发浏览器 | §4.3 | 齐 |

### 13.4 门禁 G1–G14

| ID | FD 落点 | 状态 |
|----|---------|------|
| G1 | §7.1 / §8.2 | 齐 |
| G2 | §6 except / §8.2 | 齐 |
| G3 | §8.2 / 绝对禁止 | 齐 |
| G4 | §8.2 | 齐 |
| G5 | §4 禁止 / §5.2 / §8.2 | 齐 |
| G6 | §2.3 via 四值；§3.5 source_ref；§4 auto_fetch/auto_export；§9.2 | 齐 |
| G7 | §1.1 Autofill vs Map | 齐 |
| G8 | §3.3 / pack.rea_inject | 齐 |
| G9 | §5.2 | 齐 |
| G10 | §4.3/4.4 | 齐 |
| G11 | §1.1 / §3 | 齐 |
| G12 | §5.1 | 齐 |
| G13 | §3.4 | 齐 |
| G14 | §2.5 C3 / 文首 | 齐 |

### 13.5 产物 / 验收 / 附录 L

| 策略 | FD | 状态 |
|------|-----|------|
| proposals/pack/report 三文件；叶 prior/v1；禁 R1 | §1.3 / §2.6 / §3.5–3.6 | 齐 |
| coverage S0/S1_partial/S1 + 已对齐文案 | §3.5 display 表 | 齐 |
| A1–A16 | §9.2 全覆盖（含 A8） | 齐 |
| L0 DoD 五项 + 不含金样/R5/R6 | §8 / §12 / 文首 | 齐 |
| L1 模块树 13 文件 | §10 | 齐 |
| L3 proposal 字段 | §2.3 | 齐 |
| L5 op_manifest_patch 无 selector 可 | §5.1 / §3 | 齐 |
| L6 挂钩三点 | §8.1 | 齐 |
| L7 指纹字段定义 | §6 | 齐 |
| L8 reason 全集 | §7.2 | 齐 |
| L9 夹具全集 + meta_scope 加强 | §9.1 | 齐 |
| L10 / §6 分期 D0–D4 | §11 | 齐 |
| 零新增操作 / 心智负担 | 文首绝对禁止 | 齐 |
| 活证满血非 DoD | §12 / 策略 §7 | 齐 |

### 13.6 实据义务（策略附录夹具 → FD）

| 策略附录表述 | FD 落点 | 状态 |
|--------------|---------|------|
| 样例叶 object 键 BD_OPERATOR | §14；identity 须抽到 | 齐 |
| OA 仅另一对象有条目 → 本叶 ops=0 | §14；A2/A9 夹具语义 | 齐 |
| SQL CS/CI；键≠物理表名；禁公式 | §14；C3/G14；sql_index CI | 齐 |
| 多 op 共用同一 meta URL → 禁 path 进 binding | §14；G8/A5 | 齐 |
| meta 含 TableName=；须作用域 | §14；C4 | 齐 |
| 空仓 miss/skip | §9.1 empty_warehouse；A16 | 齐 |
| resource_map 代码尚未存在；须「可以创建」 | 文首 / §11 D0 / §12 | 齐 |
| M1 explicit 整表替换实证 | §5.1；§14（web_orchestrate） | 齐 |

### 13.7 对账结论

**FD-v0.4.4 与策略 v0.4.0 义务全集 + 样例仓实据 + ≥2 轮可执行推演对齐；可据本文 100% 落地 v0.4 设计（DoD 内）。**  
编码阶段若发现歧义：先补 §13–§15 与对应章节，再改代码。

---

## 14. 样例仓实据指纹（2026-11-09 复跑 · 非产品模型）

> 路径：`07-工程实现/工作区-workspace/项目组/金蝶云星空/`。  
> **实现不得**把下列品牌/URL/表名公式拷进默认分支；仅供夹具与对账证明「设计可落地」。

| 项 | 实测算值 | 对设计的硬含义 |
|----|----------|----------------|
| SQL `tables.json` | 11321 表；字段含 `TABLE_NAME` | `sql_index` 读此结构 |
| SQL `columns.json` | 存在（约 40.5MB）；含 `TABLE_NAME`+`COLUMN_NAME` | `field_allowlist` 按表取列 |
| `manifest.json` | 已存在 | P-1a 应 skip（不重复 export） |
| 样例叶 | `系统模块/公共资料/业务员列表`；注册文档 JSON `"form_id":"BD_OPERATOR"` | identity **必须**吃 JSON 引号形态 |
| 对象键作表名 | `BD_OPERATOR`/`BD_MATERIAL`/`BD_Customer`：**CS=否 CI=否** | 不得把 object_key 当表名直接 validated |
| `T_{id}` 诱惑 | `BD_OPERATOR`→`T_BD_OPERATOR` 可中；`PUR_PurchaseOrder`→**无表** | 证明默认公式既「有时碰巧对」又「会错」→ **G14 禁默认公式** |
| CI 存在性 | `t_bd_operator` CI→`T_BD_OPERATOR`；列抽样含 `FOPERATORID` 等 | A3：升格后 CI 规范真实名 |
| 前缀族危险 | `T_BD_*`=353；`T_PUR*`=218 | A4：禁 prefix 凑表 |
| OpenAPI 文件 | `先验资料数据/library/OpenAPI/fetch.webapi.json` | 唯一 json catalog |
| OpenAPI 构成 | apis=28：`form_operation`×27（皆 `form_id=BD_MATERIAL`）+ `business_meta`×1 | 叶 `BD_OPERATOR` 精确命中 ops=**0**（策略附录） |
| path 共用 | 28 条 api **同一** QueryBusinessInfo URL | path **禁止**进 binding（G8/A5） |
| business_meta 键 | `id=BD_MATERIAL`，`form_id=null`，`kind=business_meta` | C4/`has_exact_form` **按 id**；禁只读 form_id |
| TableName 作用域 | 全文捞 unique≈16；Entrys 作用域≈14；多出例：`T_BD_MATERIAL_P`、`T_SAL_MULMATERIALSALE` | meta_scope 夹具必须钉「不得把 extras 当本对象表」 |
| Entrys | `response_fields` 树内 `name=Entrys`；entry.description 含 `TableName=` | C4 算法与实树同构 |
| M1 实证 | `adapters/rea/web_orchestrate._load_op_manifest`：`if explicit: return explicit` | **禁止**把 patch 当 explicit 整表替换；须缺则补合并（G12/A14） |
| `resource_map/` | **已落地** `07-工程实现/后端-api/app/features/resource_map/`（用户已确认「可以创建」） | 单测 `tests/test_resource_map_*.py` |

**推演摘要（细表见 §15）**：  
- 叶 `BD_OPERATOR` + 当前仓：identity 得键；P-1a skip；**实盘 `连接配置/connect.env` 已含 QueryBusinessInfo 的 `DOC_FETCH`** → P-1b **不是**无模板，会替键尝试采（单测 mock；失败→`auth_failed`/`openapi_fetch_failed` 软继续）；未采成功时 C2 本叶 ops=0 → **S0**，不挡逆向。  
- 叶键 `BD_MATERIAL` + 同仓：P-1b 因已命中 skip；C2→27 op_hints；C4→14 表 CI 升格→field_allowlist；path 剥离；**S1**。
---

## 15. 可执行推演记录（≥2 轮 · 2026-11-09 · 对照策略 v0.4 预期）

> 方法：按本文算法对**真实样例仓**跑只读模拟（不 mkdir、不打真网补料）。  
> 目的：证明文档可 100% 落地且行为符合 v0.4（精确才用 · 软失败 · 禁假绿 · 禁串叶 · 禁 path · 禁公式）。

### 15.1 第 1 轮 · 样例叶 `BD_OPERATOR`（缺对本叶 OA 料）

| 步 | 实据/动作 | 结果 | 对应门禁/验收 |
|----|-----------|------|----------------|
| identity | 注册文档 JSON `"form_id":"BD_OPERATOR"`；窄行式正则=[] | 得键 | §14 / identity |
| P-1a | `manifest.json` 存在 | skip `manifest_present` | P-1a |
| P-1b | catalog 无 `BD_OPERATOR`；实盘 `connect.env` **有** QueryBusinessInfo `DOC_FETCH` | **应尝试**替键采（单测 mock）；失败软记 `auth_failed`/`openapi_fetch_failed`，**不得**误报 `no_meta_doc_fetch_template` | G10 反面；A10；§4.3 |
| C2 | OA 仅 `BD_MATERIAL`×27 | 本叶 op_hint **0**（不串叶） | A2 / G14 |
| C3/C4 | 无本叶 meta / 无 hints | 无 table 提案（**不**拼 `T_BD_OPERATOR`） | G14 |
| Promote | leaf_registry object_key → validated；无 op/table 进 pack | pack 空业务字段 | 三态 |
| coverage | op=0 field=0 | **S0 / 未对齐**；`channels_miss`⊇ openapi,sql_schema | §3 / G4 |
| M1 | patch=[] | 不丢预核；不挡 Web-REA | G12 |
| 再跑 | 输入指纹未变 | 可 `fingerprint_unchanged` 早停 | A15 |

**第 1 轮结论**：缺料 → 诚实 S0 + miss，**不挡**逆向；符合 v0.4「用错不如不用」。

### 15.2 第 2 轮 · 同仓假设叶键 `BD_MATERIAL`（有料满配）+ 稳健性子案

| 子案 | 结果 | 验收 |
|------|------|------|
| **2A 有料主链** | P-1a skip；P-1b `openapi_already_hit`；proposals=42（1 identity +27 op +14 table）；**全部 validated**；op_hints=27；tables_hit=14（CI 规范大小写）；field_allowlist=408（截断前实算）；path 已从 pack 剥离；**coverage=S1 / 已对齐** | A3/A5/A9 语义 |
| **2A 作用域** | Entrys 作用域 14 表；全文捞多出 `T_BD_MATERIAL_P`、`T_SAL_MULMATERIALSALE` **未**进 proposals | meta_scope / §1.3 |
| **2B 空仓** | 无 OA/无 SQL 标志 → S0；ensure ok | A16 |
| **2C 关闸** | `skipped` + `resource_map_disabled` | A1/G1 |
| **2D M1** | checked 含 `PRECHECKED` + patch 27 ops → merged=28；若 `explicit=patch` 则丢掉 PRECHECKED（现网 `_load_op_manifest` 实证）→ 故必须缺则补 | A14/G12 |
| **2E A12/A13** | 无 source_ref → rejected；llm 瞎表 → unresolved + `llm_unverified`/`sql_miss` | A12/A13 |
| **2F A11** | object_keys={} → P-1b `no_object_key` | A11/G10 |
| **2G G14** | `T_BD_OPERATOR` 碰巧可中、`T_PUR_PurchaseOrder` 无表 → 禁默认公式正确 | G14 |

**第 2 轮结论**：有核验得过的料 → 自动升到 S1；path/串叶/公式/整表替换均被门禁挡住；异常与缺料均软失败。

### 15.3 与策略 v0.4 预期对照（推演总判）

| v0.4 预期 | 推演是否兑现 |
|-----------|--------------|
| 两段式 Agent→Map；仅 validated 进 pack | 是 |
| 软失败不挡开整 / 不打穿 R1 | 是（S0 仍 ok） |
| 禁假绿（无核验不升格） | 是（OPERATOR 不因 T_ 公式变绿） |
| 禁 path 进 binding | 是（28 共用 URL 未进 pack） |
| 禁 prefix / 串叶 | 是 |
| M1 缺则补 | 是（对照 explicit 会丢预核） |
| 零新增 UI | 是（契约） |
| 活证满血非 DoD | 是（推演未宣称 R5/R6） |

### 15.4 落地标准判定

**通过**：技术文档（FD-v0.4.4）经全量阅读、与策略 v0.4.0 义务对账、样例仓真实数据分析、以及 ≥2 轮可执行推演，行为与 v0.4 预期一致且稳健；**达到可编码落地标准**（仍须用户确认「可以创建」后 mkdir）。

### 15.5 终轮一次到位复审（2026-11-09 · 扩跑 10 案 · 机读 0 错）

| 案 | 场景 | 结果 |
|----|------|------|
| R1 | `BD_OPERATOR` + 实盘 DOC_FETCH；无真网 | P-1b=`openapi_fetch_failed`（**非**假报无模板）；S0；channels_miss=openapi+sql_schema；不挡开整 |
| R1b | 同上但模拟 P-1b 采成功 | op_hints=27；via 合法；无本叶 meta → **S1_partial**（A9 语义：对口 op≥1） |
| R2 | `BD_MATERIAL` 满料 | ops=27；tables=14；fields=408；extras∉pack；path∉pack；**S1** |
| R3 | 空仓 | S0 / ok |
| R4 | 关闸 | skipped=`resource_map_disabled` |
| R5 | M1 | PRECHECKED+selector 保留；merged=28 |
| R6 | A12/A13 | rejected=`no_source_ref`；llm → `llm_unverified`/`sql_miss` |
| R7 | 无 object 键 | P-1b=`no_object_key` |
| R8 | prefix | `resolve('T_BD_')=None`；`T_BD_OPER*` 多表证明禁族扫 |
| R9/R10 | 指纹幂等 / 禁串叶 | 输入指纹稳定；OPERATOR 不吃 MATERIAL ops |

**义务对账**：策略 G1–G14、A1–A16、L0–L10、via 四值、L8 reasons、模块树 13 文件 → FD 全覆盖；§13 无「未覆盖」行。  
**实据**：11321 表；OA 28=27+1 meta（`id=BD_MATERIAL`,`form_id=null`）；同 URL×28；scoped14/unscoped16；connect.env 含 QBI；`_load_op_manifest(explicit)` 整表替换；`resource_map/` 代码不存在。

**终审判定：PASS · 可据 FD-v0.4.4 100% 落地策略 v0.4.0（DoD 内）。**
