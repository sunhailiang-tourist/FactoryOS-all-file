# Test Plan：阶段 1a.5 · Server 中文注释债闭合

- **日期**：2026-07-08
- **对齐 plan**：`_factoryos_pipeline/2026-07-08/plan/plan-0910-server-comment-debt-closure.md`
- **原则**：**无新增 pytest 业务用例**；验证 = 机械门禁 + 回归 + 人工抽检
- **启动**：`【Test模式启动】` · 2026-07-08 · `gate test` 绿 · `test.ok`

---

## 0. 回归基线（Test 启动锁定 · 2026-07-08）

| 指标 | 基线值 | 命令 |
|------|--------|------|
| STU-001 | **17/17** | `pytest src/tests/integration/test_stu001_step*.py -q` |
| 全量 pytest（excl pending） | **135 passed · 1 skipped** | `pytest src/tests/contract src/tests/workflow src/tests/integration -m 'not pending' -q` |
| import 边界 | **OK** | `check_import_boundaries.py` |
| 注释违规（全量） | **647**（Step 5 目标 → 0） | `check_python_comments.py` |

**纪律**：本迭代 Dev 仅注释/README；若 pytest 回归失败 → 判定误改逻辑，回滚该文件逻辑 diff。

---

## 1. 测试矩阵

| AC ID | 类型 | 命令 / 动作 | 通过标准 |
|-------|------|-------------|----------|
| CMNT-01 | **pytest** | `pytest -k 'CMNT-01'` | 1 passed · 包装 `check_python_comments --paths` B0 |
| CMNT-02 | **pytest** | `pytest -k 'CMNT-02'` | B1 os_core 路径绿 |
| CMNT-03 | **pytest** | `pytest -k 'CMNT-03'` | api/modules 绿 |
| CMNT-04 | **pytest** | `pytest -k 'CMNT-04'` | api/config+application 绿 |
| CMNT-05 | **pytest** | `pytest -k 'CMNT-05'` | 全量 server 0 violation |
| CMNT-01～05 | 机械 | `check_python_comments.py --paths …` | 与 pytest 断言同源 |
| CMNT-05 | 静态 | `check_static_quality.py` | ruff + pyright + 注释全量 |
| CMNT-05 | Harness | `check_harness.py --tier full` | 含 python_comments |
| CMNT-06 | 人工 | Verify 五问清单抽检 ≥20% 公开函数 | 无上下游矛盾 · 无臆造 |
| CMNT-07 | 回归 | `pytest src/tests -q` | 与 Step 0 基线同绿 |
| CMNT-07 | 回归 | STU `pytest -k STU` | 17/17 |
| CMNT-07 | Gate | `./scripts/gate pr` | 全绿 |

---

## 2. 分 Step 验收

### Step 1（CMNT-01）

```bash
uv run python scripts/check_python_comments.py \
  --paths src/server/os_core/shared_contracts src/server/os_core/tenant_service
./scripts/gate step --step 1 -k 'CMNT-01'
```

- [ ] `shared_contracts` 导出模型字段均有 `Field(description=…)` 或等价
- [ ] `tenant_service/service.py` 上下游与 `api/modules/tenant` 一致

### Step 2～3（CMNT-02）

```bash
uv run python scripts/check_python_comments.py --paths \
  src/server/os_core/platform_registry src/server/os_core/connector_sdk \
  src/server/os_core/rule_engine src/server/os_core/graph_service
uv run python scripts/check_python_comments.py --paths \
  src/server/os_core/execution_service src/server/os_core/audit_service \
  src/server/os_core/package_service
./scripts/gate step --step 2 -k 'CMNT-02'
./scripts/gate step --step 3 -k 'CMNT-02'
```

- [ ] `enforced_paths.txt` 已按 plan Step 2 扩容
- [ ] `graph_service` freeze 相关块注释与 `graphs.py` 编排一致

### Step 4（CMNT-03）

```bash
uv run python scripts/check_python_comments.py --paths src/server/api/modules
./scripts/gate step --step 4 -k 'CMNT-03'
```

- [ ] 所有 `controllers/*_http` doc 含功能+业务+下游 os_core
- [ ] `routers.py` · `__init__.py` 文件头四标签齐全

### Step 5（CMNT-04～07）

```bash
uv run python scripts/check_python_comments.py
./scripts/gate step --step 5 -k 'CMNT-05'
./scripts/gate pr
uv run python -m pytest src/tests -q --tb=no
```

- [ ] `gate pr` 使用全量注释扫描（非仅 `--gate`）
- [ ] `workflow_state` 解锁 `1b_stu_ui`

---

## 3. 负向 / 防退化

| 场景 | 期望 |
|------|------|
| 删除公开函数 docstring | `check_python_comments` 失败 |
| 文件头缺「下游」 | 失败 |
| 改动 `enforced_paths` 内文件且注释缩水 | `--gate` 失败 |
| PR 含 `os_core` 逻辑变更（非注释） | 人工 Review 拒绝 |

---

## 4. Test Agent 纪律

- **禁止**修改 `src/server` 业务实现（Test 只写 `src/tests/**`）
- **新增** `src/tests/workflow/test_cmmt_comment_gate.py`：L3 包装机械门禁，供 `gate step -k CMNT-0N`
- 无 STU/功能行为用例；CMNT pytest 仅断言注释脚本 exit 0
- failing test 若出现 → 说明注释未补齐或误改逻辑，回 Dev 修
