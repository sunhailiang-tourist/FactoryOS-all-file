# Verify 回合：1a.5 Step 5 — CMNT-04～07 终轮 · 全量注释债结案

> **plan**：`plan-0910-server-comment-debt-closure.md` · Step 5  
> **step-stop**：`step-stop-1032-step5.md`  
> **Test 验收**：`test-1038-step5-regression.md` · `test-1038-final-regression.md`  
> **交付摘要**：`change-summary-1038-cmnt-delivery.md`  
> **轨**：1a.5 注释债 · **非** STU Step5 · **非** WEB-PROFILE

- **对照 AC**：CMNT-04 · CMNT-05（`-k 'CMNT-05'`）· CMNT-06 抽检 · CMNT-07 解锁 1b（gate 后 + 用户 **`可以继续`**）

## 1. 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan Step5 范围 | **Pass** | B3 config/application/main + 门禁硬化 · 无 web-admin |
| 2 | 零逻辑 diff | **Pass** | B3 +35 文件 · 仅 docstring/注释/门禁脚本 |
| 3 | CMNT-04 B3 机械门禁 | **Pass** | `--paths api/config api/application` 0 violation |
| 4 | CMNT-05 全量 src/server | **Pass** | `check_python_comments.py` 无参 **0 violation** |
| 5 | CMNT-01～05 workflow | **Pass** | `test_cmmt_comment_gate.py` **6/6** |
| 6 | enforced_paths | **Pass** | 31 条 · `--gate` OK |
| 7 | 注释债结案 | **Pass** | 基线 **647 → 0** |
| 8 | 门禁硬化 | **Pass** | `check_static_quality` / `check_harness` 全量 comment |
| 9 | STU 回归 | **Pass** | 17/17 |
| 10 | pytest 存量 | **Pass** | 146 passed · 1 skipped · 0 FAIL |
| 11 | static + import | **Pass** | ruff · pyright · boundaries OK |

## 2. 机械门禁（Verify 复跑 · 2026-07-08）

```bash
check_python_comments.py --paths src/server/api/config src/server/api/application  # OK
check_python_comments.py                                                         # OK（全量 0）
check_python_comments.py --gate                                                    # OK
pytest test_cmmt_comment_gate.py -v                                                # 6 passed
pytest src/tests/integration/test_stu001_step*.py -q                               # 17 passed
pytest src/tests -q --tb=no                                                        # 146 passed · 1 skipped
check_static_quality.py                                                            # OK（full server comment）
check_import_boundaries.py                                                         # OK
gate step --step 5 -k 'CMNT-05'                                                    # **阻断** · 见 §4
```

### gate step 复跑（2026-07-08）

| 子项 | 结果 |
|------|------|
| CMNT-04/05 注释机械门禁 | **OK** · 全量 0 violation |
| pytest CMNT-01～05 | **OK** · 6/6 |
| static / import / STU | **OK** |
| check_verify | **OK** |
| harness · code redundancy | **阻断** · metrics/traces/quota `dispatch` 同一 hash |

```
Code redundancy violations:
  metrics/middleware.py:16 (dispatch)
  traces/middleware.py:16 (dispatch)
  quota/middleware.py:16 (dispatch)
```

**根因**：B3 回填脚本对 stub middleware 使用了相同「横切上下文」模板 docstring + 相同 `return await call_next(request)` 体，触发 `check_code_redundancy.py`（非注释债本身）。

**Dev 修复建议**（零逻辑 · 仅差异化 docstring）：
- `MetricsMiddleware.dispatch` → 埋点计数/延迟 narrative
- `TracesMiddleware.dispatch` → trace-id / traceparent narrative
- `QuotaMiddleware.dispatch` → 配额检查 / 429 narrative

修复后复跑 `./scripts/gate step --step 5 -k 'CMNT-05'`。

## 3. CMNT-06 质量抽检（≥30 函数 · 五问）

深读 **32** 公开函数（B3 底座 + 1a.5 主链交叉）：

| 域 | 函数（抽样） |
|----|-------------|
| application | `create_app` |
| middleware | `register` · `_add` · `TenantMiddleware.dispatch` · `AuthMiddleware.dispatch` · `QuotaMiddleware.dispatch` · `TracesMiddleware.dispatch` · `MetricsMiddleware.dispatch` |
| db/tenant | `get_db_session` · `_ensure_engine` · `_apply_migrations` · `_database_url` · `get_tenant_id`（dependencies） |
| status_code | `platform_error_handler` · `http_exception_handler` · `validation_error_handler` · `unhandled_exception_handler` · `_trace_id` · `build_error_payload` |
| os_core registry | `init_kernel` · `_noop_init` |
| STU 主链 api | `execute_http` · `revert_execution_http` · `agent_plan_http` · `list_rulesets_http` · `create_change_request` |
| STU 主链 os_core | `execute` · `create_graph` · `run_connect_test` · `append_audit_event` · `create_plan`（mcp/agent） |
| config 其它 | `register_config` · `lifespan` hook · `load_settings` · `configure_logging` |

| 五问 | 抽检结论 |
|------|----------|
| 1 pytest/OpenAPI 可验证？ | **Pass** · middleware tenant/quota 与 integration 断言一致 · PlatformError handler 与 contract errors 对齐 |
| 2 对应 AC/README？ | **Pass** · middleware 栈与 registry.py KERNEL_MODULES 叙事闭合 |
| 3 上下游闭合？ | **Pass** · get_db_session → os_core service · tenant middleware → contextvar |
| 4 无臆造能力？ | **Pass** · quota/auth 标注 stub/配置项 · 无虚构 middleware 行为 |
| 5 api/os_core 分层？ | **Pass** · config 仅横切注入 · 业务规则仍在 os_core |

## 4. 1a.5 累计对账（Step 1～5）

| Step | AC | 违规闭合 | Verify |
|------|-----|----------|--------|
| 1 | CMNT-01 B0 | -26 | ✅ |
| 2 | CMNT-02 B1a | -74 | ✅ |
| 3 | CMNT-02 B1b | -24 | ✅ |
| 4 | CMNT-03 B2 | -370 | ✅ |
| 5 | CMNT-04～05 B3+硬化 | -153 | **本回合** |
| **合计** | | **647→0** | |

## 5. 结论（必填 · gate 检查）

结论：需改进

阻断理由（若有）：`gate step 5` harness **Code redundancy** 未绿 — `metrics`/`traces`/`quota` middleware `dispatch` 模板 doc 重复（CMNT-01～05 机械注释与 pytest 均已通过）

## 6. CMNT-07 · 1b 解锁（待 gate step 5 绿）

1. `./scripts/gate step --step 5 -k 'CMNT-05'` 绿后 · 用户 **`可以继续`**
2. Dev 更新 `workflow_state` → `current_stage: 1b_stu_ui` · `blocked_until` 清除
3. 建议跑 `./scripts/gate pr` / `gate delivery` 终轮后接 **【Dev模式启动】1b**
