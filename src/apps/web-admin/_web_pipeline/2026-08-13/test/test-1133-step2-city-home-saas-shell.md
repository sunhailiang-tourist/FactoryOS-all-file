# test-1133-step2-city-home-saas-shell

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：2 — SaaS 壳与城市首页
- **模式**：WebTest · failing first
- **命名**：`test-1133-step2-city-home-saas-shell.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1133-step2-city-home-saas-shell.md` | 本文件 | Test 计划 |
| `e2e/step2-city-home-contracts.spec.ts` | 新增 · **先红** | 源码/层界哨兵（可执行） |
| `test/pending-src/CityHomePage.test.tsx` | 新增 · 待复制 | §8.1 四象限 + AI 今日 RTL |
| `test/pending-src/CityShellLayout.test.tsx` | 新增 · 待复制 | 顶栏端切换/角色/AI · M-01 |
| `test/pending-src/PlatformShellLayout.test.tsx` | 新增 · 待复制 | 平台端壳可区分 |
| `test/pending-src/useMvpCityCatalog.test.tsx` | 新增 · 待复制 | 页面数据走 query + MSW（M-08） |
| `test/pending-src/CityHomePage.stories.tsx` | 新增 · 待复制 | Storybook 验收盘 |

> **门禁说明**：无 Step 2 `code.ok`，禁止写 `src/**` 业务。Vitest/stories 先落 `pending-src/`。  
> 用户 `可以开始` → `./scripts/web_gate start --step 2` 后，**先** `pnpm create:module --domain city --step home --label "城市首页"`，再把测试复制到：
>
> - `src/pages/city-home/CityHomePage.test.tsx`
> - `src/pages/city-home/CityHomePage.stories.tsx`
> - `src/layout/modules/city/CityShellLayout.test.tsx`
> - `src/layout/modules/platform/PlatformShellLayout.test.tsx`
> - `src/api/query/hooks/useMvpCityCatalog.test.tsx`
>
> `create:module` 会生成 `StudioHomePage.lazy.tsx`（脚本硬编码前缀）。Dev **必须改名为** `CityHomePage.lazy.tsx` 并同步 router lazy import。  
> `platform-tenants` 列表页属 **Step 3**；本 Step 只验 M-01 入口可区分（端切换），不测租户卡片。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-01 | 平台 / 租户入口可区分 | RTL | 顶栏「平台管理」「当前租户」可点；切端后 `mvp-session.surface` 一致 |
| M-08 | 首页数据唯一真源 | RTL + query | 文案/数字来自 `mvp-city` catalog（经 query/MSW）；页面不内联租户名 |
| §8.1 | 城市首页四象限 | RTL | 接入健康 · 运行脉搏 · 资产 · AI 今日（建议+采纳） |
| W-04 | 冒烟 | vitest / e2e / stories | 先红后绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step2-city-home-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/pages/city-home src/layout/modules/city src/layout/modules/platform src/api/query/hooks/useMvpCityCatalog.test.tsx
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T2-01 | 四象限 + 钉钉/金蝶 | 接入健康含系统数与钉钉、金蝶；脉搏含卡点/警告/待外呼；资产含包名 |
| T2-02 | AI 今日采纳 | `nodeId=city-home` 脚本旁白+建议+「采纳」 |
| T2-03 | 端切换 | 点「平台管理」→ surface=platform；点「当前租户」→ tenant |
| T2-04 | 角色切换 | 顶栏可选角色；切到「业务负责人」→ role=business_owner |
| T2-05 | layout 登记 | `getLayoutById("city")` prefix `/city`；`platform` prefix `/platform` |
| T2-06 | catalog query | `useMvpCityCatalog` 成功且含双系统租户 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 2 | ✅（不做 platform-tenants 列表、不改默认路由） |
| 不改业务实现 | ✅ |
| 无越权 / 无新 sector | ✅ layout/pages 在已有 sector 内扩展 |
| test.ok | 功能级已 stamp（Step 1）；本文件为 Step 2 先红清单 |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// pages/city-home/CityHomePage.lazy.tsx
export default function CityHomePage()

// layout/modules/city
export function CityShellLayout() // Outlet + 顶栏
export const LAYOUT_MODULE_ENTRIES // { id: "city", pathPrefix: "/city", component: CityShellLayout }

// layout/modules/platform
export function PlatformShellLayout()
export const LAYOUT_MODULE_ENTRIES // { id: "platform", pathPrefix: "/platform", component: PlatformShellLayout }

// api/query/hooks/useMvpCityCatalog.ts  — pages 只走此 hook（禁直引 functions / RQ）
export function useMvpCityCatalog() // GET /v1/mvp-city/catalog（已有 MSW，禁止再内联假数据）

// 无障碍约定（测试按此查）
// 端切换：button「平台管理」·「当前租户」（aria-pressed）
// 角色：combobox name=/角色/
// AI 入口：button name=/AI/
```

四象限用 `role="region"` + `aria-label`（或 `aria-labelledby`）：`接入健康` · `运行脉搏` · `资产` · `AI 今日`。
默认会话（Step 1 store）：surface=tenant · role=integrator · tenantId=`tenant-duo-dingtalk-kingdee`
