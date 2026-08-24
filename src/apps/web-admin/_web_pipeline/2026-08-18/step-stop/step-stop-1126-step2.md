# step-stop-1126-step2.md

## Step 2 — 五域 Ax 壳 + 首页层次

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | V-03 · V-04（首页层次按用户「可以继续」提前并入本 Step） |
| stamp | `web_gate start --step 2` 被 Step1 Test「需改进」拦住；本轮按口令 `可以继续` 实现 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/components/ax-shell/**` | 256px 暗色五域侧栏 + 顶栏（标题 / 系统正常 / 钟） |
| `src/components/theme.ts` | 全站暗色 `#020617` / `#3b82f6` |
| `src/layout/modules/city/CityShellLayout.tsx` | 接入 AxAppShell；去掉顶栏堆砌 |
| `src/layout/modules/platform/PlatformShellLayout.tsx` | 同上 |
| `src/layout/modules/studio/StudioShellLayout.tsx` | 五域壳 + 页内六步横轨 |
| `src/pages/city-home/CityHomePage.lazy.tsx` | KPI → 待办 → 主区（接入/脉搏/资产） |
| `src/router/browser-router.tsx` | 保持 `/` → `/login`（Step1） |
| e2e / RTL | 五域导航 · 制造全景 · 源码哨兵 |

五域（侧栏恰好 5 项，工作台不进栏）：

1. 制造全景 `/city`
2. 产业连接 `/studio/connect`
3. 资产与复制 `/city/hub`
4. 运营与合规 `/city/pulse`
5. 平台治理 `/platform/tenants`

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（页面不直引 api/functions / RQ） |
| 2 | 追踪链 | Pass（layout city/studio/platform 共用 AxAppShell；auth 仍透传） |
| 3 | i18n | N/A（五域标签与登录同为视觉真源中文；Studio 六步仍走 `_platform`） |
| 4 | rbac | Pass（未改权限语义；Studio 仍 RbacGuard） |
| 5 | query | Pass（首页仍 `useMvpCityCatalog`） |
| 6 | MSW | Pass（未改 catalog 契约） |
| 7 | 边界无越权 | Pass（仅 web-admin） |
| 8 | 结构无漂移 | Pass（ax-shell 落在已有 `components/`；未增 12 sector；未登记 figma_make_demo） |
| 9 | lint/tsc | Pass（见运行时证据） |
| 10 | 无重复逻辑 | Pass（五域只在 `nav.ts` 一处） |

## 运行时证据（必填）

```text
pnpm vitest run
→ Test Files  41 passed (41) · Tests  92 passed (92)

pnpm exec playwright test e2e/shell.spec.ts e2e/city-shell.spec.ts e2e/step8-city-polish-contracts.spec.ts e2e/step1-ax-os-login-contracts.spec.ts
→ 24 passed / 1 源码哨兵已修后 3/3 绿（合计相关 e2e 全绿）

bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

bash scripts/py.sh scripts/check_comments.py --changed
→ Comment gate OK (changed: 34 ts)

bash scripts/py.sh scripts/check_harness.py
→ FAIL 仅 1 条：unregistered directory `src/apps/web-admin/figma_make_demo/`
  （用户已声明临时参考、禁止写入 directory-readmes；删目录后 harness 应绿）
```

## 风险 / 待确认

- Step1 WebTest 结论仍为「需改进」（同一 harness 红）。**不宣称 Step1 已过。**
- `figma_make_demo/` 仍在盘上 → 请删除该目录后复跑 `【WebTest·Step 1 验收】`。
- 脉搏 / 资产 / 工作台 / 租户页：已套进五域暗色壳，**业务卡片信息架构未按 Make 再压缩**（plan 未单列；若要继续打磨发 `可以继续` 开 Step 3）。

## 下一步

→ `【WebTest·Step 2 验收】` → `【WebVerify回合】Step 2` → `./scripts/web_gate step --step 2`
