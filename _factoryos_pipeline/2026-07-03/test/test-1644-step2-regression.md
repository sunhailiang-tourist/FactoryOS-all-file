# Step 2 单步验收 · Test 硬性验收报告 · 阶段 1 STU-02/03/11

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md` · Step 2
- **对照 step-stop**：`_factoryos_pipeline/2026-07-03/step-stop/step-stop-1638-step2.md`
- **命名**：`test-1644-step2-regression.md`（HHmm=1644）
- **口令**：`【Test·Step 2 验收】`

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 结论 |
|------|------|---------------|------|
| `api/modules/integration/controllers/integration.py` | discover/mappings/prove/register | Step2 | ✅ PASS |
| `os_core/connector_sdk/studio_integration.py` | Studio 业务内核 | Step2 | ✅ PASS |
| `os_core/platform_registry/tenant_config_store.py` | pack_mappings | Step2 | ✅ PASS |
| `integration/catalog/kingdee-mock.yaml` | discover mock | Step2 | ✅ PASS |
| `api/config/dependencies/db.py` | 共享 DB URL 命名 | Step2 | ✅ PASS |
| `src/tests/conftest.py` | 会话级 TEST_DATABASE_URL | Step2 · STU-02 计数 | ✅ 意图对齐 · ⚠️ 见 §5 |
| `api/modules/integration/README.md` | 接口清单 | Step2 | ✅ PASS |

**未改动（符合 Step2 范围）**：`web-admin/**` · path-templates · Studio 联调页 — 留 Step3+。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | pytest 证据 | 结果 |
|-------|--------|---------------|------|
| STU-02 | connect/register 落库 system_relations | `test_STU02_connect_*` | **PASS** |
| STU-02 | POST discover 返回 CMV | `test_STU02_discover_*` | **PASS** |
| STU-03 | prove + shadow 未批准写 simulated | `test_STU03_prove_*` | **PASS** |
| STU-11 | mappings 明文 secret → 422/无回显 | `test_STU11_mappings_*` | **PASS** |

```bash
uv run pytest src/tests/integration/test_stu001_step2_integration_api.py -v
# 4 passed in 0.69s
```

```bash
uv run pytest src/tests/workflow/ src/tests/contract/ -q
# 50 passed, 1 skipped
```

### 存量回归（排除 Step3–5 红测）

```bash
uv run pytest src/tests/integration/ \
  --ignore=test_stu001_step3_path_templates.py \
  --ignore=test_stu001_step4_studio_flow.py \
  --ignore=test_stu001_step5_package_copy.py -q
# 73 passed, 1 failed — K-01（见 §5）
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | `integration.py` 薄路由 · `studio_integration` 内核 | ✅ |
| 写路径 | integration 不写 Legacy · prove respect shadow | ✅ |
| Schema | Pydantic `extra=forbid` on 请求体 | ✅ |
| secrets | 明文 password → 422 或响应无回显 | ✅ |
| 注释 | 文件头/函数中文注释 | ✅ |

## 4. 已改动代码测试报告（本 Step）

### STU-02 · connect/register

register 后 `system_relations` 计数递增（`conn-mock` · `default`）。

### STU-02 · discover

`kingdee-mock` + `sample_paths` → 200 · `verbs`/`candidates` ≥ 1。

### STU-03 · prove + shadow

`write_approved: false` 下 execute → `simulated` 或 403。

### STU-11 · mappings

明文 `password` → 422 或响应无明文回显。

## 5. 架构与代码质量评估

| 项 | 结论 |
|----|------|
| Step2 目标 AC | **通过** — 4/4 绿 |
| 存量 K-01 | **需改进** — 全量 integration 顺序下 `drift_detected`；单测/与 step2 联跑为绿 |

**根因**：`conftest` 会话共享 DB 使前置用例污染 mock Legacy，影响 W6 K-01 对账。

## 6. 结论

**结论：需改进**

| 维度 | 判定 |
|------|------|
| Step2 AC（STU-02/03/11） | **通过** |
| workflow + contract 存量 | **通过** |
| integration 存量（excl Step3–5 红） | **需改进**（K-01 ×1） |

**进入 Verify 前**：修复 K-01 **或** 回复 **`风险接受并继续`** → 新会话 **`【Verify回合】Step 2`**
