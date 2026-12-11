# 预开发说明：阶段 1a.5 · Server 中文注释债闭合

- **日期**：2026-07-08
- **阶段**：`1a.5_comment_closure`（**1b STU-UI 硬前置**）
- **对照契约**：[编码绝对门禁.md](../../../docs/文档/架构/编码绝对门禁.md) §3 · [python_comment_backfill_batches.yaml](../../../contracts/python_comment_backfill_batches.yaml)
- **硬 Gate**：`src/server` 全量 `check_python_comments.py` 绿 · `gate pr` 绿 · **零业务逻辑 diff**
- **明确排除**：`src/apps/web-admin/**`（另有 7 标签门禁）· 新功能 · `os_core` 行为变更 · 1b 页面联调

## 0. 为什么插在 1a 与 1b 之间

| 问题 | 本 plan 解法 |
|------|----------------|
| 647 处历史注释债，改动易再丢 | 分批按**模块真源链**补齐，批末扩 `enforced_paths` |
| 机械门禁只覆盖一部分 | Step 5 升级 checker + `gate pr` 切全量 |
| 假注释 / 上下游不一致 | 固定 **6 步 SOP** + Verify 抽检 + 五问质量清单 |
| 1b 不应被历史债拖死 | 本阶段**结案后**才解锁 `current_stage: 1b_stu_ui` |

**策略对齐**：[PLATFORM-FIRST-EXECUTION-STRATEGY.md](../../../.cursor/factoryos/PLATFORM-FIRST-EXECUTION-STRATEGY.md) 禁止 `os_core` major 改动；本迭代 **仅 docstring/README/注释块**，视为文档债，不扩 API 面。

---

## 1. 迭代目标

在不开 1b 的前提下，把 `src/server/os_core` + `src/server/api` **读代码即可读懂业务流程**（不查 ADR），且机械门禁可证明。

可测要点：

1. 193 个 `.py` 全量 `check_python_comments.py` **0 violation**
2. §3.4 字段注释：所有 **对外 Pydantic 模型**（OpenAPI 请求/响应体）字段有业务说明
3. §3.5 块注释：`freeze` 编排、Shadow、deny-default、idempotency 等分支已标注**业务原因**
4. `contracts/python_comment_enforced_paths.txt` 覆盖 **Studio 主链 + 全 api/modules controllers**
5. `gate pr` 全绿；pytest **CMNT-0N** + 全量回归无新增失败

**L3 pytest 真源**：`src/tests/workflow/test_cmmt_comment_gate.py`（包装机械门禁，非重复业务用例）

---

## 2. AC 对账表

| AC ID | 标题 | 本迭代 | 验证方式 |
|-------|------|--------|----------|
| CMNT-01 | B0 契约层注释闭合 | 是 | `--paths shared_contracts tenant_service` 绿 + README 对账 |
| CMNT-02 | B1 os_core 注释闭合 | 是 | B1a+B1b paths 绿 · enforced_paths 扩容 |
| CMNT-03 | B2 api/modules 注释闭合 | 是 | `--paths api/modules` 绿 |
| CMNT-04 | B3 api 底座注释闭合 | 是 | `--paths api/config api/application` 绿 |
| CMNT-05 | 全量机械门禁 | 是 | `check_python_comments.py`（无 --paths）0 违规 |
| CMNT-06 | 质量抽检 | 是 | Verify 回合 · `verify/verify-*-comment.md` 五问清单 ≥20% 抽检 |
| CMNT-07 | 1b 解锁 | 是 | `workflow_state` → `1b_stu_ui` · `gate pr` 绿 |

**回归（须保绿）**：STU pytest 17/17 · integration 84 · BASE harness

---

## 3. 红线对账

| 红线 | 本迭代 | 负向 |
|------|--------|------|
| os_core 行为不变 | **仅注释/README** | pytest 全量回归 |
| 薄 API | controllers 不写业务规则进注释 | 对照 os_core doc，不重复不矛盾 |
| 禁止假注释 | 五问清单 + 上下游交叉读 | Verify 打回 |
| SH-步步流 | 每 Step `gate step` + step-stop + Verify 新会话 | 无 step-stop 禁止「可以继续」 |

