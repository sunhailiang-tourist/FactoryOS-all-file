# 架构落地 · 优化步骤 — 业务流 A 方案（描述输入 + AI 建议映射 + 确定性核查）

**登记日**：2026-10-22  
**状态**：**已确认并落地 · 先启发式**（2026-10-22）· 节点编辑=业务意图+仅「保存」；**不自动匹配**；点「核查确认」再启发式匹配本叶 ops + 确定性核查；LLM 另刀  
**产品选型**：方案 **A**（先启发式）  
**关联真源**  
- [`架构落地-优化步骤-预核业务流呈现与核查.md`](./架构落地-优化步骤-预核业务流呈现与核查.md)（`arw.business_flow.v1` · 核查零 LLM 拍板 · 注入门禁）  
- [`架构落地-优化步骤-业务流详情区体验整改.md`](./架构落地-优化步骤-业务流详情区体验整改.md)（前序 UX；本单升级交互语义）  
- 实现锚点：`MapDetailWizard.tsx` · `adapters/function_profile/business_flow.py` · `service.put/ensure/verify_business_flow*` · `promote_standby` / R1  

---

## 0. 一句话目标

> 用户**一眼看到本功能线性业务步骤**；点「+」用**业务话描述**该步应有什么；**AI 只建议**映射到本叶 FormOperation；人确认后走**确定性核查**；通过的流才可注入待命/真逆向。  
> **AI 不得单独把流标成 verified。**

---

## 1. 意图对齐（锁死）

| 要 | 不要 |
|----|------|
| 业务流程图感（线性主链 + 可读中文步骤名） | 死框「填 FormOperation Id」 |
| 「+」→ **可编辑输入框**写业务描述 | 「+」插入不可编辑占位卡片 |
| AI 理解描述 → **建议**候选操作/关键词 | AI 直接改 `verify.last_result` / 直接绿灯 |
| 核查仍对照本叶元数据证据 | 用模型「感觉对不对」当闸 |
| 注入契约不变（verified+full 快照） | 换 schema / 改 R1 消费协议 |

**分层（与已估成本一致）**

| 层 | 内容 | 本单是否做 |
|----|------|------------|
| **L1** | 输入框 + 线性流程观感 + 持久化 `user_description` | ✅ |
| **L2** | `suggest` API：描述 → 仅本叶 ops 内候选；人点选 | ✅ |
| **L3** | 核查增强：人节点可按描述/关键词/选中 Id 对齐 ops（仍零 LLM） | ✅ |
| 注入 I1/I2 | 待命包 / R1 | ❌ **不动**（字段加法对消费者透明） |

---

## 2. 现状问题（证据）

1. **交互错位**：`insertAfter` 写入 `title: "新节点（填 FormOperation Id）"`，UI 无 `TextField`，用户无法写业务意图。  
2. **呈现错位**：竖条技术节点（Edit/Save…）+ 技术副标题，不像「功能执行业务流」。  
3. **语义错位**：文案强调「不调用 AI」，与方案 A「AI 辅助映射」冲突——须改成「AI 只建议，核查仍对照证据」。  
4. **契约仍正确**：`is_injectable` / 待命快照 / R1 落盘路径已存在；A **不要求**重做注入。

---

## 3. 目标交互（确认后的产品形态）

```
业务流（本功能怎么走）
  状态：已核查 | 草稿 | 已人工编辑 …（只读芯片）

  [+]
  ┌─────────────────────────────┐
  │ 保存                         │  ← 系统节点：主标题中文；次行小字 op:Save（可折叠）
  └─────────────────────────────┘
        ↓
  [+]
  ┌─────────────────────────────┐
  │ [输入框：描述这一步业务…]     │  ← 人工节点：默认可编辑
  │ 建议：提交(Submit)  置信高   │  ← L2 返回后展示；人点「采用」才写入映射
  │ 已映射：Submit · 待核查      │
  └─────────────────────────────┘
        ↓
  [+]
  …

  [核查确认]  [从元数据重新生成]
```

**「+」行为（L1）**

1. 在该位置插入 `origin=human` 节点。  
2. **立即展示输入框**（autofocus），placeholder：`用一句话说这一步：例如「提交前校验客户信用」`。  
3. 不要求用户懂 FormOperation Id。  
4. 失焦或点「采用建议」后 `PUT /flow` 保存；`status → human_edited`，清空 verified。

**系统节点**

