# test-1444-step4-studio-guide

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：4 — 接入向导智能化（钉钉+金蝶 / 五系统）
- **模式**：WebTest · failing first
- **命名**：`test-1444-step4-studio-guide.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1444-step4-studio-guide.md` | 本文件 | Test 计划 |
| `e2e/step4-studio-guide-contracts.spec.ts` | 新增 · **先红（可跑）** | 引导层/脚本/层界哨兵 |
| `test/pending-src/studio-steps.guide.test.tsx` | 新增 · 待复制 | 六步引导条 + AiCoach |
| `test/pending-src/StudioConnectPage.guide.test.tsx` | 新增 · 待复制 | 双系统一键 / 五系统模板 |
| `test/pending-src/mvp-city.step4.test.ts` | 新增 · 待复制 | 六步 nodeId 脚本齐全 |

> 本 Step **增强已有** `pages/studio-*`，**不** `create:module`、**不改** 六步名序。  
> 无 Step4 `code.ok`：Vitest 先落 `pending-src/`。用户 `可以开始` → `./scripts/web_gate start --step 4` 后复制到：
>
> - `src/pages/studio-steps.guide.test.tsx`
> - `src/pages/studio-connect/StudioConnectPage.guide.test.tsx`
> - `src/mocks/mvp-city.step4.test.ts`（勿覆盖既有 `mvp-city.test.ts`）
>
> 数据：`listAiScripts()` + `useMvpCityCatalog`；禁止页面内联「灯塔鞋业」。  
> 建议抽取共用引导条（如 `StudioGuideBar`），避免六页复制。  
> 原 `studio-steps.smoke.test.tsx` 标题断言必须继续绿。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-06 | 每步降智引导 | RTL | 六步均有「本步引导」：白话标题 · 你该做什么 · AI 建议 · 主 CTA |
| M-07 | 全节点模拟 AI | RTL | 每步 AiCoach（`data-node-id` 对齐脚本）+「采纳」 |
| M-02 / M-08 | Connect 模板 | RTL | 「一键填充双系统示例」出钉钉+金蝶；「五系统客户」≥5 系统；数据来自 catalog |
| W-04 | 冒烟 | vitest / e2e | 先红后绿；原 `studio-steps.smoke` 标题仍绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step4-studio-guide-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/pages/studio-steps.guide.test.tsx src/pages/studio-connect/StudioConnectPage.guide.test.tsx src/mocks/mvp-city.step4.test.ts
pnpm vitest run src/pages/studio-steps.smoke.test.tsx
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T4-00 | 六步 AI 脚本 | nodeId：connect / discover / map / prove / freeze / export |
| T4-01 | 六步引导条 | region「本步引导」+ 脚本旁白 + `data-testid=ai-coach` +「下一步」 |
| T4-02 | Connect 双系统一键 | 按钮「一键填充双系统示例」→ 文案含钉钉、金蝶 |
| T4-03 | Connect 五系统模板 | 按钮「五系统客户」→ 系统数 ≥5 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 4 | ✅ 不改默认路由、不做 ops-pulse |
| 不改六步名序 | ✅ smoke 仍断言 `Connect · 连通` 等 |
| 不改业务 lazy（本回合） | ✅ 只写测试 |
| 无新 sector | ✅ |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// mocks/mvp-city ai-scripts：为六步补齐 nodeId
// pages/studio-*：嵌入引导层 + <AiCoach nodeId narration suggestion onAdopt />
// Connect：button「一键填充双系统示例」·「五系统客户」
// 只走 useMvpCityCatalog / listAiScripts；禁直引 functions / RQ
// 无障碍：region name=/本步引导/ ；主 CTA button name=/下一步/
```

`onAdopt` 在 Connect 上应触发与「一键填充双系统示例」同等填充（对齐脚本 suggestion）。