---

## 4. 质量 SOP（每文件必走，禁止跳步）

```text
① 读模块 README + 相关 pytest + OpenAPI 片段 → 调用链草图
② 写/校正文件头（作用·业务关联·上游·下游·关联文档）
③ 公开函数 doc（功能·业务·上下游·参数/返回/异常）
④ Pydantic 字段 Field(description=) 或行尾 \"\"\"业务…\"\"\"
⑤ >10 行或非显而易见分支 → 块注释（写清业务原因）
⑥ 机械绿 + 上下游交叉读（A 下游 = B 上游）
```

**五问验收**（抽检任一条不过即重写）：

1. pytest/OpenAPI 能验证注释描述的行为吗？
2. 能对应 AC/Gate/README 吗？
3. 上下游与邻文件闭合吗？
4. 有无臆造未实现能力？
5. api 层是否只写编排、业务只在 os_core？

---

## 5. 模块与文件（分批真源）

详见 [python_comment_backfill_batches.yaml](../../../contracts/python_comment_backfill_batches.yaml)。

| 批次 | 违规约 | 文件约 | 总 py |
|------|--------|--------|-------|
| B0 shared_contracts + tenant_service | 26 | 9 | 22 |
| B1a Studio 主链 os_core 余债 | 74 | 19 | 26 |
| B1b 横切 os_core | 29 | 9 | 18 |
| B2 api/modules | 370 | 83 | 90 |
| B3 api/config + application | 148 | 36 | 37 |
| **合计** | **647** | **156** | **193** |

**已绿（1a 强制路径 9 文件）**：`studio_integration` · `path_template_store` · `tenant_config_store` · `rule_engine/service` · integration/registry/tenant/graphs/studio controllers

---

## 6. 分步计划

### Step 0 — 基线冻结与开工

| 项 | 内容 |
|----|------|
| AC ID | CMNT-01 前置 |
| 内容 | 确认本 plan · 跑全量注释扫描落盘 `summary/0910-comment-baseline.md` · pytest 基线绿 |
| 变更 | 仅 `_factoryos_pipeline` · `contracts/*.yaml` · 无 `src/server` 逻辑 |
| Harness | `./scripts/gate plan` |
| 人工 | 用户 **`确认规划`** |

### Step 1 — B0 共享契约层（CMNT-01）

| 项 | 内容 |
|----|------|
| 路径 | `os_core/shared_contracts/**` · `os_core/tenant_service/**` |
| 重点 | `errors.py` · `context.py` · `cmv_registry.py` · `param_safety.py` · `tenant_service/service.py` |
| 字段 | 所有导出模型/ErrorCode 枚举项业务说明 |
| Harness | `uv run python scripts/check_python_comments.py --paths src/server/os_core/shared_contracts src/server/os_core/tenant_service` |
| gate step | `./scripts/gate step --step 1 -k 'CMNT-01'` |
| PR 纪律 | 单 PR · 零逻辑 diff |

### Step 2 — B1a Studio 主链 os_core 余债（CMNT-02 上）

| 项 | 内容 |
|----|------|
| 路径 | `platform_registry` · `connector_sdk` · `rule_engine` · `graph_service` |
| 重点 | `change_request_store.py` · `mock_legacy.py` · `graph_service/service.py` · `rule_engine/store.py` |
| 块注释 | graph freeze 前置 · mock connector 边界 |
| 扩容 | `contracts/python_comment_enforced_paths.txt` + B1a 清单 |
| Harness | 见 batches.yaml `B1a.gate_exit` |
| gate step | `./scripts/gate step --step 2 -k 'CMNT-02'` |

### Step 3 — B1b 横切 os_core（CMNT-02 下）