- 主标题：中文步骤名（已有 `OP_TITLE_ZH` / 元数据 Name）。  
- 默认**不**用大块展示 Id；技术 Id 作次要信息。  
- 系统节点标题只读；不开放改 Id（防破坏证据链）。若要纠错：删边/插人节点或「重新生成」。

---

## 4. 数据契约（加法 · 不破坏 v1）

**保持** `schema: "arw.business_flow.v1"`。  
节点**可选**增补（旧数据无字段 = 合法）：

```json
{
  "id": "op:Human1739",
  "title": "提交前校验客户信用",
  "description": "human",
  "origin": "human",
  "user_description": "提交前校验客户信用",
  "mapped_op_id": "Submit",
  "ai_suggestion": {
    "candidates": [
      {"op_id": "Submit", "op_name": "submit", "score": 0.86, "reason": "描述含提交/校验语境，对齐 Submit"}
    ],
    "engine": "llm_suggest_v1|heuristic_v1",
    "model": "可选",
    "suggested_at": "ISO-8601"
  },
  "evidence_refs": []
}
```

| 字段 | 谁写 | 核查怎么用 |
|------|------|------------|
| `user_description` | 人 | 关键词/同义对齐 ops；展示主文案 |
| `mapped_op_id` | 人点选 AI 建议或手选 | **优先**作为对齐键；写入后 `id` 可规范为 `op:{mapped_op_id}`（见 §6） |
| `ai_suggestion` | suggest API | **核查忽略**（仅 UX/审计） |
| `evidence_refs` | 核查成功时回写 | 与今日相同：`xml:FormOperation:…` |

**边**：人插节点后，前端可在相邻系统节点间补 `kind=sequence` 的 **draft 边**（`origin=human`，`evidence_refs` 空）→ 核查时若两端已对齐 ops 且落在惯序对上，引擎可补 `rule:bill_lifecycle:…`；否则 fail 并提示「边无证据」。  
**更稳默认（本单采纳）**：人插节点**先不自动造边**；核查通过且 `mapped_op_id` 落在惯序对时，由**确定性构图补丁**尝试补边；补不上则保持节点在主链旁，UI 用「·」而非假 ↓。避免 AI/人随手连假序。

---

## 5. API 设计

### 5.1 已有（沿用）

| 方法 | 路径 | 用途 |
|------|------|------|
| PUT | `/nodes/{id}/flow` | 保存人编辑（含 `user_description`） |
| POST | `/nodes/{id}/flow/ensure` | 从元数据重生（覆盖人工，已有确认框） |
| POST | `/nodes/{id}/flow/verify` | 确定性核查 |

### 5.2 新增（L2）

`POST /api/v1/projects/{project_id}/nodes/{node_id}/flow/suggest`

**请求**

```json
{
  "user_description": "提交前校验客户信用",
  "insert_after_node_id": "op:Save"
}
```

**响应**

```json
{
  "code": "ARW_OK",
  "data": {
    "candidates": [
      {"op_id": "Submit", "op_name": "submit", "score": 0.86, "reason": "…"}
    ],
    "engine": "llm_suggest_v1",
    "ops_universe_size": 6
  }
}
```

**硬约束（门禁）**

1. 候选 **只能**来自该叶当前 `profile.ops`（suggest 前若 ops 过旧，可先与 ensure 相同策略单叶重拉，但不改 flow 除非人点重生）。  
2. 禁止返回不在 ops 内的 Id。  
3. 禁止写 `business_flow.status=verified`。  
4. 无 LLM 配置时：**降级** `heuristic_v1`（中文关键词表：保存/提交/审核/删除/编辑… ↔ Save/Submit/…），不得报 500 阻断编辑。  
5. LLM 超时/失败 → 同降级；`engine` 标明来源。

**LLM 调用边界**

- 仅 suggest；system 提示写死：输出 JSON 候选，Id ⊆ 给定列表。  
- 密钥：`ARW_FLOW_SUGGEST_API_KEY` + `ARW_FLOW_SUGGEST_BASE_URL`（或项目既有 secret_store）；未配则启发式。  
- **本切片不新建通用 Agent 框架**；一个小 adapter：`adapters/flow_suggest/`。

---

## 6. 核查增强（L3 · 仍确定性）

对 `origin=human` 节点，对齐优先级：

