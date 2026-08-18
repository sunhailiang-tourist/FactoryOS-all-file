# test-1636-step8-city-polish

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：8 — 联通打磨与验收盘
- **模式**：WebTest · failing first
- **命名**：`test-1636-step8-city-polish.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1636-step8-city-polish.md` | 本文件 | Test 计划 |
| `e2e/step8-city-polish-contracts.spec.ts` | 新增 · **先红（可跑）** | 默认路由 / 故事线 / 壳导航哨兵 |
| `e2e/city-shell.spec.ts` | 新增 · **先红（可跑）** | W-06 城市场景 Playwright |
| `e2e/shell.spec.ts` | 默认 `/` 期望改为 `/city` | 与 Step8 默认路由对齐（现应红） |
| `test/pending-src/CityShellLayout.step8.test.tsx` | 新增 · 待复制 | 城市导航 + 平台管理跳转 |
| `test/pending-src/CityHomePage.step8.test.tsx` | 新增 · 待复制 | 四象限可连点 |

> **门禁说明**：无 Step 8 `code.ok`，Vitest 先落 `pending-src/`。  
> 用户 `可以开始` → `./scripts/web_gate start --step 8` 后复制到：
>
> - `src/layout/modules/city/CityShellLayout.step8.test.tsx`（**勿覆盖**既有 `CityShellLayout.test.tsx`）
> - `src/pages/city-home/CityHomePage.step8.test.tsx`（**勿覆盖**既有 `CityHomePage.test.tsx`）
>
> **禁止** `create:module`（本 Step 无新模块）。  
> **禁止**新建 layout 壳。不改 Studio 六步名序。  
> 不写 H5。聊天/工作台行为已在 Step7，本 Step 只做联通。  
> `activate.sh` / `pnpm check` 在实现转绿后由 Dev 跑（W-00），本回合只写失败测试。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| W-06 | 默认进城市 | e2e + 源码 | `/` → `/city`；`/city` 即城市首页 |
| M-02 | 故事线可连点 | RTL + e2e | 首页象限 → 脉搏/资产/接入；壳导航可达主路径 |
| M-01 | 端切换落地 | RTL | 「平台管理」进 `/platform/tenants` |
| M-07 | AI 已挂关键页 | 源码（不回归） | 既有页保持 AiCoach / GuideBar（本 Step 不拆） |
| M-09 | 无 H5 | 范围 | 仅 web-admin |
| W-00 | activate | Dev 转绿后 | `./scripts/activate.sh` 全绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step8-city-polish-contracts.spec.ts e2e/city-shell.spec.ts e2e/shell.spec.ts
# 当前应红（默认仍 /studio；无城市导航；首页象限不可点）
# code.ok 并复制 pending-src 后：
pnpm vitest run src/layout/modules/city/CityShellLayout.step8.test.tsx src/pages/city-home/CityHomePage.step8.test.tsx
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T8-00 | 默认 `/city` | `browser-router` `Navigate to="/city"`；city-home `index: true` |
| T8-01 | 壳导航 | `CityShellLayout` 含 `role="navigation"` name=/城市导航/；链接 首页·脉搏·资产·工作台·接入 |
| T8-02 | 平台管理落地 | 点「平台管理」→ `/platform/tenants`（源码含该 path） |
| T8-03 | 象限连点 | 运行脉搏 → `/city/pulse`；资产 → `/city/hub`；接入健康 → `/studio/connect` |
| T8-04 | W-06 冒烟 | Playwright：`/` 进城市首页；主路径 heading 可见 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 8 | ✅ 默认路由 + 连点 + e2e/activate；不新开模块 |
| 不改业务实现（本回合） | ✅ 只写测试 |
| 无新 sector | ✅ |
| test.ok | 功能级已 stamp；本 Step 不重盖 |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// router/browser-router.tsx
<Route path="/" element={<Navigate to="/city" replace />} />

// router/modules/city-home/registry.ts
index: true          // /city 即城市首页
path: "home"         // 保留 /city/home（平台「进入」仍可用）

// layout/modules/city/CityShellLayout.tsx
// <nav aria-label="城市导航"> 内 Link：
//   首页 → /city 或 /city/home
//   脉搏 → /city/pulse
//   资产 → /city/hub
//   工作台 → /city/workbench
//   接入 → /studio/connect
// 点「平台管理」：setSurface("platform") 且 navigate("/platform/tenants")
// 点「当前租户」：setSurface("tenant") 且 navigate("/city") 或 /city/home

// pages/city-home/CityHomePage.lazy.tsx
// 四象限内必须有 Link（禁止只展示不可点）：
//   接入健康 → /studio/connect
//   运行脉搏 → /city/pulse
//   资产 → /city/hub
// 仍只走 useMvpCityCatalog；禁 functions/RQ；禁内联「灯塔鞋业」
```

Playwright（`e2e/city-shell.spec.ts` · `e2e/shell.spec.ts`）须 `page.route("**/v1/mvp-city/catalog")`，因 e2e `VITE_MSW=0`。

转绿后 Dev 跑：`pnpm check` · `./scripts/activate.sh`（注意 size-limit，保持 lazy）。
