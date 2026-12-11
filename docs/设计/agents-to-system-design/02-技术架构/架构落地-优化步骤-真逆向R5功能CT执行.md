# 架构落地 · 执行文档 — 真逆向 R5 通用功能 CT（零幻觉注册）

**登记日**：2026-10-28  
**状态**：**已落地**（2026-10-28 · 生成器+G_DOC 闸+测+叶 CT）  
**关联设计**：[`真逆向R5功能CT透视.md`](./架构落地-优化步骤-真逆向R5功能CT透视.md)（调研与形态）  
**模版真源**：[`../03-机读契约/capability.ct.schema.json`](../03-机读契约/capability.ct.schema.json)（`arw.capability.ct.v1` / **1.2.0**）  
**注释绝对规范**：[`../03-机读契约/capability.ct.ANNOTATION.md`](../03-机读契约/capability.ct.ANNOTATION.md)  
**金样实例**：[`../03-机读契约/capability.ct.example.bd_operator.json`](../03-机读契约/capability.ct.example.bd_operator.json)

**一句话**：在**不改变**现行 R0→R5 步步流与相位的前提下，于 R5 功能包内强制产出过闸的 `capability.ct.json`，使人/AI 全量透视单能力；**全访问中文注释为人机双读绝对门禁**；AI 注册只消费 **Fact + 机械派生的 projection**，中间禁止自由编写。

---

## 0. 时间路径审视（相对现行流程 · 可实现裁定）

### 0.1 现行时间轴（已落地事实）

```text
R0 取证 → R1 证据/黄金 → R2 人确 → R3 金样条数闸
  → R4 能力草稿（叶路径+注册文档）
  → R5 独立可执行包（MVC+sql+init+local_db/http；POST …/r5）
  → needs_human + awaiting_r6… （AI 对接属 R6）
```

材料支撑（已核实）：黄金 `raw`+`fieldKeys`、FormId、叶 `R5/代码包` 入口与多端口、`register.json`、可选 `business_flow`（预核/叶证据，**非**本切片强制填满 chains）。

### 0.2 本执行切片插入点

| 时刻 | 动作 | 是否改相位 |
|------|------|------------|
| `write_mvc_code_package` 之后 | **机械生成** `capability.ct.json` + 更新 `register.json.ct` | 否 |
| `run_package_init` / local_db 核验之后 | **CT 一致性闸**（§4）；失败 → `r5_blocked` | 否（仍 `r5_*`） |
| R5 过关 | CT `status=package_ready` 且 `integrity.ok=true` | 否；仍 `needs_human` |
| R6（另立） | 只读 CT → 挂 MCP/对话；禁止手写第二工具描述 | 不在本切片 |

### 0.3 路径裁定

| 问题 | 结论 |
|------|------|
| 现有材料能否撑起通用 CT？ | **能**（单能力 Fact 全可机填） |
| 是否阻塞现行逆向？ | **不阻塞**；只加生成+闸 |
| 复杂链路何时填？ | `chains`/`dataflow` **键必在、值可 `[]`**；有跨叶/业务流证据后再填 |
| 可否现在执行落码？ | **可**（本文达最佳态后，等你确认关键字再动码） |

**总裁定：时间路径可实现 · 与 R5 功能包切片合缝。**

---

## 1. 目标与非目标（落地边界 · 加硬）

### 1.1 必须交付（本切片）

1. 生成器写出合法 `capability.ct.json`（过 schema 1.1.0）。  
2. Fact 字段**仅**来自 R1–R5 磁盘/决议，禁止 LLM 填 Fact。  
3. `invoke_contract.*_projection` **仅**由主功能点 `inputs`/`description` 机械投影。  
4. 一致性闸全绿才允许 `r5_code_verified`。  
5. `register.json` 含 `"ct": "capability.ct.json"`。  
6. `dataflow: []`、`chains: []` 在无跨能力证据时合法占位。  
7. Hint（routing / suggested_chains 文案）带 `layer=hint` 语义（见 §2）；**不得**作为工具入参真源。  
8. **【绝对】全访问注释**：符合 [`capability.ct.ANNOTATION.md`](../03-机读契约/capability.ct.ANNOTATION.md)；实例必有 `doc`；字段必有 `business_meaning`；功能点/API 说明达最小字数；**以后每次逆向产物同此规范**，否则 `G_DOC` 失败不得过关。

