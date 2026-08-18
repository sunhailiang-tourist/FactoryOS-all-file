# test-1546-step6-asset-hub

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：6 — 资产中枢（沉淀/管理/复用）
- **模式**：WebTest · failing first
- **命名**：`test-1546-step6-asset-hub.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1546-step6-asset-hub.md` | 本文件 | Test 计划 |
| `e2e/step6-asset-hub-contracts.spec.ts` | 新增 · **先红（可跑）** | 模块/层界/脚本哨兵 |
| `test/pending-src/AssetHubPage.test.tsx` | 新增 · 待复制 | §8.5 包列表 + 摘要 + 复用向导 |
| `test/pending-src/AssetHubPage.stories.tsx` | 新增 · 待复制 | Storybook |
| `test/pending-src/mvp-city.step6.test.ts` | 新增 · 待复制 | `asset-hub` AI 脚本 |

> **门禁说明**：无 Step 6 `code.ok`，Vitest/stories 先落 `pending-src/`。  
> 用户 `可以开始` → `./scripts/web_gate start --step 6` 后，**先**  
> `pnpm create:module --domain asset --step hub --label "资产中枢"`  
> 再把测试复制到：
>
> - `src/pages/asset-hub/AssetHubPage.test.tsx`
> - `src/pages/asset-hub/AssetHubPage.stories.tsx`
> - `src/mocks/mvp-city.step6.test.ts`（勿覆盖既有 mvp-city*.test.ts）
>
> `create:module` 会生成 `StudioHubPage.lazy.tsx`。Dev **必须改名为** `AssetHubPage.lazy.tsx` 并同步 router lazy import。  
> **layoutId 必须改为 `city`**（复用 `CityShellLayout`，路径 `/city/hub`）。**禁止**新建 `layout/modules/asset`。  
> **复用** `useMvpCityCatalog`。占位 `/v1/asset/hub` **不要**当业务真源；`handlers/index` 勿再留未聚合 import。  
> 向导态用页面本地 state。不实现真 Package JSON 下载。不做 workbench / 默认路由。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-02 · §8.5 | 资产包列表 | RTL | 包名 · 版本 · 含系统 · 来源租户 · 复用 CTA |
| M-02 | 内容摘要 | RTL | 「查看摘要」展示包内系统 |
| M-02 | 复用向导 | RTL | 选包 → 差量确认 → 完成（目标租户来自 catalog） |
| M-07 | 模拟 AI | RTL | AiCoach `nodeId=asset-hub` |
| M-08 | 数据唯一真源 | RTL + e2e | 字段来自 catalog.assets/tenants；页面不内联「灯塔鞋业」 |
| W-04 | 冒烟 | vitest / e2e | 先红后绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step6-asset-hub-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/pages/asset-hub src/mocks/mvp-city.step6.test.ts
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T6-00 | AI 脚本 | `nodeId: "asset-hub"` 且 suggestion 含「复用」 |
| T6-01 | 包卡片字段 | article=包名；版本/系统/来源租户名（catalog 查找，禁止正则租户名） |
| T6-02 | 查看摘要 | 「查看摘要」后出现「内容摘要」与包内系统 |
| T6-03 | 复用三步 | 「复用到新租户」→ 选包 → 下一步 → 差量确认（目标租户名）→ 确认 → 完成 |
| T6-04 | AiCoach | `data-node-id=asset-hub` +「采纳」 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 6 | ✅ 不做工作台、不改默认路由 |
| 不改业务实现（本回合） | ✅ 只写测试 |
| 无新 sector | ✅ `pages/asset-hub` 在已有 pages 内；壳复用 city |
| test.ok | 功能级已 stamp |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// pages/asset-hub/AssetHubPage.lazy.tsx
export default function AssetHubPage()
// 只走 useMvpCityCatalog()；禁直引 functions / RQ
// 包卡片 role="article" aria-label=pack.name
// 来源租户：catalog.tenants.find(id === pack.sourceTenantId).name（勿写死字面量）
// 按钮：「查看摘要」·「复用到新租户」
// 向导 role="region" name=/复用向导/
//   步文案必须含：选包 · 差量确认 · 完成
//   差量步展示目标租户（tenant-multi-five 的 name）
// <AiCoach nodeId="asset-hub" ... />

// mocks/mvp-city/ai-scripts.ts 增补 nodeId: "asset-hub"

// router：name asset.hub · moduleId asset-hub · layoutId city · path hub
// → /city/hub
```

租户名含 `+` / 括号：测试用 `getByText(name)`，禁止 `new RegExp(name)`。
