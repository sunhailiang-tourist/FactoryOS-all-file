# Step 2 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 2
- **对照 test-plan**：仅有 Step 1（`test-1731-step1-mvp-city-ai-coach.md`）；**无** Step 2 failing tests
- **对照 step-stop**：无 `step-stop-*-step2.md`
- **命名**：`test-1129-step2-regression.md`
- **口令**：`【WebTest·Step 2 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `layout/modules/platform` | 平台端壳 | 新增 layout domain | **不存在** | FAIL |
| `layout/modules/city` | 租户/城市壳 | 新增 layout domain | **不存在** | FAIL |
| `pages/city-home` | 城市首页四象限（`create:module`） | 新 module-id | **不存在** | FAIL |
| `pages/platform-tenants` | plan Step2 总览曾列入口 | Step 3 才实现详情；Step2 仅入口可区分 | **不存在** | FAIL |
| city-home vitest / stories | 验收盘 | `vitest mount city-home` · Storybook | **不存在** | FAIL |

stamp：`code.ok` **缺席**（Step 1 `web_gate step` 已作废）。无 Step 2 业务 diff 可测。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| M-01 | 平台管理 / 租户管理 / 租户用户入口可区分 | 无 city/platform layout、无 city-home 页 | **未测（无实现）** |
| M-08 | 首页数据来自 `mocks/mvp-city` | 无页面消费 | **未测（无实现）** |
| §8.1 | 顶栏：端切换 · 当前租户 · 角色 · AI 入口 | 无 | FAIL |
| §8.1 | 接入健康：已连系统数 · 钉钉/金蝶状态灯 | 无 | FAIL |
| §8.1 | 运行脉搏：开放卡点数 · 警告数 · 待外呼 | 无 | FAIL |
| §8.1 | 资产：已沉淀包数 · 最近复用 | 无 | FAIL |
| §8.1 | AI 今日：1 条主建议 + 采纳 | 无 | FAIL |
| 验收盘 | vitest mount city-home | 模块不存在，未跑 | FAIL |
| 联动门禁 | step-stop Step 2 | `validate_step_dev_done(2)` → 缺少 step-stop | FAIL |

未宣称绿。未跑不存在的 city-home 套件（避免空跑冒充验收）。

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | 本 Step 无新代码 | N/A |
| 红线 | 未越权 | N/A |
| 节拍 | 验收早于「可以开始」+ 实现 + step-stop | **阻断** |

## 4. 已改动代码测试报告（本 Step）

无 Step 2 测试用例可执行。Step 1 套件不在本验收范围（链已闭合）。

## 5. 架构与代码质量评估（本 Step）

无实现可评。

## 6. 结论

**结论：阻断**

原因（缺一即不可验）：

1. 无 `code.ok`（Step 2 未 `可以开始` / `web_gate start --step 2`）
2. 无 `pages/city-home`、无 `layout/modules/{platform,city}`
3. 无 `step-stop-*-step2.md`
4. 无 Step 2 failing tests（现 test-plan 仅 Step 1）

**禁止** Verify / `web_gate step --step 2` / 开 Step 3。

### 正确节拍（请按序发口令）

1. **`【WebTest模式启动】`** — 写 Step 2 先红（city-home 四象限 + 端/角色切换；无 code.ok 则落 `pending-src/`）
2. 你发 **`可以开始`** → `./scripts/web_gate start --step 2`
3. WebDev 实现 → step-stop（含运行时证据）
4. 再发 **`【WebTest·Step 2 验收】`**