### 1.2 明确不做（越界即停）

| 禁止 | 原因 |
|------|------|
| R5 挂平台 MCP / 对话通道 | 属 R6 |
| 模型手写 CT 或手写第二份 tool schema | 幻觉源 |
| 把 `suggested_chains` 当可执行编排 | 仅 Hint；可执行看 `chains` |
| 缺 evidence 仍填假 composable / 假 join | 禁假绿 |
| 改 R3 条数闸 / 新增相位名 | 稳定成本 |
| 在 CT 内存放 Cookie/密码明文 | 安全红线 |

### 1.3 稳健性等级

- **L0 结构合法**：jsonschema 通过。  
- **L1 证据一致**：入口文件存在、field 覆盖、api 被引用、投影哈希一致。  
- **L2 可注册**：`integrity.ok=true` 且 `status=package_ready` → 才允许给 AI。  

本切片 DoD = **L0+L1+L2 对单叶**；跨叶 L2-chain 另立。

---

## 2. 分层模型（反幻觉内核）

| 层 | 英文 | 谁可写 | AI 注册是否强制消费 |
|----|------|--------|---------------------|
| **Fact** | fact | 仅生成器/人确回写 | **是**（工具名、schema、入口、字段、错误） |
| **Projection** | projection | 仅从 Fact 派生 | **是**（MCP/OpenAI/Anthropic 三选一或全挂） |
| **Hint** | hint | 生成器模板句 / 可选规则 | **否**（只辅助路由；不可当调用合同） |
| **Integrity** | integrity | 闸门程序写入 | **是**（`ok!=true` 拒注册） |

**纪律**：同一语义只允许一个 Fact 真源；projection 与 Fact 冲突 → 闸失败，不「以模型为准」。

---

## 3. 通用模版机制（schema 1.2.0 边界）

在 v1.1 顶层上**再强制**（键永在）：

| 键 | 作用 | 空值策略 |
|----|------|----------|
| `doc` | 人机阅读地图（how_to_read / layer_legend / section_index） | **不可省** |
| `provenance` | `generated_from[]`、`content_hash`、`generator`、`inputs_digest` | 不可空对象 |
| `dataflow` | 字段级绑定 `{from,to}` | 可 `[]` |
| `chains` | 结构化多步（capability/feature + bindings） | 可 `[]` |
| `integrity` | `{ok, checks[], checked_at}` | 生成后由闸填写 |

**Schema 侧绝对要求**：每一个 `properties` 叶子必须有中文 `title` + `description`（人/机读模版本身）。

保留并约束：

- `composition.suggested_chains` → **Hint 槽**（steps 可为散文 id；不进 projection）。  
- `composition.composable_with` → 无证据则必须 `[]`；有 join_fields 时 fields ⊆ `field_dictionary`.  
- `exports_for_ai` → Hint；`negative_examples` 建议从 `do_not_use_when` 派生。  
- `additionalProperties: false` 全局锁死。

扩展点（不改核）：

- 新 API：只追加 `apis[]` + `feature_points.api_refs`。  
- 新模式：只追加 `runtime.modes` + 对应 api。  
- 新链路：只追加 `chains[]` / `dataflow[]`，不改单能力 Fact。

---

## 4. 一致性闸（L1 · 落码必实现清单）

实现位置建议：`r5_code_package.validate_capability_ct(code_dir, ct) -> integrity`；由 `run_r5` 调用。

