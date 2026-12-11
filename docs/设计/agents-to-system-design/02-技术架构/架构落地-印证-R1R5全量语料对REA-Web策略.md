# 印证报告 · R1–R5 全量语料 × REA-Web 最强策略

**日期**：2026-10-28  
**目的**：用**全量相关源码语料**（非抽检文件）核对 [`架构落地-锁定-REA-Web系统逆向最强策略.md`](./架构落地-锁定-REA-Web系统逆向最强策略.md)，评估可否按 §11 落地。  
**停机**：本报告只出印证与推演；**未改业务码**。

---

## 0. 「全量」定义与范围（可复核）

| 项 | 数据 |
|----|------|
| 语料文件数 | **17**（R1–R5 叶逆向闭包：`reverse_jobs` / `r5_code_package` / `capability_ct` / `capability_units` / `unit_evidence` / `unit_adapters/*` / `adapters/rea/*` / `business_flow` / `function_profile` / `service.py`） |
| 总行数 | **10164** |
| 方法 | 每文件 **全文** AST 抽取 defs + 正则扫 phase / reasons / rea CLI / 金蝶特征；`reasons.append` **逐行枚举**；主函数 **精确行跨度** |
| 机器产物 | `/tmp/r1r5_full_extract.json`（65KB） |
| 回归 | 核心 **90 passed**；聚焦 **41 passed**（同日前测） |

**诚实边界**：全量 = 上述闭包**文件零遗漏、符号/闸点零抽检**；不等于对 10164 行做自然语言逐句朗读。控制流闸点与对外 CLI 调用已穷尽枚举。

---

## 1. 相位与闸门（语料事实）

### 1.1 `payload["phase"]` 实际赋值集合

`queued` · `r1_evidence_skeleton` · `r2_adjudicated` · `r3_gold_blocked` · `r4_capability_draft` · `r5_blocked` · `r5_code_verified` · `strategy_not_ready`

### 1.2 主函数行跨度（全覆盖关键路径）

| 函数 | 行跨 | 行数 |
|------|------|------|
| `run_leaf_reverse_pipeline` | 391–891 | 501 |
| `adjudicate_reverse_job` | 1147–1240 | 94 |
| `advance_reverse_job` | 1243–1487 | 245 |
| `run_r5_code_and_live_verify` | 1505–1964 | 460 |
| `_select_reverse_flow` | 357–381 | 25 |
| `create_and_run_leaf_reverse` | 929–1035 | 107 |

### 1.3 硬规则（代码证实）

| 规则 | 证据 |
|------|------|
| `GOLD_SAMPLES_MIN = 2` | `reverse_jobs` 常量 |
| `units_not_all_verified` 硬闸 | L1890 `reasons.append`；`hard_gate=True` |
| `assert status != succeeded` | `assert_not_succeeded=True` |
| 旧软闸 `units_blocked:` | **已不存在**（`soft_legacy=False`） |
| R5 入口 | `r4_capability_draft` / `r5_*` retry / `awaiting_r5_*` blocker |
| R2 blocker | `awaiting_gold_verify_r3` |
| R4 blocker | `awaiting_r5_code_and_live_verify` |
| R5 成功 blocker | `awaiting_r6_publish_or_agent` |

### 1.4 R1 `reasons.append` 穷尽标签（节选完整枚举见 extract）

`missing_standby_package` · flow_mode · `structure_adapter_*` · `rea_capture_failed` · `chain_evidence_unbound` · compare 失败 · `rea_cli_absent` · `gold_suite_lt_min` / `lt_3` · `gold_verify_not_run` …

### 1.5 R5 `reasons` 穷尽类

`gold_samples<` · `field_keys_unresolved` · `aligned_gold<` · `ct_integrity_failed` · `ct_file_missing` · `package_tree_incomplete` · init 失败 · `biz_seed<` · live CDP/EQ · lookup 失败 · `skeleton_mode_forbidden` · `output_field_keys_mismatch` · **`units_not_all_verified`**

