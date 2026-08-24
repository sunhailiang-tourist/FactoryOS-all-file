# materials-0915-ax-os-视觉与登录复刻

> 新功能 · 管理端视觉体系对齐 Figma Make「AI Manufacturing System Design」  
> 用户确认 `材料已齐` 后执行：  
> `./scripts/web_gate materials --materials _web_pipeline/2026-08-18/plan/materials-0915-ax-os-视觉与登录复刻.md`

## 1. 功能需求文案

### 问题（现状）

当前 web-admin MVP 能跑通故事，但 **不是 B 端产品形态**：

- **无登录页**，`/` 直进城市首页，没有「进入系统」的仪式与角色区分
- **顶栏堆按钮**（平台管理 / 当前租户 / 角色 / AI）+ 一行文字链导航，信息架构扁平、随意
- **三套壳互抢**：`/city` 顶栏、`/studio` 六步侧栏、`/platform` 又一套顶栏，用户不知道自己在哪条业务线上
- **首页四象限**是等权卡片，没有主路径、没有待办优先级，不像经营驾驶舱

### 目标

做成 **AI 时代 B 端中枢**：进门就高级、一眼知道怎么用。

1. **登录页 1:1 复刻** Figma Make 真源 `PageLogin`（左玻璃登录卡 + 右智能中枢拓扑），**不是** 简版 `login.html` 居中卡片
2. **登录后统一五域侧栏**（制造全景 / 产业连接 / 资产与复制 / 运营与合规 / 平台治理），暗色、层级清楚
3. **内页在同一风格上更简洁**：KPI → 待办 → 主工作区，禁止再堆随机顶栏

### 设计真源（已全量阅读）

| 优先级 | 路径 | 用途 |
|--------|------|------|
| P0 | `figma_make_demo/AI Manufacturing System Design (1)/src/app/App.tsx` · `PageLogin` / `LoginFormCard` / `HubDiagram` | 登录 1:1 |
| P0 | 同上 `Sidebar` · `Topbar` · `PageOverview` | 五域壳 + 首页层次 |
| P1 | `src/imports/login.html` | 仅作早期线框，**禁止当登录终稿** |
| P1 | `src/imports/strategy.html` | 五域 IA |
| P1 | `src/styles/theme.css` | 暗色 token（#020617 / #3b82f6 / glass） |
| P2 | `docs/设计/ax-os-ui/ax-os-login-v4-smart-hub.png` | 登录定稿图 |
| — | Figma File `6o3ZIZYFEP8KwwWrQZzl0s` | Make 同源 |

### 工程约束

- 仅 `src/apps/web-admin/`；不写 H5 / 后端
- **不引入 Tailwind 为运行时框架**（WEB-01 锁 MUI）；视觉用 MUI `sx` + 内联 SVG 1:1
- Mock 仍只来自 `mocks/mvp-city/`；登录账号映射到已有 `MvpRoleId`
- 不改 Studio 六步名序

### 可测验收

| ID | 验收 |
|----|------|
| V-01 | `/` → `/login`；桌面左卡右拓扑；文案 Ax OS / 智能中枢系统 / 企业账号·密码·租户 ID / 登录 |
| V-02 | 登录成功进入五域壳（默认制造全景 `/city`；平台账号进 `/platform/tenants`） |
| V-03 | 侧栏五域可点：全景 / 连接 / 资产 / 运营 / 治理；当前项左边线高亮 |
| V-04 | 城市首页：KPI 条 + 待办 + 主区，不再是无主次四宫格 |
| V-05 | 无 H5；无新 12 sector；`pnpm check` 可绿 |

## 2. 需求资料

| 类型 | 路径 |
|------|------|
| 本轮对话 | 布局混乱、要高级简洁、从登录区分、1:1 复刻 Make |
| Figma Make 包 | `src/apps/web-admin/figma_make_demo/AI Manufacturing System Design (1)/` |
| 既有 MVP | plan-1716 功能保留，只换壳与登录 |

## 3. 补充追问

默认假设（无回复则按此）：

1. 登录账号：`admin`→平台超管；其余→租户实施顾问（可在输入框改）
2. 工作台不进五域主栏，从制造全景进入（保持侧栏 ≤5 项）
3. 不接真 SSO / 钉钉扫码（按钮可展示，点击仍走账号登录）