| 检查 ID | 规则 | 失败码 |
|---------|------|--------|
| `G_SCHEMA` | Draft 2020-12 校验 schema 1.1.0 | `ct_schema_invalid` |
| `G_TREE` | `feature_points.entry.target` 相对代码包存在 | `ct_entry_missing` |
| `G_FIELDS` | 每个决议 `field_keys` ∈ `field_dictionary.key` | `ct_field_uncovered` |
| `G_API_REF` | 每个 `api_refs` ∈ `apis.api_id`；每个 api 至少被引用一次（允许 init/sql 例外表） | `ct_api_orphan` |
| `G_PROJ_NAME` | 三家 projection.name 相同且非空 | `ct_projection_name_mismatch` |
| `G_PROJ_INPUT` | mcp.inputSchema ≡ openai.parameters ≡ anthropic.input_schema ≡ 主 feature `inputs`（规范 JSON） | `ct_projection_drift` |
| `G_EXAMPLES` | feature 示例行字段 ⊆ field_dictionary；数值来自黄金则记 provenance | `ct_example_ungrounded` |
| `G_REGISTER` | `register.json.ct == "capability.ct.json"` 且文件存在 | `ct_register_pointer` |
| `G_HASH` | `provenance.content_hash` 与规范化 CT（除 integrity）一致 | `ct_hash_mismatch` |
| `G_DOC` | 见 ANNOTATION.md：`doc` 齐全；field.`business_meaning`≥8；feature.`description`≥20；api.`notes`≥8；`section_index` 覆盖主键 | `ct_doc_*` |

任一失败：`integrity.ok=false` · phase=`r5_blocked` · blockers 含上表码 · **禁** `package_ready`。

---

## 4.1 兜底审核结论（2026-10-28）

| # | 审核项 | 结果 |
|---|--------|------|
| 1 | 与现行 R0–R5 时间路径合缝、不改相位 | **通过** |
| 2 | 单能力 AI 全方位支配所需 Fact/投影齐备 | **通过** |
| 3 | 反幻觉：Fact 机填 / Projection 派生 / Hint 隔离 | **通过** |
| 4 | 扩展：`dataflow`/`chains` 空数组合法；新 API 只追加 | **通过** |
| 5 | **全访问注释人机双读**（schema 注解 + 实例 `doc` + G_DOC） | **通过（1.2.0 已写入绝对门禁）** |
| 6 | 每次逆向强制符合注释规范 | **通过（生成器+G_DOC；缺注释不过关）** |
| 7 | 本轮未提前写 R6 / 未假绿 | **通过** |

**兜底裁定**：落地方案稳健可执行；注释绝对门禁已立；确认后按 §6 落码。

---

## 5. 生成数据源映射（禁止空想）

| CT 块 | 只读来源 |
|-------|----------|
| ownership | 叶路径 / R4 draft / 注册文档 |
| taxonomy.business_verb | map_nodes.verb / draft |
| source_system.form_id / endpoints | adjudication + `runtime_config.EQ_PATHS` |
| field_dictionary | 决议 field_keys + 黄金 example raw + 环境变量 reserved 键 |
| feature_points | 固定模板：init / lookup(run) / self_check（本 Form 查询类）；其他 kind 另扩 |
| apis | 包内真实模块：run / local_db / http_session / fixture / sql |
| errors | 与 `execute_bill_query` / init 错误码表同步（代码常量表） |
| evidence_refs | `../R1/` `../R3/` `../R4/` `./register.json` |
| chains / dataflow | 默认 `[]`；若叶证据存在已核 `business_flow` 且含可解析边，**仅复制已核边**（本切片可不实现解析，但禁止臆造边） |
| projections | 主 feature=`fp.lookup` 的 name/description/inputs |

---

## 6. 落码顺序（确认后执行）

1. Schema **1.2.0**（含 `doc` + 全属性 title/description）+ ANNOTATION.md + 示例校验绿（文档态已完成；落码引用之）。  
2. `write_capability_ct(...)` + `validate_capability_ct(...)`（含 **G_DOC**）+ `canonical_json_hash`。  
3. `write_mvc_code_package` 末尾写 CT（自动填注释字段）；`register.json` 加 `ct`。  
4. `run_r5`：生成后跑闸；失败 blocked；成功把 integrity 写回 CT。  
5. 单测：schema 例 · 生成过闸 · 改 projection 必红 · **删 business_meaning / 删 doc 必红**。  
6. 重跑业务员列表叶；全量 R5 回归。  
7. 回写 Job 增强 §4 / 平台线一句。

