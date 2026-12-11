# 架构落地 · 优化步骤 — 真逆向 R5 代码包与 Live 核验

**登记日**：2026-10-27  
**状态**：**已落地**（2026-10-27 · 策略 U：A→B→C 同请求 · 真源=`代码包/` · 禁假绿）  
**上游**：
- [`架构落地-优化步骤-真逆向Job增强.md`](./架构落地-优化步骤-真逆向Job增强.md)（§4 R5）
- [`架构落地-优化步骤-真逆向R4能力草稿界面.md`](./架构落地-优化步骤-真逆向R4能力草稿界面.md)（出口 `awaiting_r5_code_and_live_verify`）
- [`架构落地-优化步骤-真逆向R3黄金闸界面.md`](./架构落地-优化步骤-真逆向R3黄金闸界面.md)（只数条；字段级属 R5）
- [`../00-开工入口/平台落地线-ARW界面化.md`](../00-开工入口/平台落地线-ARW界面化.md)

**一句话**：R4 草稿后，`POST .../jobs/{id}/r5` 一次完成契约桥 → 写入功能叶 `代码包/lookup.py` → 对叶黄金做字段级核验；过则 `r5_code_verified`，仍 `needs_human`（R6 才谈发布）。

---

## 0. 本轮依据（R1～R4 全量测试 · 非抽检）

**命令**（后端-api，2026-10-27 · 9 文件全部用例）：

```text
tests/test_r3_advance_happy.py
tests/test_landed_chain.py
tests/test_projects_v1_hitl.py
tests/test_auto_chain_bind.py
tests/test_capability_evidence_path.py
tests/test_chain_rea_compare.py
tests/test_gold_rows_from_har.py
tests/test_reverse_progress_skip.py
tests/test_integration_live_gold.py
```

| 结果 | 数值 |
|------|------|
| collected | **31** |
| passed | **30** |
| skipped | **1**（`test_live_sql_order_price_matches_gold_at_least_3`：SQL 不可达显式 skip） |
| failed | **0** |

R5 新增：`tests/test_r5_code_live.py`。

**落地后回归**（同上 9 文件 + `test_r5_code_live.py`，2026-10-27）：**33 passed / 1 skipped / 0 failed**（~7m18s）。

---

## 1. 代码逐段：R4 出口 → R5 承接（已实现）

| 点 | 事实 |
|----|------|
| 入口 | `phase=r4_capability_draft`（或 `r5_blocked`/`r5_code_verified` 重跑；或 path + `awaiting_r5…`） |
| API | `POST /api/v1/projects/jobs/{job_id}/r5` → `run_r5_code_and_live_verify` |
| R5-A | `capability.bridge.json` + draft 补 `capability_id` / `code_package`（**不**硬套终局 31 required） |
| R5-B | 真源目录=`{功能}/代码包/`：写 `lookup.py` + README；**不**写 `pool/`；**不**调 `start_coding` |
| R5-C | 读叶 `gold/samples.json`；动态 import `lookup`；声明 `field_keys` 时做字段/合同核验（非只数条）；写 `gold/live_verify.json` |
| 成功态 | `phase=r5_code_verified`；`blockers=["awaiting_r6_publish_or_agent"]`；`status=needs_human` |
| 失败态 | `phase=r5_blocked`；blockers=原因列表；仍 `needs_human` |
| 禁 | `succeeded`；用 `05_order_price_gold` 冒充任意叶；把 R3 `GOLD_SAMPLES_MIN` 顺手改回 3 |

---

## 2. R1→R5 业务链（落地后）

```
… → R3 advance 闸 → R4 草稿（capability.draft + 空代码包）
                 ↓
            POST /jobs/{id}/r5
                 ↓
  A 契约桥 → B 代码包/lookup.py → C 叶黄金字段核验
                 ↓
  过：r5_code_verified + awaiting_r6…（仍 needs_human）
  不过：r5_blocked + 原因（仍 needs_human）
```

| 阶段 | 状态 |
|------|------|
| R1～R4 | 已落地 |
| R5 逆向叶 | **已落地**（本切片） |
| S5 coding / S6 verify（pool + 固定成交价） | **另管线**；本 R5 **不**并轨 |

---

## 3. 修改策略 · 业务推演（≥2 轮 · 确认后落码）

### 3.0 锁定策略（推演前）

| 项 | 裁定 |
|----|------|
| 范围 | R5-A+B+C **同一次** API（非只 UI 预告） |
| 代码真源 | **仅**功能叶 `代码包/`；`pool_mirror=false` |
| 契约 | 草稿子集桥，**不**对 draft 调全量 `start_coding` |
| 黄金 | 沿用 R3 `GOLD_SAMPLES_MIN=2` 条数底；R5 **另加**字段级；不改 R3 闸 |
| 假绿 | 全程禁 `succeeded`；在线 mode 不假称已 ExecuteBillQuery |

