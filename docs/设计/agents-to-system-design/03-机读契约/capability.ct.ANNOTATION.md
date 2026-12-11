# Capability CT 注释绝对规范（人机双读）

**效力**：绝对门禁。凡 R5 产出的 `capability.ct.json` **必须**符合本文；不符合 → `r5_blocked`（检查码 `G_DOC`），禁止 `package_ready`，禁止交付 AI 注册。  
**真源配套**：[`capability.ct.schema.json`](./capability.ct.schema.json)（≥1.2.0）· 执行文档 [`真逆向R5功能CT执行.md`](../02-技术架构/架构落地-优化步骤-真逆向R5功能CT执行.md)

---

## 1. 为什么 JSON 里也要「注释」

标准 JSON **禁止** `//` 注释。本规范用机读字段承载注释，达到与源码中文注释同等的「全访问」可读性：

| 载体 | 给谁看 | 要求 |
|------|--------|------|
| Schema 每个属性的 `title` + `description` | 人 / IDE / 校验器 | 中文；写清：是什么 · 业务含义 · 谁写 · 谁读 |
| 实例顶层 `doc` | 人 / AI 开卷 | 阅读地图 + 分层图例 + 章节索引 |
| 实例各块内嵌说明字段 | 人 / AI 调度 | `description` / `notes` / `business_meaning` / `when` / `recovery` 等不得空壳 |
| 可选 `capability.ct.md` | 只给人 | **由 CT 生成**，禁止手写第二真相 |

---

## 2. 绝对要求（每次逆向必须）

1. **Schema 全覆盖**：`capability.ct.schema.json` 每一个 `properties` 叶子键必须有非空 `title` 与 `description`（中文为主，可夹枚举英文码）。  
2. **实例必有 `doc`**：含 `how_to_read`、`layer_legend`、`section_index`（≥ 覆盖全部顶层业务键）。  
3. **字段字典**：每条 `field_dictionary[]` 必须有非空 `label` 与 `business_meaning`（≥8 字中文）。  
4. **功能点**：每条 `feature_points[]` 的 `description` ≥20 字；写明何时调用、副作用。  
5. **API**：每条 `apis[]` 的 `notes` ≥8 字；`errors[].when` 非空。  
6. **投影**：三家 projection 的 `description` 必须与主功能点语义一致（由生成器派生，禁止手改后不过闸）。  
7. **分层标注**：Hint 块必须 `layer: "hint"`；Fact 不得冒充 Hint。  
8. **以后每次逆向**：生成器自动写入上述注释字段；人工删空 → `G_DOC` 失败。

---

## 3. `doc` 对象合同（实例）

```json
{
  "doc": {
    "schema_ref": "arw.capability.ct.v1",
    "schema_version": "1.2.0",
    "how_to_read": "先读 ownership/summary → feature_points → invoke_contract；Hint 仅辅助路由。",
    "layer_legend": {
      "fact": "证据/代码机填；AI 调用必信",
      "projection": "由 Fact 派生的 MCP/OpenAI/Anthropic 工具合同",
      "hint": "路由暗示；不得改 inputSchema",
      "integrity": "闸门结果；ok!=true 拒注册"
    },
    "section_index": [
      { "key": "ownership", "title": "归属", "layer": "fact" },
      { "key": "feature_points", "title": "功能点与入口", "layer": "fact" },
      { "key": "apis", "title": "API 入出参", "layer": "fact" },
      { "key": "field_dictionary", "title": "字段字典", "layer": "fact" },
      { "key": "invoke_contract", "title": "AI 调用投影", "layer": "projection" },
      { "key": "exports_for_ai", "title": "路由暗示", "layer": "hint" },
      { "key": "chains", "title": "结构化链路", "layer": "fact" },
      { "key": "integrity", "title": "过闸证明", "layer": "integrity" }
    ]
  }
}
```

---

## 4. 闸门 `G_DOC`（落码必实现）

| 检查 | 失败 |
|------|------|
| 缺 `doc` / `how_to_read` / `layer_legend` / `section_index` | `ct_doc_missing` |
| `section_index` 未覆盖强制顶层键 | `ct_doc_index_incomplete` |
| 任一条 field 缺 `business_meaning` 或过短 | `ct_doc_field_undocumented` |
| feature `description` 过短 | `ct_doc_feature_undocumented` |
| api `notes` 过短 | `ct_doc_api_undocumented` |

---

## 5. 与编码绝对门禁对齐

本规范对齐仓库「中文注释门禁」精神：读 CT 像读业务流程，不依赖口头传说。  
差异：CT 用 **JSON 字段**承载注释，而非 Python `#` 注释。
