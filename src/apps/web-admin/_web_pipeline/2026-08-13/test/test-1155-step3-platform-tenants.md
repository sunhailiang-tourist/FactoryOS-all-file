# test-1155-step3-platform-tenants

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：3 — 平台管租户
- **模式**：WebTest · failing first
- **命名**：`test-1155-step3-platform-tenants.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1155-step3-platform-tenants.md` | 本文件 | Test 计划 |
| `e2e/step3-platform-tenants-contracts.spec.ts` | 新增 · **先红** | 源码/层界哨兵 |
| `test/pending-src/PlatformTenantsPage.test.tsx` | 新增 · 待复制 | §8.2 卡片 + 进入租户 RTL |
| `test/pending-src/PlatformTenantsPage.stories.tsx` | 新增 · 待复制 | Storybook 可视化 |

> **门禁说明**：无 Step 3 `code.ok`，Vitest/stories 先落 `pending-src/`。  
> 用户 `可以开始` → `./scripts/web_gate start --step 3` 后，**先**  
> `pnpm create:module --domain platform --step tenants --label "平台租户"`  
> 再把测试复制到：
>
> - `src/pages/platform-tenants/PlatformTenantsPage.test.tsx`
> - `src/pages/platform-tenants/PlatformTenantsPage.stories.tsx`
>
> `create:module` 会生成 `StudioTenantsPage.lazy.tsx`。Dev **必须改名为** `PlatformTenantsPage.lazy.tsx` 并同步 router lazy import。  
> **复用** Step2 `useMvpCityCatalog` + `GET /v1/mvp-city/catalog`；禁止新内联假数据 handler。  
> `layoutId=platform`（Step2 已有 PlatformShellLayout）。不做 ops-pulse / 默认路由。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-01 | 平台管租户入口 | RTL | 超管在平台壳看到租户卡片列表 |
| M-08 | 数据唯一真源 | RTL + e2e | 卡片字段来自 `mvp-city` tenants；页面不内联租户名 |
| §8.2 | 卡片字段 | RTL | 租户名 · 系统数 · Overlay 路径标签 · 影子/开写 · 进入 |
| M-01 | 进入租户 | RTL | 点「进入」→ `tenantId` + `surface=tenant` + 路由 `/city/home` |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step3-platform-tenants-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/pages/platform-tenants
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T3-01 | 双租户卡片 | 灯塔鞋业（系统数 2）+ 华东智造（系统数 5） |
| T3-02 | Overlay / 影子 / 开写 | 双系统 Overlay+影子；五系统 Overlay+开写 |
| T3-03 | 进入租户切 city | 点灯塔「进入」→ tenantId=duo · surface=tenant · pathname `/city/home` |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 3 | ✅ |
| 不改业务实现 | ✅ |
| 无新 sector | ✅ `pages/platform-tenants` 在已有 pages 内 |
| test.ok | 功能级已 stamp |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// pages/platform-tenants/PlatformTenantsPage.lazy.tsx
export default function PlatformTenantsPage()
// 只走 useMvpCityCatalog()；禁直引 functions / RQ
// 进入：setTenantId + setSurface("tenant") + navigate("/city/home")

// router：name city 对标 platform.tenants · path tenants · layoutId platform
```

无障碍：每张卡 `role="article"` + `aria-label`=租户名；主按钮 name `/进入/`。  
租户名含 `+`，测试用 `getByText(name)` 禁止 `new RegExp(name)`。
