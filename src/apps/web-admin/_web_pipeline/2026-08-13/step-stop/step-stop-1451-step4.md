# step-stop-1451-step4.md

## Step 4 — 接入向导智能化（钉钉+金蝶 / 五系统）

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-02 · M-06 · M-07 · M-08 · W-04 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/mocks/mvp-city/ai-scripts.ts` | 补齐六步 nodeId 脚本 |
| `src/components/studio-guide/**` | 共用 StudioGuideBar（本步引导+AiCoach+下一步） |
| `src/pages/studio-*/`*Page.lazy.tsx | 嵌入引导层；Connect 双系统/五系统模板 |
| `src/pages/studio-steps.guide.test.tsx` 等 | Step4 RTL + smoke 用 renderWithProviders |
| `e2e/step4-studio-guide-contracts.spec.ts` | 源码哨兵 |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（Connect 走 useMvpCityCatalog） |
| 2 | 追踪链 | Pass（未新建 page module） |
| 3 | i18n | N/A |
| 4 | rbac | N/A |
| 5 | query | Pass |
| 6 | MSW | Pass（复用 catalog） |
| 7 | 边界无越权 | Pass |
| 8 | 结构无漂移 | Pass（components 已有 sector） |
| 9 | lint/tsc | Pass |
| 10 | 无重复逻辑 | Pass（引导条抽取 StudioGuideBar） |

## 运行时证据（必填）

```text
pnpm vitest run src/pages/studio-steps.guide.test.tsx \
  src/pages/studio-connect/StudioConnectPage.guide.test.tsx \
  src/mocks/mvp-city.step4.test.ts src/pages/studio-steps.smoke.test.tsx
→ Test Files  4 passed · Tests  15 passed

pnpm exec playwright test e2e/step4-studio-guide-contracts.spec.ts
→ 3 passed

FACTORYOS_ROOT=<repo> bash scripts/py.sh scripts/check_boundary_lock.py → OK
FACTORYOS_ROOT=<repo> bash scripts/py.sh scripts/check_harness.py → OK
```

## 风险 / 待确认

- 未改六步名序；默认路由 / ops-pulse 属后续 Step
- it.each 须 `cleanup()`，否则 region/button 重复

## 下一步

→ `【WebTest·Step 4 验收】` → `【WebVerify回合】Step 4` → `./scripts/web_gate step --step 4`