### 3.1 推演轮 1 · 销售订单成交价回查（happy）

| 步 | 真实流程节点 | 期望 |
|----|--------------|------|
| 前置 | R2 authoritative + R3 `compare.ok` + samples≥2 → advance | `r4_capability_draft` + path + `awaiting_r5…` |
| 人点 | 抽屉「R5 代码包与字段核验」 | `POST …/r5` |
| A | 写 `capability.bridge.json`；draft 登记 `capability_id` | 可读；非终局 schema 全量 |
| B | `代码包/lookup.py` 可 import；`lookup({"sample":…})` 回 `ok`+`field_keys` | 非 `.gitkeep` |
| C | 样例含声明字段（或 fixture 占位）→ 字段合同对齐 | `live_verify.ok=true` |
| Job | phase=`r5_code_verified`；blocker=`awaiting_r6…`；status=`needs_human` | **不得** succeeded |
| 不破坏 | 重推 R3/advance 仍可；coding/verify 旁路仍独立 | R1–R4 闸不变 |

**轮 1 结论**：与 R4 出口、Job 增强「代码进代码包」、禁假绿 **合缝**；可落地。

### 3.2 推演轮 2 · 缺字段 / 未 R4 / 在线假绿防呆

| 场景 | 真实流程 | 期望 |
|------|----------|------|
| 未 advance 就点 R5 | phase 仍 `r2_adjudicated`、无 path | `ARW_BAD_REQUEST`；不写代码包 |
| samples 缺 `field_keys` 且无 fixture 占位 | A/B 仍可写盘；C 失败 | `r5_blocked` + `field_keys_missing_in_sample[…]`；仍 needs_human |
| `ARW_DISCOVER_MODE=live` 且骨架已过 | 本切片未接金蝶会话 | 追加 `live_execute_bill_query_not_wired` → **不得**标 verified 冒充真查 |
| 用固定 `05_order_price_gold` | — | **禁止**作为本叶验收源（本实现只读叶 evidence） |

**轮 2 结论**：失败可见、入口门禁硬、不与旁路 verify 混金；策略合理。

### 3.3 推演总裁定

两轮均确认：**策略可写入落地文档并整体实施**。不采用「仅 UI 预告」的策略 M。

---

## 4. 产品行为（已落地）

### 入口

`ReverseJobDrawer`：有 `capability_path` 且（`r4_capability_draft` / `awaiting_r5…` / `r5_*`）时展示 R5 区；**不**替代 R4 只读卡。

### 验收口径

| 态 | 可见 |
|----|------|
| 执行中 | 按钮「R5 执行中…」 |
| 未过 | `r5_blocked` + reasons；仍等人操作 |
| 已过 | `r5_code_verified` + `awaiting_r6…`；展示 capability_id / live_verify；**非**已发布 |

---

## 5. 实施清单（落地对照）

| 序 | 动作 | 状态 |
|----|------|------|
| S0 | 确认真源=`代码包/` + A/B/C 同切 + 不改 R3 下限 | ✅ 推演 §3 |
| S1 | `run_r5_code_and_live_verify` + service/controller | ✅ |
| S2 | R5-A 桥 | ✅ `capability.bridge.json` |
| S3 | R5-B 代码包 | ✅ `代码包/lookup.py` |
| S4 | R5-C 字段核验 + 禁 succeeded | ✅ `live_verify.json` |
| S5 | UI + 平台线 / Job 增强 / capabilities README | ✅ |

---

## 6. 验收清单

1. 无 R4 path 调 R5 → 400。  
2. R5 后功能叶出现非 `.gitkeep` 的 `代码包/lookup.py` + bridge。  
3. 字段失败 → `r5_blocked` 原因可读。  
4. 全程无核验不得 `succeeded`（含 verified）。  
5. `tests/test_r5_code_live.py` 纳入回归；现场 SQL live 仍显式 skip（既有例）。

---

## 7. 变更记录

| 日期 | 动作 |
|------|------|
| 2026-10-27 | R1～R4 全量分析；成文不可直接落地 |
| 2026-10-27 | ≥2 轮业务推演确认策略；**整体落地 R5**（API+代码包真源+UI+单测） |

---

## 8. 审核记录

| # | 主张 | 结果 |
|---|------|------|
| 1 | 推演≥2 轮写入文档后落码 | **通过**（§3） |
| 2 | 真源仅 `代码包/`，不 mirror pool | **通过** |
| 3 | 不调 draft→start_coding | **通过** |
| 4 | 不改 R3 GOLD_SAMPLES_MIN | **通过** |
| 5 | verified 仍 needs_human | **通过** |

**审核结论**：骨架 R5 **已落地**；下一优先为 **R5 真 live ExecuteBillQuery** → [`真逆向R5真Live-ExecuteBillQuery.md`](./架构落地-优化步骤-真逆向R5真Live-ExecuteBillQuery.md)；R6 在其后。