### 1.6 REA 实调（闭包内穷尽）

仅：`inspect-web-network-capture` · `capture-browser-scenario`（另有 `--help`/`--version` 探测）。  
**与锁定文档「2/46」一致。**

### 1.7 金蝶耦合密度

闭包内金蝶特征行合计 **59**（`capture_scenario.py` 独占 **28**，含 ExecuteBillQuery/FormManager 等）。  
**与「主路径应零耦合、训练可插件化」的落地主张一致且必要。**

### 1.8 Units / 证据模式

- `unit_evidence`：`noop`（标题含「空操作」）· `local_replay` · `lookup_shell`；bindings JSON  
- `form_operation`：`noop` / `local_replay` / `http_session`；未知 mode → blocked  

---

## 2. 对锁定文档逐条印证

| 文档主张 | 语料结论 |
|----------|----------|
| §8 R1–R5 相位表 | **通过**（赋值集 ⊇ 文档表；另有 `queued`/`strategy_not_ready`） |
| REA 仅 2 CLI | **通过** |
| R5 硬闸全 unit_verified | **通过**（L1890） |
| 禁 succeeded | **通过** |
| §11 插入点在 capture 后 / bind 前 | **部分精确**：现序为 `capture_form_scenario` → `ensure_chain_pack` → … → **文末** `expand`+`bind_units_evidence`（L819+）。加固应写清：编排宜在 **pack/confirm 之后、expand/bind 之前或包入 bind 输入**，避免打乱金蝶 EQ 黄金路径 |
| 不改 R2–R5/CT/硬闸 | **通过**（推演仍成立） |
| 46 项一次全开 | 代码无对应开关；§11 分级 **必要**（否则与 R1 501 行路径时长/脆度冲突） |
| AgentEnv L5 | 本机 6.8.0 有 CLI；**ARW 零调用** — 文档「采后层」正确 |

**文档缺陷（本轮发现 → 须改文档）**：§11.1 插入点表述略笼统，未钉死与 `ensure_chain_pack` / `expand` 的先后；应改为下文 §4 修订句。

---

## 3. 三轮推演（仅基于 §1–§2 数据）

### 轮 1 · 正确性  
锁定 46 火力与现网 2 调用缺口真实；硬闸与「机器产 binding」方向一致 → **方案方向正确**。

### 轮 2 · 主线安全  
R5 460 行闸点密集；改硬闸/CT 会扩大回归面。旁路 `web_orchestrate` + 默认 off → **可保 90/41 批**。插入点修正后 **可落地**。

### 轮 3 · 泛化  
59 处金蝶特征集中在 capture → 迁插件是落地硬条件；否则「任意 URL」口号与代码矛盾 → **§11.3/S4 必须执行**。

**总判**：文档在修订插入点后，**可靠度足够支持确认后按 S0–S4 实施**；未修订前不宜直接开写。

---

## 4. 对锁定文档的必要修订（本轮落地前）

1. **插入点钉死**：`web_rea_orchestrate` 默认挂在 R1「HAR/黄金路径完成之后、`expand_capability_units`/`bind_units_evidence` 之前」；产出写入 `unit_bindings.json` 供既有 bind 消费。  
2. **双轨**：`capture_form_scenario` 保留为 `vendor=kingdee` 可选轨，直到 S4 迁出。  
3. **默认 off**：无开关时二进制行为 = 现网（印证用 41/90 批）。

（已同步写入锁定文档 §11.1 修订块。）

---

## 5. 评价（印证后）

| 项 | 结论 |
|----|------|
| 文档可靠度 | **高**（与全量语料闸点一致）；插入点需钉死（已发现并改） |
| 落地风险 | 中（编排时长/选择器）；分级+fallback 已写 |
| Web×REA 水准 | 工具开满；产品未接（2/46）— 印证未改此判断 |

**停机**：待你确认「按修订后 §11 + S0 开始」后再改码。