**禁止**：跳过闸直接改叶 JSON 冒充 package_ready。

---

## 7. AI 交付合同（R5 产出 → R6 消费）

```text
给 AI 的最小可靠包 =
  capability.ct.json   （integrity.ok==true）
  + 代码包可执行入口（index:run）
```

注册算法（R6 伪代码，本切片不实现）：

1. 读 CT；若 `integrity.ok!=true` → **拒注册**。  
2. 工具定义 := `invoke_contract.mcp_projection`（或 openai/anthropic 按通道）。  
3. 路由辅助可读 `exports_for_ai`（Hint），**不可**用 Hint 改 inputSchema。  
4. 编排若需要多步 → 只读 `chains`/`dataflow`；为空则只允许单工具调用。

---

## 8. 扩展性设计（保持稳健）

| 扩展 | 做法 | 不碰 |
|------|------|------|
| 新 Form 查询叶 | 同生成器换 ownership/fields/黄金 | 不改 schema 核 |
| 新副作用能力 | 新 feature + risk_class 升档 + 闸加强 | 不复用 lookup 投影偷懒 |
| 跨叶链路 | 填 `chains`/`dataflow`；引用他叶 `capability_id` | 不把链路写进 description 散文 |
| 新模型厂商投影 | `invoke_contract` 加键须改 schema 小版本 | 禁止无 schema 私加 |
| 业务流预核 | 仅当 verify 绿才映射入 chains | 草稿流不进 Fact |

版本策略：`schema` 常量 `arw.capability.ct.v1`；破坏性变更升 v2；本执行内只升 `schema_version` 补丁/小版本（1.1.0）。

---

## 9. DoD（执行验收）

1. schema **1.2.0** + 示例 jsonschema **绿**；ANNOTATION.md 生效。  
2. `POST …/r5` 成功叶含 `capability.ct.json` 且 `integrity.ok=true`（含 G_DOC）。  
3. 篡改 projection / 删入口 / **抽空注释** → 必 `r5_blocked`。  
4. `chains`/`dataflow` 可为空数组过闸。  
5. 旧 R5 单测 + CT 新测全绿；业务员列表叶 CT 与黄金一致。  
6. **每一次**后续逆向叶 CT 必须过 G_DOC。  
7. 文档：Job 增强 / 平台线指向本文；R6 未提前实施。

---

## 10. 风险与缓释

| 风险 | 缓释 |
|------|------|
| 描述与代码漂移 | 投影只派生 + G_PROJ_INPUT |
| 空 chains 被当成「无扩展性」 | 文档与 schema 注明「空=合法占位」 |
| 人改 CT 破hash | 重跑 R5 再生；手改不承认 |
| 业务流误吸入 | 本切片默认不解析；有则只复制已核边 |

---

## 11. 推演（执行文档自审 · ≥2 轮）

### 轮 1 · 单叶业务员列表

材料齐 → 生成包 → 生成 CT → 闸 → local_db 绿 → awaiting_r6。  
**期望**：AI 可得完整 Fact+projection；无幻觉手写。**通过**。

### 轮 2 · 缺黄金字段 / 改投影

缺 field → G_FIELDS 红；改 mcp.inputSchema → G_PROJ_INPUT 红。  
**期望**：不得 verified。**通过**。

### 轮 3 · 时间路径

不新增相位、不改 R3、不进 R6；只加 R5 产物与闸。  
**期望**：与独立功能包切片兼容。**通过**。

**自审结论**：执行文档达到可落码最佳态；停机待确认。

---

## 12. 变更记录

| 日期 | 动作 |
|------|------|
| 2026-10-28 | 执行文档首版：路径审视 + Fact/Hint/Projection + L1 闸 + 扩展边界 |
| 2026-10-28 | schema/示例升 1.1.0（provenance/dataflow/chains/integrity）与本文对齐 |
| 2026-10-28 | **兜底审核**：升 1.2.0 + ANNOTATION 绝对门禁 + G_DOC；人机全访问注释 |
| 2026-10-28 | **整体落地**：capability_ct.py + write_mvc/run_r5 接线 + 单测 + 叶重跑 |
