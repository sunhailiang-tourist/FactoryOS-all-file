# 架构落地 · 优化步骤 — 真逆向 R5 功能 CT 透视

**登记日**：2026-10-28  
**状态**：**设计完成 · 执行见 [`真逆向R5功能CT执行.md`](./架构落地-优化步骤-真逆向R5功能CT执行.md)**（schema 已升 1.1.0；未改生成器业务码）  
**产物名**：`R5/代码包/capability.ct.json`（机器主真源）+ 可选 `capability.ct.md`（人读目录，由 CT 渲染，不另造第二真源）

**上游**：
- [`架构落地-优化步骤-真逆向R5独立可执行功能包.md`](./架构落地-优化步骤-真逆向R5独立可执行功能包.md)
- [`../03-机读契约/capability.ct.schema.json`](../03-机读契约/capability.ct.schema.json)
- [`../03-机读契约/capability.ct.example.bd_operator.json`](../03-机读契约/capability.ct.example.bd_operator.json)
- [`../03-机读契约/能力元模型.schema.json`](../03-机读契约/能力元模型.schema.json)（发布态子集；CT 更细，可投影）

**一句话**：R5 功能包除可执行代码外，强制带一份 **CT 透视 JSON**——层次固定、字段宁多勿缺，使人与 AI 都能全量理解：归属模块、能做什么、功能点入口、API 入参出参、字段字典、可组合关系；并预置 MCP/OpenAI/Anthropic 投影供 R6 注册。

---

## 0. 联网真源对照（非捏造）

本轮实际打开/检索的规范（2026-10-28）：

| # | 真源 | URL | 取用精华 |
|---|------|-----|----------|
| 1 | **MCP Tools** | https://modelcontextprotocol.io/specification/2026-07-28/server/tools · GitHub `modelcontextprotocol` | Tool=`name`+`description`+`inputSchema`(+可选`outputSchema`)；无参用 `{type:object, additionalProperties:false}` |
| 2 | **OpenAI Function** | https://github.com/openai/openai-python `FunctionDefinition` | `name`+`description`+`parameters`(JSON Schema)+可选`strict` |
| 3 | **Anthropic Tool Use** | https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools | `name`+`description`+`input_schema`+可选`input_examples`/`strict`；description 要写清何时用/如何表现 |
| 4 | **A2A Agent Card / Skills** | https://a2a-protocol.org/latest/specification/ · Google Agent Registry | 身份+`skills[]`（id/name/description/tags/examples）；发现与路由靠卡片 |
| 5 | **OpenAPI 3.1 Operation** | https://spec.openapis.org/oas/v3.1.2.html | `operationId`+parameters/requestBody+responses；多 API 透视模板 |
| 6 | **本仓能力元模型** | `03-机读契约/能力元模型.schema.json` | fidelity/risk/errors/pagination 等治理字段；CT 兼容可投影，不替代 CT |

### 0.1 共性结论（数据分析）

业界「AI 可调度能力描述」收敛为三层：

1. **发现层**：是谁、属哪、标签/技能（A2A skills / Agent Card）。  
2. **调用层**：每个可调单元的 name + 详尽 description + **JSON Schema 入参**（MCP/OpenAI/Anthropic 同构）。  
3. **契约层**：出参、错误、鉴权、副作用（OpenAPI responses + 本仓 errors/risk）。

**单靠 `register.json`（现行仅 entry/field_keys）不够 CT**；必须扩展为完整透视文档，并内嵌三家投影，避免 R6 再猜。

---

## 1. 产品意图（锁死）

| 诉求 | CT 对应块 |
|------|-----------|
| 隶属模块/项目 | `ownership` + `taxonomy` |
| 能做什么 / 不能做什么 | `what_it_can_do` / `what_it_cannot_do` / `do_not_use_when` |
| 几个独立功能点 + 入口 | `feature_points[]`（每点 `entry`） |
| 几个 API + 入参/返回 | `apis[]`（`input_schema`/`output_schema`/`errors`/`auth`） |
| 字段宁多勿缺 | `field_dictionary[]`（含 reserved 环境变量字段） |
| 灵活组合 | `composition`（composable_with / conflicts / suggested_chains） |
| AI 注册零猜 | `invoke_contract.{mcp,openai,anthropic}_projection` + `exports_for_ai` |

**纪律**：键必须存在；暂无不上的用 `[]` / `null` 策略（数组用空数组，不用省略键）。`additionalProperties:false` 防漂移。

