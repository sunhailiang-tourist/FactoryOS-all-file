# Step 停机：阶段 1 Step 5 — Package import/export + STU 全绿

- **plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`
- **时间**：2026-07-07 17:46
- **原件**：`_factoryos_pipeline/2026-07-07/step-stop/step-stop-1746-step5.md`

## 1. Step 标识

Step 5 — STU-06 Package export · STU-07 第二家 import · STU-08 Git 禁止项 · STU-01～11 全量回归

## 2. 改动文件

| 路径 | 变更 | 说明 |
|------|------|------|
| `package_service/service.py` | 无本 Step 改动 | W7 P-01/P-02 已交付 |
| `api/modules/package/controllers/package.py` | 无本 Step 改动 | 薄路由已存在 |
| `test_stu001_step5_package_copy.py` | 无改动 | Test 红测已绿 |

**本 Step**：零新增业务代码 · 全量 STU + integration 回归验收盘。

## 3. AC / 接口

| AC ID | 行为 | 结果 |
|-------|------|------|
| STU-06 | POST `/v1/packages/export` P-01 契约 | Pass |
| STU-07 | export → import tenant B → health | Pass |
| STU-08 | Runbook 无 YAML 手改短语 | Pass |
| STU-01～11 | 全量 step1～5 套件 | Pass · 17/17 |

## 4. 十项自检

| # | 项 | 结果 |
|---|-----|------|
| 1 | 分层 | Pass · api → package_service |
| 2 | 响应契约 | Pass · ImplementationPackage |
| 3 | 鉴权 | Pass · integrator 头 |
| 4 | 红线 | Pass · STU-08 Runbook 负向 |
| 5 | Schema | Pass |
| 6 | 输入校验 | Pass |
| 7 | Shadow | N/A |
| 8 | 幂等 | Pass · import upsert |
| 9 | 静态 | Pass · ruff · pyright 0 · import boundaries OK |
| 10 | 注释 | Pass（W7 存量） |

## 5. Harness

```bash
uv run pytest src/tests/integration/test_stu001_step*.py -v              # 17 passed
uv run pytest src/tests/integration/ -q                                  # 84 passed
uv run python scripts/check_import_boundaries.py                         # OK
uv run python scripts/check_static_quality.py                            # OK
```

## 6. 最短验证

`uv run pytest src/tests/integration/test_stu001_step5_package_copy.py -q` → 3 passed

## 7. Verify

- 口令：`【Verify回合】Step 5`

## 8. 等待

Test 验收 + Verify 后 `gate step 5 -k 'STU-06'` → 终轮 `gate delivery` → 用户 `可以继续`（阶段 2）
