# WEB-PROFILE S2+S3 全量回归 · 2026-07-06

> 轨：**WEB-PROFILE**（与 STU 无对账）  
> 验收盘：`cd src/apps/web-admin && ./scripts/activate.sh`

## 执行

```bash
cd src/apps/web-admin
./scripts/activate.sh
```

## 结果（2026-07-06）

| 项 | 命令 | 结果 |
|----|------|------|
| W-01 codegen | `pnpm codegen:check` | OK |
| W-03 ESLint sector | `eslint .` | OK |
| W-04 Vitest | `vitest run` | **11 passed** / 7 files |
| W-06 Playwright | `pnpm e2e` | **2 passed** (~5s) |
| W-07 size-limit | `pnpm size:check` | vendor-mui 298KB < 650KB |
| W-08 Storybook | `pnpm storybook:build` | OK |
| W-09 forms | ApiErrorBanner + forms.test | OK |
| L1 harness | `python scripts/check_harness.py` | OK |

## 架构修复（本轮）

- **根因**：`BrowserRouter` + `<Routes lazy>` 下 `Route.lazy` **不生效**（RR 6.28 文档）
- **修复**：`createBrowserRouter` + `RouterProvider`（`router/browser-router.tsx`）
- **E2E mock**：`page.route` 替代 MSW SW（避免 Playwright 竞态）

## AC 覆盖

- W-00～W-05：沿用 S1
- W-06～W-10：本轮落地
- W-11 standalone：待

## 给 Test Agent

- **禁止**用 `src/tests/**` pytest 代替本轨验收盘
- 复跑：本文件命令链 · 或 `./scripts/activate.sh` 一键
