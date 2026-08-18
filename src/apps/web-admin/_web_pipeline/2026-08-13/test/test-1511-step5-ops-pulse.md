# test-1511-step5-ops-pulse

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：5 — 运营脉搏（卡点/通知/外呼/警告）
- **模式**：WebTest · failing first
- **命名**：`test-1511-step5-ops-pulse.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1511-step5-ops-pulse.md` | 本文件 | Test 计划 |
| `e2e/step5-ops-pulse-contracts.spec.ts` | 新增 · **先红（可跑）** | 模块/层界/脚本哨兵 |
| `test/pending-src/OpsPulsePage.test.tsx` | 新增 · 待复制 | §8.4 四卡 + 处理态 + AiCoach |
| `test/pending-src/OpsPulsePage.stories.tsx` | 新增 · 待复制 | Storybook |
| `test/pending-src/mvp-city.step5.test.ts` | 新增 · 待复制 | `ops-pulse` AI 脚本 |

> **门禁说明**：无 Step 5 `code.ok`，Vitest/stories 先落 `pending-src/`。  
> 用户 `可以开始` → `./scripts/web_gate start --step 5` 后，**先**  
> `pnpm create:module --domain ops --step pulse --label "运营脉搏"`  
> 再把测试复制到：
>
> - `src/pages/ops-pulse/OpsPulsePage.test.tsx`
> - `src/pages/ops-pulse/OpsPulsePage.stories.tsx`
> - `src/mocks/mvp-city.step5.test.ts`（勿覆盖既有 `mvp-city.test.ts` / `mvp-city.step4.test.ts`）
>
> `create:module` 会生成 `StudioPulsePage.lazy.tsx`。Dev **必须改名为** `OpsPulsePage.lazy.tsx` 并同步 router lazy import。  
> **layoutId 必须改为 `city`**（复用 `CityShellLayout`，路径 `/city/pulse`）。**禁止**新建 `layout/modules/ops`。  
> **复用** `useMvpCityCatalog` + `GET /v1/mvp-city/catalog`。create:module 占位 handler `/v1/ops/pulse` **不要**当业务真源，也勿往 handler 内联卡点文案。  
> 处理态：页面本地 state 即可（从 catalog.ops 拷贝后改）；**不要**原地污染共享 `mvpCityCatalog`（测试会串味）。  
> 不做 asset-hub / workbench / 默认路由。外呼无真网关。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-02 | 卡点协同 | RTL | 四卡：卡点 / 通知 / 外呼 / 警告；字段对齐 §8.4 |
| M-02 | 可点处理 | RTL | 处理/记录/处置后 Mock 状态变为已处理/已呼/已读/已处置 |
| M-07 | 全节点模拟 AI | RTL | AiCoach `nodeId=ops-pulse`，建议「先打给谁」 |
| M-08 | 数据唯一真源 | RTL + e2e | 字段来自 `mvp-city` ops；页面不内联「灯塔鞋业」 |
| W-04 | 冒烟 | vitest / e2e | 先红后绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step5-ops-pulse-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/pages/ops-pulse src/mocks/mvp-city.step5.test.ts
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T5-00 | AI 脚本 | `listAiScripts()` 含 `nodeId: "ops-pulse"` |
| T5-01 | 四卡字段 | 卡点/通知/外呼/警告 region；字段取自 catalog.ops |
| T5-02 | 卡点处理 | 点「处理」→ 该卡点出现「已处理」 |
| T5-03 | 外呼记录 | 初始「待呼」；点「记录」→「已呼」 |
| T5-04 | AI 先打给谁 | AiCoach 旁白/建议来自 ops-pulse 脚本 +「采纳」 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 5 | ✅ 不做资产中枢、不改默认路由 |
| 不改业务实现（本回合） | ✅ 只写测试 |
| 无新 sector | ✅ `pages/ops-pulse` 在已有 pages 内；壳复用 city |
| test.ok | 功能级已 stamp |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// pages/ops-pulse/OpsPulsePage.lazy.tsx
export default function OpsPulsePage()
// 只走 useMvpCityCatalog()；禁直引 functions / RQ
// 四卡 role="region" aria-label：卡点 · 通知 · 外呼 · 警告
// 条目 role="article"；卡点 aria-label=node；外呼 aria-label=target
// 按钮：卡点「处理」· 通知「处理」· 外呼「记录」· 警告「处置」
// <AiCoach nodeId="ops-pulse" ... />

// mocks/mvp-city/ai-scripts.ts 增补 nodeId: "ops-pulse"
// suggestion 须含「先打给」且能对上 outbound[0].target（张工）

// router：name ops.pulse · moduleId ops-pulse · layoutId city · path pulse
// → /city/pulse
```

无障碍：region 名用中文「卡点」等，勿用英文 tab 内部 id 当唯一可访问名。  
外呼对象含括号，测试用 `getByText(target)`，禁止 `new RegExp(target)`。
