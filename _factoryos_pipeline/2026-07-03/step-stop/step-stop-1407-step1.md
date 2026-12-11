# Step 停机：Step 1 — Studio RBAC API（server）

> **2026-07-06 勘误**：`src/apps/web-admin/**` **不属于** STU Step1；前端见 **WEB-PROFILE**。

- **plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`
- **时间**：2026-07-03 14:07

## 1. Step 标识

Step 1 — Studio RBAC API · GET `/v1/studio/flows` · auth middleware

## 2. 改动文件

| 路径 | 变更 |
|------|------|
| `src/server/api/modules/studio/` | 新增 · GET `/v1/studio/flows` |
| `src/server/api/data/studio_wizard_steps.json` | 新增 · 六步向导定义 |
| `src/server/api/config/auth/middleware.py` | 修改 · Studio RBAC（operator 403） |
| `src/server/api/router/v1/registry.py` | 修改 · 注册 studio 域 |
| `src/apps/web-admin/` | **WEB-PROFILE 轨**（非 STU Step1）· 验收盘 `activate.sh` |

## 3. AC / 接口

| AC ID | 接口 | 结果 |
|-------|------|------|
| STU-09 | GET `/v1/studio/flows` | operator 403 · integrator 200 · steps≥6 |

## 4. 十项自检（Pass/Fail）

| # | 项 | 结果 |
|---|-----|------|
| 1 | 分层/写路径 | Pass · api 薄路由 · 无 Legacy 写 |
| 2 | 响应契约 | Pass · JSON steps 六步 |
| 3 | 鉴权/租户 | Pass · X-Actor-Role RBAC |
| 4 | 红线 | Pass · 本 Step 无写路径 |
| 5 | Schema | Pass · 静态 JSON 真源 |
| 6 | 输入校验 | N/A · GET only |
| 7 | Shadow | N/A |
| 8 | 幂等/补偿 | N/A |
| 9 | 静态检查 | Pass · router registry 16 域对齐 |
| 10 | 注释 | Pass · 中文文件头 |

## 5. Harness 结果

```bash
uv run pytest src/tests/integration/test_stu001_step1_stu09.py -q
```

```text
3 passed
```

```bash
./scripts/gate step --step 1 -k 'STU-09'
```

```text
gate step : 联动门禁待 Test/Verify（STU-09 pytest 已绿）
```

**Test 待补**：`test_registry_harness.py` 域数量 15→16（新增 studio 域）

## 6. 最短验证路径

```bash
uv run pytest src/tests/integration/test_stu001_step1_stu09.py -q
```

## 7. Verify（必填）

- 落盘：`verify/verify-<HHmm>-step1.md`
- 结论：待 Verify 会话
- 口令：`【Verify回合】Step 1`

## 8. 等待

请 **Test 新会话**：`【Test·Step 1 验收】` → 更新 harness 域计数 + `test-*-step1-regression.md`

然后 **Verify 新会话**：`【Verify回合】Step 1`

Dev Step 1 实现已完成；`gate step` 全绿须 Test+Verify 落盘后回复 **`可以继续`**
