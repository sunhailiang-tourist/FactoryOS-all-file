# plan-0915-ax-os-视觉与登录复刻

- **类型**：新功能（视觉体系 + 登录入口）
- **材料准入**：`materials-0915-ax-os-视觉与登录复刻.md`

## 元信息

| 项 | 值 |
|----|-----|
| 日期 | 2026-08-18 |
| 目标 | 登录 1:1 复刻 Make `PageLogin`；全站暗色五域壳；首页层次化 |
| module-id | `auth-login`（已 create:module）· 复用 city/platform/studio 页 |
| AC | V-01～V-05 |
| 边界 | 仅 web-admin · MUI 视觉复刻 · 不引入 Tailwind 运行时 |
| 结构 | 新增 layout domain `auth`（现有 `layout/modules/` 内） |

## 2. 需求与 AC

| AC | Step |
|----|------|
| V-01 登录 1:1 | 1 |
| V-02 登录后分端 | 1 |
| V-03 五域侧栏 | 2 |
| V-04 首页层次 | 3 |
| V-05 harness/check | 3 |

## 3. 红线

| 红线 | 本需求 |
|------|--------|
| R-WEB-02 无越权 | 不写 server / h5 |
| R-WEB-03 结构 | 不增删 12 sector；auth 落在 layout/modules |
| R-WEB-04 层界 | 登录可本地映射角色；不直引 RQ |
| Studio 六步名 | 不改 |

## 4. Step 总览

| Step | 名称 | 路径 | 验收盘 |
|------|------|------|--------|
| 1 | 登录 1:1 | `pages/auth-login` · `layout/modules/auth` · `/`→`/login` | RTL + 源码哨兵 |
| 2 | 五域 Ax 壳 | `components/ax-shell` · city/platform/studio 共用 | RTL 导航 |
| 3 | 首页层次 + 打磨 | `CityHomePage` KPI/待办；e2e `/login` | activate |

## 6. Step 列表

### Step 1 — 登录页 1:1

- **功能**：桌面 3:2 画布：左 `LoginFormCard`（Logo、Ax OS、智能中枢系统、三字段、渐变登录钮）+ 右 `HubDiagram`；窄屏仅表单。提交后写 `mvp-session` 并 `navigate`。
- **真源**：Make `App.tsx` L709–867、L454–707，**禁止**用 `login.html` 替换。
- **路径**：`pages/auth-login` · `layout/modules/auth` · `router/browser-router` `/`→`/login`
- **验收**：RTL V-01/V-02 · vitest AuthLoginPage · 源码哨兵含 HubDiagram
- **风险**：SVG 滤镜/动画需保留，否则不像定稿。

### Step 2 — 五域壳

- **功能**：左 256px 暗色侧栏 + 顶栏（标题 / 系统正常 / 钟）。五域：制造全景 `/city` · 产业连接 `/studio/connect` · 资产与复制 `/city/hub` · 运营与合规 `/city/pulse` · 平台治理 `/platform/tenants`。
- **路径**：`components/ax-shell` · city/platform/studio layout
- **验收**：RTL 五域导航 · harness 无 Tailwind 运行时
- **风险**：Studio 六步改为页内引导，不再当全局导航。

### Step 3 — 首页层次

- **功能**：四 KPI + 待办 + 活动时间线（对齐 `PageOverview`，数据仍 catalog）。
- **路径**：`pages/city-home/CityHomePage.lazy.tsx` · e2e `/login`
- **验收**：V-04 · V-05 · `pnpm check` · e2e `/`→登录。

## 确认项

- [ ] 无 FactoryOS 越权写
- [ ] layout `auth` 已说明（现有 sector 内新 domain）
- [ ] 登录真源 = Make `PageLogin` 而非 `login.html`

## 用户确认

请审阅。同意后依次发送：

1. **`材料已齐`**
2. **`确认规划`**
3. WebTest 先红后 **`可以开始`**
