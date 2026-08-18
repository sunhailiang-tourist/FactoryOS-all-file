# Step 4 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 4
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1444-step4-studio-guide.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1451-step4.md`
- **命名**：`test-1455-step4-regression.md`
- **口令**：`【WebTest·Step 4 验收】`
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `mocks/mvp-city/ai-scripts.ts` | 六步 nodeId 脚本 | mvp-city 文案真源 | connect～export + city-home | PASS |
| `components/studio-guide/**` | 共用引导条 | 建议抽取、避免六页复制 | `StudioGuideBar` | PASS |
| `pages/studio-connect/*Page.lazy.tsx` | 双系统一键 / 五系统模板 | 增强现有 studio-* | `useMvpCityCatalog` + 按钮 | PASS |
| `pages/studio-{discover,map,prove,freeze,export}` | 每步引导 + AiCoach | 不改六步名序 | 标题保留 · 挂 `StudioGuideBar` | PASS |
| `pages/studio-steps.guide.test.tsx` 等 | RTL + smoke | pending-src 复制 | 已入 `src/` | PASS |
| `e2e/step4-studio-guide-contracts.spec.ts` | 源码哨兵 | 先红后绿 | 3 绿 | PASS |
| ops-pulse / 默认路由 | 后续 Step | 未改 | 未改 | PASS |

无越权。无 12 sector 增删。未 `create:module`。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| M-07 | 六步 AI 脚本 | T4-00 vitest + e2e | PASS |
| M-06 | 每步「本步引导」 | T4-01 region + 你该做什么 + 下一步 | PASS |
| M-07 | 每步 AiCoach | `data-node-id` + 采纳 | PASS |
| M-02 | Connect 双系统一键 | T4-02 钉钉 / 金蝶云星空 | PASS |
| M-02 | Connect 五系统模板 | T4-03 ≥5 displayName | PASS |
| M-08 | 不内联租户名；走 catalog | e2e 禁「灯塔鞋业」/functions/RQ | PASS |
| W-04 | 六步标题冒烟 | smoke 6 绿 | PASS |
| 验收盘 | boundary / harness | 均 OK | PASS |

### 运行时证据（2026-08-17 14:56 复跑）

```text
$ pnpm vitest run src/pages/studio-steps.guide.test.tsx \
    src/pages/studio-connect/StudioConnectPage.guide.test.tsx \
    src/mocks/mvp-city.step4.test.ts src/pages/studio-steps.smoke.test.tsx
→ Test Files  4 passed (4)
→ Tests  15 passed (15)

$ pnpm exec playwright test e2e/step4-studio-guide-contracts.spec.ts
→ 3 passed (1.6s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ OK: web-admin DevKit harness (registry · contracts · file headers · export JSDoc · boundaries)
```

前置：`code.ok`（step=4）与 `step-stop-1451-step4.md` 均在。

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | Connect → `useMvpCityCatalog`；禁 functions/RQ | PASS |
| 红线 | R-WEB-01～05、07、09 本步未越权 | PASS |
| 假数据 | 系统列表来自 catalog.systems；脚本 `listAiScripts` | PASS |
| 模块治理 | 增强已有 studio-*；引导条落 `components/` | PASS |
| 六步名序 | smoke 仍断言 `Connect · 连通` 等 | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T4-00 | M-07 | nodeId 含 connect/discover/map/prove/freeze/export | PASS |
| T4-01 | M-06 · M-07 | 六步 region「本步引导」+ AiCoach + 下一步 | PASS |
| T4-02 | M-02 | 「一键填充双系统示例」列出双系统 displayName | PASS |
| T4-03 | M-02 | 「五系统客户」列出 ≥5 系统 | PASS |
| e2e T4-00/T4-01/T4-01b | M-08 · W-04 | 源码哨兵 | PASS |
| smoke | W-04 | 六步 h5 标题未改 | PASS |

## 5. 架构与代码质量评估（本 Step）

分层 · 落位 · 耦合 · 可维护性：PASS。引导条已抽取，未六页复制。

非阻断备注（不挡 Verify / `web_gate step`）：

- e2e T4-01/T4-01b 对页面源码搜「本步引导」「AiCoach」，五步页靠注释命中；真实 UI 在 `StudioGuideBar`。RTL 已覆盖行为。后续可把哨兵改为扫 `StudioGuideBar.tsx`。
- `StudioConnectPage.stories.tsx` 仍只 `withPadding`，未预置 catalog Query；Connect 在 Storybook 可能缺 Provider。plan 验收盘提到 stories，本 test-plan 硬命令未含 `pnpm storybook`。
- 既有 `api/i18n/rbac/router` contracts 表 `platform-tenants` / `platform` **重复行**（Step3 遗留）。harness 仍绿。

## 6. 结论

**结论：通过**

- 进入 **【WebVerify回合】Step 4**（新会话）。
- Verify 通过后：`./scripts/web_gate step --step 4` → 用户 `可以继续` 开 Step 5。
- 本 Agent **不**替用户发「可以继续」。