1. `mapped_op_id` ∈ 本叶 ops  
2. 否则 `id` 去掉 `op:` 后 ∈ ops  
3. 否则 `title` / `user_description` **精确**等于某 op `name` 或规范中文名（保存/提交/审核…）  
4. 否则对 `user_description` 做**关键词命中**（规则表，非 LLM）：含「提交」→ Submit，「审核」→ Audit…；**仅当唯一命中**才自动对齐；多命中 → fail + `human_ambiguous_description`  
5. 对齐成功 → 回写 `evidence_refs=["xml:FormOperation:{id}"]`，可将 `id` 规范为 `op:{id}`、`title` 用中文名（可选）  
6. 仍失败 → `rejected`，reasons 中文可展示  

**绝对禁止**：核查路径调用 LLM。

`is_injectable` **不变**：`schema` + `status==verified` + `coverage==full` + `verify.last_result==pass`。

---

## 7. 注入与真逆向（明确不动）

| 项 | 结论 |
|----|------|
| `promote_standby` | 仍仅 `is_injectable` 时深拷贝 `business_flow` |
| R1 | 仍优先待命快照 → `business_flow.json` |
| 升待命硬闸 | 默认仍不因缺流拦截 |
| 消费者 | 继续读 `nodes[].title` / `id` / `edges`；新字段可忽略 |

**不改**注入方式和权威格式；人节点若已 mapped 且核查通过，对逆向而言就是普通 verified 节点。

---

## 8. 落地步骤（确认后按序）

| 序 | 交付 | 验收 |
|----|------|------|
| **A0** | 本文确认；进度/关联文档链回链 | 状态→已确认 |
| **A1** | 前端：线性流观感；「+」→ TextField；持久化 `user_description`；文案改为 A | 点 + 可输入；刷新不丢 |
| **A2** | PUT 接受新字段；不剥除 `ai_suggestion` | 单测/手工 |
| **A3** | `POST .../flow/suggest` + heuristic；可选 LLM | 候选 ⊆ ops；无 key 不炸 |
| **A4** | 前端：建议列表 +「采用」写 `mapped_op_id` | 采用后可见映射 |
| **A5** | `verify_business_flow` L3 对齐规则 | 描述「提交」唯一 → pass；胡写 → fail |
| **A6** | 回归：旧 Edit/Save 线性流、ensure、无流升待命、injectable | 全绿 |
| **A7** | 更新预核业务流文档 §4/§6 交叉引用「A 方案」 | 文档一致 |

**明确不做（本单）**

- AI 生成整条默认流替代元数据构图  
- AI 核查拍板  
- 改 R2/R4 二次消费  
- 打开 `ARW_STANDBY_REQUIRE_FLOW`  
- 把技术 Id 从系统节点彻底删掉（可弱化展示，证据链保留）

---

## 9. 风险与处置

| 风险 | 处置 |
|------|------|
| 用户以为 AI 通过 = 已核查 | UI 大字区分「建议」vs「核查确认」；未核查黄标 |
| 启发式误映射 | 仅唯一命中才自动；多候选必须人点选 |
| LLM 胡编 Id | 服务端过滤 ∉ ops 的项 |
| 人插节点破坏线性观感 | 不自动造无证据边；有 mapped+惯序再补边 |
| 与「核查零 LLM」文档冲突 | 本文申明：suggest≠verify；改交叉引用 |
| 静默 ensure 覆盖人描述 | 保持：`human_edited` 不自动 ensure（现逻辑已有） |

---

## 10. 三轮推演（合理性）

### 推演 1 · 主路径

元数据抽出 保存→提交→审核 → 用户认为缺「信用校验」→「+」输入描述 → suggest 给出 Submit 或无精确 op → 人采用/改写 → 核查：若能唯一对齐某 op 则 verified 并可注入；若只是业务说明对不上任何 FormOperation → **应 fail**（诚实：金蝶无此操作码，不能装进权威流）。  
**结论**：A 不保证「任意业务散文都能绿灯」——这是正确的；绿灯必须有证据。

### 推演 2 · 与注入兼容

人节点核查通过后与系统节点同构（有 `op:X` + evidence_refs）。待命/R1 不感知 `user_description`。  
**结论**：注入零改合理。

### 推演 3 · 失败与降级

无 API Key、模型超时、描述含糊 → 仍可手选本叶 ops 下拉（A1/A4 附带简易 Select）或只保存描述后点核查吃 fail 原因。  
**结论**：编辑链路不依赖 LLM 可用性。

**总判：方案可控，可确认后落地。**

---

## 11. 实施令（待你回复）

请确认以下一句即可开工：

> **确认 A 方案技术方案，按 A0→A7 落地。**

若要收窄：可只先做 **A1+A2+A5**（无 LLM，仅启发式+输入框），L2 全量 LLM 作第二刀——请在确认句里注明「含 LLM」或「先启发式」。
