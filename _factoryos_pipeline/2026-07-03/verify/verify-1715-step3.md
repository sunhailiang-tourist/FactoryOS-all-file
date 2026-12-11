# Verify 回合：阶段 1 Step 3 — STU-10

> **plan**：`plan-1356-stage1-platform-stu001.md` · Step 3 — Registry tenant + Path 模板  
> **step-stop**：`step-stop-1710-step3.md`  
> **Test 验收**：`test-1712-step3-regression.md`

- **对照 AC**：STU-10（`-k 'STU-10'`）

## 1. 核对项

| # | 项 | 结果 | 证据 |
|---|-----|------|------|
| 1 | 未超 plan Step3 范围 | **Pass** | path 模板 · tenant provision · 无 web-admin |
| 2 | 写路径 / 红线 R09 | **Pass** | API 落 Registry · 无 Git 手改 |
| 3 | STU-10 path-a/b/c | **Pass** | GET path-templates 3/3 |
| 4 | STU-10 tenant provision | **Pass** | POST/GET tenants |
| 5 | 分层 | **Pass** | `registry.py` → `path_template_store` |
| 6 | 存量回归 | **Pass** | integration 78/78 · workflow+contract 50+1 skip |
| 7 | 静态质量 | **Fail** | ruff I001 · `registry/controllers/registry.py` |
| 8 | 联动链 | **Pass** | step-stop → test-1712 → 本文件 |

## 2. 机械门禁（Verify 复跑 · 2026-07-07）

```bash
pytest src/tests/integration/test_stu001_step3_path_templates.py -v   # 4 passed · 0.49s
pytest src/tests/integration/ --ignore=...step4...step5... -q           # 78 passed · 2.30s
pytest src/tests/workflow/ src/tests/contract/ -q                     # 50 passed · 1 skipped
check_static_quality.py                                               # FAIL（1 ruff I001）
gate step --step 3 -k 'STU-10'                                        # 待 static 修后
```

### Step3 AC 明细

| 用例 | ID | 结果 |
|------|-----|------|
| path-a 模板 | STU-10 | PASS |
| path-b 模板 | STU-10 | PASS |
| path-c 模板 | STU-10 | PASS |
| tenant provision | STU-10-provision | PASS |

## 3. 接口落位

| 方法 | 路径 | 状态 |
|------|------|------|
| GET | `/v1/registry/path-templates` | ✅ |
| POST | `/v1/registry/tenants` | ✅ |
| GET | `/v1/registry/tenants/{id}` | ✅ |

## 4. 结论（必填 · gate 检查）

结论：需改进

阻断理由（若有）：

1. **static quality**：`src/server/api/modules/registry/controllers/registry.py` import 排序（`ruff check --fix` 可修）— gate step 3 将红。

## 5. 建议

1. Dev 修 ruff → 复验 → `gate step --step 3 -k 'STU-10'`。
2. 通过后用户 **`可以继续`** · Step4 须 **`可以开始`**（联调轨 · WEB-PROFILE 前置已绿）。
