# 架构落地 · 优化步骤 — 真逆向 R5 真 Live · ExecuteBillQuery

**登记日**：2026-10-27  
**状态**：**已落地**（2026-10-27 · 策略锁死后整体实施 · MVC 代码包 + EQ 可注入端口 + 黄金 raw 对齐）  
**别名**：口语「R5 真 live」= 本文件；骨架合同模式 = `live_verify.mode=offline_contract`（仍相位 `r5_code_verified`，文案区分）。  
**上游真源**：
- [`架构落地-优化步骤-真逆向Job增强.md`](./架构落地-优化步骤-真逆向Job增强.md)
- [`架构落地-优化步骤-真逆向R5代码与Live核验.md`](./架构落地-优化步骤-真逆向R5代码与Live核验.md)（骨架切片；本文件为其「另扩」）
- [`../00-开工入口/终局路径-逆向可隆到AI可调用.md`](../00-开工入口/终局路径-逆向可隆到AI可调用.md)（P3）
- [`../00-开工入口/平台落地线-ARW界面化.md`](../00-开工入口/平台落地线-ARW界面化.md)

**一句话**：同一 `POST …/r5` 生成功能叶 `R5/代码包/` **Python MVC 模块**，经可注入 EQ 端口做黄金对齐；`ARW_DISCOVER_MODE=live` 时走 CDP `ExecuteBillQuery`；过关相位仍 `r5_code_verified` + `needs_human`，禁 `succeeded`。

---

## 0. 依据链（实施前已核 · 非抽检）

### 0.1 样本叶磁盘（业务员列表）

| 证据 | 值 |
|------|-----|
| FormId | `BD_OPERATOR` |
| R2 `field_keys` | `[]` |
| R1 gold | 4 条 `{raw, fieldKeys:"FNumber,FName"}` |
| 旧骨架 R5 | `mode=r5_code_package_skeleton` + note 写明 EQ not wired |

### 0.2 回归（实施后 · 实测）

命令：原 R1～R5 10 文件 + `tests/test_r5_live_execute_bill_query.py`。  

| 结果 | 数值 |
|------|------|
| collected | **36** |
| passed | **35** |
| skipped | **1**（SQL live 不可达） |
| failed | **0** |
| 耗时 | ~7m14s |

### 0.3 产品目标

终局 P3 受控执行器 ⊆ 本切片；R6 仍后置。

---

## 1. 修改策略锁死（评审缺口 → 条文）

| # | 缺口（评审） | 锁死决策（有代码依据） |
|---|--------------|------------------------|
| M1 | 相位二选一模糊 | **禁止**新相位 `r5_live_verified`；过关一律 `r5_code_verified`；用 `live_verify.mode` 区分 `offline_contract` / `live_execute_bill_query` |
| M2 | offline 与真 live 同文案 | 前端按 `mode` 显示「骨架合同核验」vs「真 live 核验」；`note` 禁止自称已查金蝶当 mode=offline_contract |
| M3 | 黄金形状未定义 | `keys=split(fieldKeys)`；期望行=`dict(zip(keys, raw))`；fixture 键值 dict / `fixture_row` 亦归一；**集合包含**：每条黄金期望行 ∈ EQ 行集；条数 ≥`GOLD_SAMPLES_MIN` |
| M4 | FieldKeys 空 | 决议序：adjudication/draft → sample.`fieldKeys` → compare.`observed_field_keys`（拆逗号）；回写 bridge/draft/adjudication；仍空 → `field_keys_unresolved` 不得绿 |
| M5 | 「若已有 Web 适配器」空想 | **端口 B**：代码包 `db/业务/execute_bill_query` 只读 `ARW_EQ_FIXTURE_JSON`；平台 offline 注入黄金行；live 先 `execute_bill_query_via_cdp_sync`（复用 `_cdp_execute_bill_query`）再注入；无 CDP → `live_session_unavailable` |
| M6 | MVC 动态加载 | 核验前 `sys.path` 插入代码包根；清同名模块；只经 `lookup.lookup`→`index.run` |
| M7 | 废除 `live_execute_bill_query_not_wired` | live 失败用真实 reason；不再用 not_wired 挡门 |

---

## 2. 业务推演（≥2 轮 · 锁死后）

### 2.1 轮 1 · 业务员列表 offline_contract（数据：R1 gold raw 形状）