---

## 2. 文件形态（最佳格式裁定）

| 文件 | 角色 |
|------|------|
| **`capability.ct.json`** | **唯一真源**（机读 + AI 注册） |
| `capability.ct.schema.json` | 仓级 JSON Schema（校验） |
| `capability.ct.md`（可选生成） | 人读目录：只链到 CT 各节，禁止手写第二真相 |
| `register.json` | 保持薄发现；增加 `"ct": "capability.ct.json"` 指针 |

格式选 JSON 而非纯 Markdown：**AI 解析稳定性、可 schema 校验、可直接投影 MCP/OpenAI/Anthropic**；人读靠同构 md 渲染或 IDE 折叠 JSON。

---

## 3. JSON 顶层结构（规划摘要）

完整 schema 见 [`capability.ct.schema.json`](../03-机读契约/capability.ct.schema.json)。  
完整示例（业务员列表）见 [`capability.ct.example.bd_operator.json`](../03-机读契约/capability.ct.example.bd_operator.json)。

```text
capability.ct.json
├── schema / schema_version / capability_id / title / summary / description
├── ownership（项目/模块/功能/路径/id）
├── taxonomy（domain/system_layer/verb/tags）
├── status / fidelity / risk_class
├── what_it_can_do[] / what_it_cannot_do[] / do_not_use_when[]
├── composition
│     ├── composable_with[]（可组合 + join_fields）
│     ├── requires_upstream[] / conflicts_with[]
│     └── suggested_chains[]
├── feature_points[]   ← 独立功能点 + entry + inputs/outputs
├── apis[]             ← 每个 API 入参/出参/错误/鉴权
├── field_dictionary[] ← 字段 CT（宁多）
├── errors[]
├── runtime（语言/init/modes/库）
├── invoke_contract
│     ├── primary_entry
│     ├── mcp_projection
│     ├── openai_projection
│     └── anthropic_projection
├── evidence_refs[]
├── exports_for_ai（routing_hints / slot_filling / negative_examples）
├── source_system（FormId/端点）
└── generated_at / generator
```

---

## 4. 与现行 R5 包关系

| 现行 | CT 增量 |
|------|---------|
| `register.json` | 保留；加 `ct` 指针；不删 invoke/init |
| `readme.md` | 人读摘要；详细以 CT 为准 |
| `runtime_config` / sql 种子 | 生成 CT 时回填 `field_dictionary` / `source_system` |
| 平台 `run_r5` | 落码后：`write_mvc` 同步写 `capability.ct.json`；缺 CT → `r5_blocked` |

R6：只读 CT → 取 `invoke_contract.*_projection` 挂工具表；禁止手写第二份工具描述。

---

## 5. 生成与校验（落码后）

1. `write_mvc_code_package` / 新函数 `write_capability_ct(...)` 渲染 CT。  
2. 用 `capability.ct.schema.json` 校验（jsonschema）。  
3. 断言：`feature_points.length>=1` · `apis.length>=1` · `field_dictionary` 覆盖全部 `field_keys` · 三家 projection.name 一致。  
4. 单测：业务员列表示例形状 + 生成器输出过 schema。

---

## 6. DoD（本切片设计 · 落码验收）

1. 仓内存在 schema + 业务员示例，且示例能通过 schema（落码时自动化）。  
2. R5 生成物含 `capability.ct.json`；`register.json` 含 `ct` 指针。  
3. CT 含 ownership / feature_points / apis / field_dictionary / composition / 三家 projection。  
4. 缺 CT 不得 `r5_code_verified`。  
5. 不在本切片实施 R6 挂载。

---

## 7. 推演（相对现状）

| 轮 | 依据 | 结论 |
|----|------|------|
| 1 | 现行 `register.json` 仅 10 余键 | 不足 AI 全量透视 → **必须加 CT** |
| 2 | MCP/OpenAI/Anthropic 入参同构 JSON Schema | CT 内嵌三投影 → R6 零翻译成本 |
| 3 | 叶包已有 FormId/FieldKeys/多 API 端口 | 生成器可填满示例级 CT，成本中低 |

**裁定**：设计合理；确认后落码进生成器。

---

## 8. 变更记录

| 日期 | 动作 |
|------|------|
| 2026-10-28 | 联网对照 MCP/OpenAI/Anthropic/A2A/OpenAPI + 本仓元模型 → schema/示例/本文 |
