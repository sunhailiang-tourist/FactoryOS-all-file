# Step 1 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-18/plan/plan-0915-ax-os-视觉与登录复刻.md` · Step 1
- **对照 test-plan**：`_web_pipeline/2026-08-18/test/test-1030-step1-ax-os-login.md`
- **对照 step-stop**：`_web_pipeline/2026-08-18/step-stop/step-stop-1044-step1.md`
- **命名**：`test-1050-step1-regression.md`
- **口令**：`【WebTest·Step 1 验收】`
- **日期**：2026-08-18

本回合**独立复跑**，不采信 step-stop 自报绿。

前置 stamp：`materials.ok` · `plan.ok` · `test.ok` · `code.ok`（step=1）均在。

## 1. git diff 改动面（本 Step）

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `pages/auth-login/AuthLoginPage.lazy.tsx` | 3:2 左卡右拓扑 / 窄屏仅表单 | `pages/auth-login` | 同左；含 HubDiagram + LoginFormCard | PASS |
| `pages/auth-login/components/LoginFormCard.tsx` | Logo · Ax OS · 智能中枢 · 三字段 · 登录钮 | Make PageLogin 表单 | placeholder 企业账号/密码/租户 ID | PASS |
| `pages/auth-login/components/HubDiagram.tsx` | ERP/MES/WMS/PLM/OA SVG | 桌面右侧拓扑 | `data-testid=ax-hub-diagram` · `DATA  HUB` | PASS |
| `pages/auth-login/resolveLoginDestination.ts` | admin→平台；其余→城市 | V-02 | `platform_admin`/`/platform/tenants`；`integrator`/`/city` | PASS |
| `layout/modules/auth/**` | 登录透传壳 | 现有 `layout/modules/` 内 domain | `pathPrefix=/login` | PASS |
| `router/browser-router.tsx` | `/` → `/login` | 同左 | `Navigate to="/login"` | PASS |
| `e2e/shell.spec.ts` · `city-shell.spec.ts` | `/` 不再进 `/city` | Step1 默认登录；城市仍 `/city` | `/`→`/login`；T8-04 改为直开 `/city` | PASS |
| `figma_make_demo/` | 材料目录（未登记） | 非本 Step 实现路径 | harness 未登记 | **FAIL**（见 §2） |
| Tailwind 运行时 | 禁止 | 不引入 | auth-login 无 tailwind | PASS |
| 第三 layout sector / H5 | 禁止 | 不增 12 sector | auth 落在已有 layout/modules | PASS |

无越权写 `server/` · `h5-worker`。无 `login.html` 作终稿 import。pages 不直引 `@/api/functions` / RQ。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| V-01 | 品牌、三字段、登录钮 | RTL `AuthLoginPage` · main「Ax OS 登录」· heading「智能中枢系统」· placeholder 三字段 · 登录钮 | PASS |
| V-01 | 桌面 HubDiagram | RTL `getByTestId("ax-hub-diagram")` + img `/intelligence hub/i` | PASS |
| V-01 | auth 壳透传、无城市导航 | RTL AuthShellLayout 2 条 | PASS |
| V-01 | 源码含 HubDiagram；非 login.html 终稿；`/`→`/login` | e2e 哨兵 2 条 | PASS |
| V-02 | `admin` → `platform_admin` + `/platform/tenants` | RTL | PASS |
| V-02 | 其它账号 → `integrator` + `/city` | RTL `advisor` | PASS |
| V-02 | `resolveLoginDestination` 映射 | RTL + e2e 哨兵 | PASS |
| 层界 | pages 禁 functions/RQ | grep + e2e 哨兵 | PASS |
| 验收盘 | boundary | `bash scripts/py.sh scripts/check_boundary_lock.py` | PASS |
| 验收盘 | harness | `bash scripts/py.sh scripts/check_harness.py` | **FAIL** |

### 运行时证据（2026-08-18 10:49～10:50 独立复跑）

```text
$ pnpm vitest run src/pages/auth-login/AuthLoginPage.test.tsx src/layout/modules/auth/AuthShellLayout.test.tsx
→ Test Files  2 passed (2)
→ Tests  7 passed (7)

$ pnpm exec playwright test e2e/step1-ax-os-login-contracts.spec.ts
→ 3 passed (1.6s)

$ bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ bash scripts/py.sh scripts/check_harness.py
→ FAIL: unregistered directory `src/apps/web-admin/figma_make_demo/`
  — 须用户确认后写入 contracts/directory-readmes.yaml
```

V-03 / V-04 / V-05 属 Step 2 / Step 3，本 Step 不验收。

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | 登录本地映射；不直引 functions/RQ；分端只在 `resolveLoginDestination` | PASS |
| 红线 | R-WEB-02/03/04 本步业务路径未越权；R-WEB-10 harness 未绿不可宣称通过 | 见结论 |
| 真源 | Make PageLogin 组件拆分，非 `login.html` | PASS |
| 模块治理 | `create:module` auth-login；layout domain `auth`；i18n/rbac/store 已登记 | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| V-01 品牌三字段 | V-01 | RTL 可见 Ax OS / 智能中枢 / 三字段 / 登录 | PASS |
| V-01 HubDiagram | V-01 | RTL 桌面拓扑 | PASS |
| T1-layout | V-01 | pathPrefix=/login；无城市导航 | PASS |
| e2e 落盘哨兵 | V-01 | AuthLoginPage / HubDiagram / layout auth | PASS |
| e2e 默认路由 | V-01 | `/login`；禁止 login.html 终稿 | PASS |
| V-02 admin | V-02 | platform_admin · `/platform/tenants` | PASS |
| V-02 其它 | V-02 | integrator · `/city` | PASS |
| e2e 分端哨兵 | V-02 | resolveLoginDestination 源码 | PASS |
| harness | V-05 延期 Step3；本 Step 验收盘仍跑 | `figma_make_demo/` 未登记 | **FAIL** |

## 5. 架构与代码质量评估（本 Step）

登录拆成表单卡 + HubDiagram + 分端函数，落位与 plan 一致。无 Tailwind。Studio 六步名序未改。五域壳 / 首页层次未做（属 Step 2/3）。

## 6. 结论

**结论：需改进**

- **V-01 · V-02 行为与源码哨兵已绿**（vitest 7 · e2e 3 · boundary OK）。
- **harness 红**：`src/apps/web-admin/figma_make_demo/` 未写入 `contracts/directory-readmes.yaml`。R-WEB-10：boundary + harness 未绿 **禁止宣称通过**。Verify 亦要求 harness 绿，故本 Step **不进入**「通过 → WebVerify」。

可执行项（择一）：

1. 用户发送 **`确认结构变更`** → Dev 将 `figma_make_demo/` 登记进 `contracts/directory-readmes.yaml`（及仓级结构快照若门禁要求）→ 再发 **`【WebTest·Step 1 验收】`** 复验 harness。
2. 若坚持不登记该目录：移出/不提交 `figma_make_demo/`，使 harness 不再扫描到未登记目录 → 复验。

本 Agent **不**改业务实现、**不**写 `contracts/`、**不**替发「可以继续」。