| 步 | 真实数据/代码 | 期望 |
|----|---------------|------|
| 入口 | phase=`r4_capability_draft` · `POST …/r5` | 与旧 R5 同入口 |
| FieldKeys | R2=`[]`，sample.`fieldKeys=FNumber,FName` | 决议得 `["FNumber","FName"]`，写入 bridge |
| 生成 | `write_mvc_code_package` | `index/register/controller/service/model/db/业务|部署/requirements/readme/lookup` |
| 注入 | offline → fixture=黄金期望行 | 代码包 EQ 客户端 ok |
| 对齐 | zip raw ↔ keys；集合包含 | `mode=offline_contract` · `ok=true` · phase=`r5_code_verified` |
| 禁假绿 | status | `needs_human`；不得 `succeeded` |

**轮 1 结论**：与现行 R5 入口/相位合缝；补齐空 FieldKeys 与 raw 黄金；**通过**。

### 2.2 轮 2 · live 无 CDP / 缺字段

| 场景 | 依据 | 期望 |
|------|------|------|
| `ARW_DISCOVER_MODE=live` 且 CDP 不可达 | `cdp_reachable` 假 / sync 返回 unavailable | `r5_blocked` · `live_session_unavailable` · mode=`live_execute_bill_query` |
| 样例无 raw/键 | 旧测 `{other:1}` | `gold_row_unnormalizable` / `aligned_gold<…` · blocked |
| 未 R4 | 旧测 | `ARW_BAD_REQUEST` |

**轮 2 结论**：防假绿硬；不臆造会话；**通过 → 可实施**。

### 2.3 推演总裁定

两轮均基于实盘黄金形状 + 现行 API/相位 + 已存在 CDP EQ 契约；**确认合理并写入本文后整体落地**。

---

## 3. 代码包结构（已生成）

路径：`项目组/{系统}/{模块}/{功能}/R5/代码包/`

```text
requirements.txt · index.py · register.json · readme.md · lookup.py
controller/query_controller.py
service/bill_query_service.py
model/query_models.py
db/业务/execute_bill_query.py
db/部署/runtime_config.py
```

语言：Python。AI：`register.json` → `index:run`。

**agent-design/研发管理-agent/readme.md**：仍禁止覆盖；说明在代码包内 `readme.md`。

---

## 4. 平台接线（已实现）

| 组件 | 职责 |
|------|------|
| `r5_code_package.py` | 决议 FieldKeys · 写 MVC · 对齐算法 · fixture JSON |
| `reverse_jobs.run_r5_code_and_live_verify` | 桥 + 生成 + 注入 + 动态 import + live_verify v2 |
| `capture_scenario.execute_bill_query_via_cdp_sync` | live 端口（复用 `_cdp_execute_bill_query`） |
| `ReverseHitlPanel` | 按 `live_verify.mode` 文案区分 |

API **不变**：`POST /api/v1/projects/jobs/{id}/r5`。

---

## 5. 验收 DoD

1. MVC 树与 `register.json` / `index.py` / `requirements.txt` 存在  
2. offline：`mode=offline_contract` 可绿；reasons 无 `live_execute_bill_query_not_wired`  
3. live 无会话：`live_session_unavailable` · blocked  
4. FieldKeys 可从 sample.`fieldKeys` 决议  
5. status ≠ `succeeded`  
6. 回归含 `test_r5_live_execute_bill_query.py`

---

## 6. 变更记录

| 日期 | 动作 |
|------|------|
| 2026-10-27 | 设计成文（未落码） |
| 2026-10-27 | 评审缺口 → 修改策略；≥2 轮推演锁死；**整体落地**（生成器+CDP sync+测+UI mode 文案） |

---

## 7. 审核记录

| # | 主张 | 结果 |
|---|------|------|
| 1 | 不新增相位 | **通过**（仅 mode 区分） |
| 2 | 黄金 raw 算法钉死 | **通过**（`normalize_gold_row` + 集合包含） |
| 3 | 会话=可注入端口+CDP sync | **通过**（无「若已有」空想） |
| 4 | MVC+注册+requirements | **通过** |
| 5 | 旧 R5 入口兼容 | **通过**（同 POST /r5） |

**审核结论**：R5 真 live **已落地**；下一优先仍为 R6（须真 live 可跑且人确认后再开）。