| 项 | 内容 |
|----|------|
| 路径 | `execution_service` · `audit_service` · `package_service` · `license_service` · `agent_orchestrator` · `mcp_gateway` · `reconciliation_service` |
| 重点 | execution 写门禁叙事 · audit append 真源 |
| Harness | 见 batches.yaml `B1b.gate_exit` |
| gate step | `./scripts/gate step --step 3 -k 'CMNT-02'` |

### Step 4 — B2 api/modules 薄路由层（CMNT-03）

| 项 | 内容 |
|----|------|
| 路径 | `src/server/api/modules/**`（含 `__init__.py` · `routers.py` · `schemas` · `controllers`） |
| 纪律 | HTTP handler **只写编排**；业务含义指向 os_core 函数名 |
| 子批（建议） | 4a `integration|registry|tenant|graphs|studio` · 4b `rulesets|packages|probes|…` |
| Harness | `--paths src/server/api/modules` |
| gate step | `./scripts/gate step --step 4 -k 'CMNT-03'` |

### Step 5 — B3 底座 + 全量门禁硬化（CMNT-04～07）

| 项 | 内容 |
|----|------|
| 路径 | `api/config/**` · `api/application/**` · `api/main.py` |
| 重点 | middleware 写清注入上下文（tenant_id · actor · quota） |
| checker | 评估并接入：字段注释 warn/error · `raise`→`异常` 关键词 |
| **全量** | `check_python_comments.py` 无参数 → 0 违规 |
| **gate pr** | 改为全量扫描（非仅 `--gate`）— 在 `check_static_quality.py` / `check_harness.py` 切换 |
| enforced | `python_comment_enforced_paths.txt` = 全 `api/modules/*/controllers/*.py` + B0～B1 关键 service |
| Verify | 新会话 `【Verify回合】Step 5` · 五问抽检 ≥30 函数 |
| gate step | `./scripts/gate step --step 5 -k 'CMNT-05'` |
| 解锁 1b | 更新 `workflow_state.md` → `current_stage: 1b_stu_ui` · 用户 **`可以继续`** 后接 `【Dev模式启动】1b` |

---

## 7. 全局 Harness 验收盘

```bash
# 每 Step 停机
./scripts/gate step --step N -k 'CMNT-0N'

# Step 5 终轮
uv run python scripts/check_python_comments.py          # 全量 0
./scripts/gate pr                                       # harness full + static + 注释全量
uv run python -m pytest src/tests -q --tb=no            # 无回归
```

---

## 8. 工期与人力（保质保量）

| Step | 内容 | 预估（Agent 起草 + 人审） |
|------|------|---------------------------|
| 0 | 基线 | 0.5h |
| 1 | B0 | 4～6h |
| 2 | B1a | 4～6h |
| 3 | B1b | 3～4h |
| 4 | B2 | 8～12h（最大批，可分 2 PR） |
| 5 | B3 + 硬化 | 6～8h |
| **合计** | | **约 3～4 个工作日** |

---

## 9. 与 1b 的衔接

```text
1a STU-API ✅
    → 1a.5 本 plan 结案（CMNT-07）
    → 1b STU-UI（web-admin 真 API 联调）
```

**1b 开工条件（缺一不可）**：

- [ ] CMNT-05 全量注释门禁绿
- [ ] CMNT-06 Verify 抽检通过
- [ ] `gate pr` 绿
- [ ] 用户 `确认规划` 本 plan + Step 0 `可以开始`

---

## 10. 落盘清单

| 类型 | 路径 |
|------|------|
| plan | `_factoryos_pipeline/2026-07-08/plan/plan-0910-server-comment-debt-closure.md` |
| test-plan | `_factoryos_pipeline/2026-07-08/test/test-0910-server-comment-debt.md` |
| batches | `contracts/python_comment_backfill_batches.yaml` |
| enforced | `contracts/python_comment_enforced_paths.txt`（Step 2～5 递增） |
| summary | `_factoryos_pipeline/2026-07-08/summary/`（Step 5 交付） |
| verify | `_factoryos_pipeline/2026-07-08/verify/verify-*-comment.md` |
