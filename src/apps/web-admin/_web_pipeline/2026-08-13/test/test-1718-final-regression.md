# 终轮全量回归 · WebTest 兜底验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`（Step 1～8 全量）
- **对照材料**：`_web_pipeline/2026-08-13/plan/materials-1649-mvp-闭环演示前端.md`
- **命名**：`test-1718-final-regression.md`
- **口令**：`【WebTest·终轮回归】`
- **日期**：2026-08-17
- **验收盘**：WEB 独立（`activate.sh` / `web_gate` / vitest / Playwright）；**非** pytest / **非** `./scripts/gate`

本回合**独立复跑**，不采信各 Step step-stop / Test / Verify 自报绿。

## 0. Stamp / 链状态（终轮观察）

| Stamp | 状态 |
|-------|------|
| `materials.ok` | 在 |
| `plan.ok` | 在 |
| `test.ok` | 在（功能级，Step1 打；终轮不重打） |
| `code.ok` | **不在**（`web_gate step` 后作废；或 Step8 `web_gate step --step 8` 尚未跑） |

workflow 在终轮前为 `AWAITING_GATE` / WebVerify Step8 PASS（`verify-1709`）。终轮不替代 `web_gate step --step 8`；提交前若该命令未跑，请补跑。

WEB CLI **无** `web_gate delivery` 子命令（仅 `materials|plan|test|start|step|harness-eval|harness-gc`）。终轮盘真源是 **`./scripts/activate.sh` 全绿**，其后用户发 **`可以提交`**。

## 1. 本轮 git 改动面（web-admin · 相对工作区）

排除 `dist/` · `storybook-static/` · `pending-src/`。无越权写 `src/server` / `src/apps/h5-worker` / FactoryOS 契约。无 12 sector 增删。Studio 六步名序未改。

| 路径 | 变更 | plan Step | 落位合理 |
|------|------|-----------|----------|
| `src/mocks/mvp-city/**` · `handlers/mvp-city.ts` | 城市 Mock SSOT + catalog GET | 1 | 是 |
| `src/components/ai-coach/**` · `store/modules/mvp-session/` | 全节点 AI 旁白 · 角色/端会话 | 1 | 是 |
| `layout/modules/{city,platform}` · `pages/city-home` | SaaS 双壳 + 四象限首页 | 2 | 是 |
| `pages/platform-tenants` | 租户卡片 / 进入租户 | 3 | 是 |
| `pages/studio-*` + `studio-guide` | 六步引导条 + 双系统/五系统模板 | 4 | 是（只加引导层） |
| `pages/ops-pulse` | 卡点/通知/外呼/警告 | 5 | 是 |
| `pages/asset-hub` | 资产包 + 复用向导 | 6 | 是 |
| `pages/city-workbench` · `mocks/mvp-city/chains.ts` | 按钮/聊天/多模态 | 7 | 是（create:module 名 `city-workbench`） |
| `router/browser-router.tsx` · `e2e/city-shell.spec.ts` | 默认 `/city` · 故事线 e2e | 8 | 是 |
| `api/query/hooks/useMvpCityCatalog.ts` | Query + MSW | 2·8 · W-02 | 是 |
| `scripts/check_harness.py` · `py.sh` · `web_gate_cli.py` | 门禁适配 query 层 / py 发现 | 工程 | 是（L4 已 eval） |
| 新 layout 第三套 / H5 | 禁止 | — | **未做** |

## 2. 新增功能正确性（plan AC 全量）

| AC ID | Step | 业务验收 | 证据（本回合命令） | 结果 |
|-------|------|----------|-------------------|------|
| M-01 | 2·3·8 | 平台管理 / 当前租户 / 职能可区分；平台→租户页 | RTL CityShell + PlatformTenants；Playwright city-shell | PASS |
| M-02 | 4～6·8 | 接入→打通→脉搏→资产→复用可连点 | Studio 引导 + OpsPulse + AssetHub + 壳导航/象限 Link | PASS |
| M-03 | 7 | 四职能各 ≥1 链按钮跑通 | `CityWorkbenchPage.test` T7-01 `it.each` 4 角色 | PASS |
| M-04 | 7 | 聊天发起 → 确认卡 → 执行 | T7-02 | PASS |
| M-05 | 7 | 多模态入口模拟 | T7-03：语音/扫码/拍照可见；语音可确认 | PASS |
| M-06 | 4 | 接入每步降智引导 + AI | `studio-steps.guide.test` T4-01 六步 | PASS |
| M-07 | 1·4·5·6·7 | 主路径全节点模拟 AI | ai-scripts 含 connect～export + city-home/ops-pulse/asset-hub/workbench；各页 AiCoach | PASS |
| M-08 | 1 | Mock **仅** `src/mocks/mvp-city/` | handlers/mvp-city 只读目录；pages 不直引 functions | PASS |
| M-09 | 全 | 无 H5 独立交付 | 无 `h5-worker` 引用；仅 web-admin | PASS |
| W-00 | 8·终轮 | `./scripts/activate.sh` 可绿 | **本回合 exit 0**（含 pnpm check + boundary + harness） | PASS |
| W-00b | 工程 | Profile 真源 WEB-PROFILE | `devkit.profile.yaml` / README 指向 WEB-PROFILE | PASS |
| W-01 | 工程 | codegen 与 OpenAPI 镜像同步 | activate 内 `codegen:check` OK | PASS |
| W-02 | 1·8 | Query + MSW | `useMvpCityCatalog.test` + catalog GET | PASS |
| W-03 | 工程 | pages 禁 functions / 直引 RQ | grep pages 无命中；harness query 层界 OK | PASS |
| W-04 | 1～8 | MSW + RTL 冒烟 | vitest **38 files / 83 tests** 全绿 | PASS |
| W-05 | 工程 | 文档与 profile | `pnpm check` 全绿 | PASS |
| W-06 | 8 | Playwright 壳层覆盖新城主路由 | e2e **42 passed**（含 city-shell + `/`→`/city` + studio 存量） | PASS |
| W-07 | 工程 | size-limit | activate 内 `pnpm size:check` 过 | PASS |
| W-08 | 工程 | Storybook | activate 内 `storybook:build` 过 | PASS |
| W-09 | 存量 | 表单基座 | 本功能未改 forms；`pnpm check` 未红 | PASS（存量） |
| W-10 | 工程 | eslint sector 矩阵 | activate 内 eslint 过；boundary lock OK | PASS |
| W-11 | 工程 | Standalone 迁出仓 | 本仓 umbrella 模式；plan 未交付 | **N/A** |

§8.1～8.6 字段：各 Step 回归已按区域断言；终轮 vitest 覆盖 city-home / tenants / studio-guide / ops-pulse / asset-hub / workbench / step8 壳导航。

## 3. 存量功能回归（不影响原 Studio）

| 域 | 回归范围 | 命令 | 结果 |
|----|----------|------|------|
| 独立验收盘 | W-00 | `./scripts/activate.sh` | **exit 0** |
| 前端全盘 | codegen · tsc · eslint · vitest · build · size · e2e · storybook | activate 内 `pnpm check` | PASS |
| Studio 六步 | 标题/壳路由未改名序 | `studio-steps.smoke` + e2e `shell.spec.ts` lazy `/studio/*` | PASS |
| 边界锁 | WEB-00 | `check_boundary_lock.py` | `OK: web-admin boundary lock (static)` |
| Harness | 注册表 · 契约 · 文件头 · JSDoc · 层界 | `check_harness.py` | OK |
| L4 外环 | 改过 `check_harness.py` | `./scripts/web_gate harness-eval` | **WHE-01～10 全过（10/10）** |

### 运行时证据（2026-08-17 17:13～17:16 独立复跑）

```text
$ cd src/apps/web-admin && ./scripts/activate.sh
→ pnpm install OK
→ pnpm check：codegen OK · tsc · eslint · vitest · build · size:check · e2e 42 passed (15.5s) · storybook:build OK
→ check_boundary_lock.py → OK
→ check_harness.py → OK
→ 「web-admin DevKit 已激活」exit 0

$ pnpm vitest run
→ Test Files  38 passed (38)
→ Tests  83 passed (83)

$ ./scripts/web_gate harness-eval
→ web harness-eval 10/10 passed
```

未跑 FactoryOS `./scripts/gate delivery` / pytest（WEB 禁止）。

## 4. 代码落位与优雅性（终轮）

| 维度 | 结论 | 说明 |
|------|------|------|
| 模块边界 | PASS | 12 sector 未增删；city/platform 壳 + 既有 studio 壳三套并存；pages → query hook → functions → MSW → `mocks/mvp-city` |
| 重复逻辑 | PASS | catalog 一处 SSOT；create:module 占位 GET 未当业务真源 |
| 层界 | PASS | pages 无 `@/api/functions` / 直引 RQ |
| 与 plan 一致 | PASS | 无 H5；无第三 layout；默认 `/city`；Mock 演示未新增 OpenAPI path（R-WEB-07） |
| 注释 | PASS | harness 文件头 / export JSDoc 绿（终轮未跑 monorepo 中文注释交互 hook） |

## 5. 接口分区（终轮交付）

本功能 **不新增 OpenAPI path**（Mock 演示 · R-WEB-07）。业务 HTTP 真源如下。

### 📦 本次新增接口（MSW / 自建 functions，未进 OpenAPI）

**`GET /v1/mvp-city/catalog`**

- 入参：无 query / 无 body
- 出参：`MvpCityCatalog`（handlers 返回 `mvpCityCatalog` 全量）

```json
{
  "tenants": [
    {
      "id": "tenant-duo-dingtalk-kingdee",
      "name": "灯塔鞋业（钉钉+金蝶）",
      "systemCount": 2,
      "shadowMode": true,
      "writeApproved": false,
      "pathLabel": "Overlay · 双系统"
    },
    {
      "id": "tenant-multi-five",
      "name": "华东智造（五系统）",
      "systemCount": 5,
      "shadowMode": false,
      "writeApproved": true,
      "pathLabel": "Overlay · 五系统"
    }
  ],
  "systems": [
    {
      "id": "sys-duo-dingtalk",
      "tenantId": "tenant-duo-dingtalk-kingdee",
      "vendor": "dingtalk",
      "displayName": "钉钉",
      "status": "online"
    },
    {
      "id": "sys-duo-kingdee",
      "tenantId": "tenant-duo-dingtalk-kingdee",
      "vendor": "kingdee",
      "displayName": "金蝶云星空",
      "status": "shadow"
    },
    {
      "id": "sys-five-dingtalk",
      "tenantId": "tenant-multi-five",
      "vendor": "dingtalk",
      "displayName": "钉钉",
      "status": "online"
    },
    {
      "id": "sys-five-kingdee",
      "tenantId": "tenant-multi-five",
      "vendor": "kingdee",
      "displayName": "金蝶",
      "status": "online"
    },
    {
      "id": "sys-five-mes",
      "tenantId": "tenant-multi-five",
      "vendor": "mes",
      "displayName": "MES",
      "status": "online"
    },
    {
      "id": "sys-five-wms",
      "tenantId": "tenant-multi-five",
      "vendor": "wms",
      "displayName": "WMS",
      "status": "online"
    },
    {
      "id": "sys-five-qms",
      "tenantId": "tenant-multi-five",
      "vendor": "qms",
      "displayName": "QMS",
      "status": "online"
    }
  ],
  "ops": {
    "blockers": [
      {
        "id": "blk-1",
        "node": "Prove 双签",
        "reason": "业务负责人未签字",
        "ownerRole": "business_owner"
      }
    ],
    "notifications": [
      {
        "id": "ntf-1",
        "channel": "IM · 钉钉",
        "summary": "影子第 12/14 天：对账样例已通过",
        "handled": false
      }
    ],
    "outbound": [
      {
        "id": "out-1",
        "target": "张工（实施）",
        "reason": "金蝶凭证权限待开通",
        "status": "pending"
      }
    ],
    "alerts": [
      {
        "id": "alt-1",
        "level": "warn",
        "source": "对账",
        "summary": "演示租户无未解释 drift"
      }
    ]
  },
  "assets": [
    {
      "id": "pack-d1-work-report",
      "name": "D1 报工通病包",
      "version": "1.2.0",
      "systems": ["dingtalk", "kingdee"],
      "sourceTenantId": "tenant-duo-dingtalk-kingdee"
    }
  ],
  "aiScripts": [
    {
      "id": "ai-connect",
      "nodeId": "connect",
      "narration": "你现在该做：连接钉钉和金蝶",
      "suggestion": "一键填充双系统示例"
    },
    {
      "id": "ai-discover",
      "nodeId": "discover",
      "narration": "你现在该做：确认两边有哪些字段和单据",
      "suggestion": "采用推荐资产清单"
    },
    {
      "id": "ai-map",
      "nodeId": "map",
      "narration": "你现在该做：核对字段怎么对应",
      "suggestion": "采纳 AI 建议映射"
    },
    {
      "id": "ai-prove",
      "nodeId": "prove",
      "narration": "你现在该做：看懂证明结果并找人双签",
      "suggestion": "打开证明解读并通知业务负责人"
    },
    {
      "id": "ai-freeze",
      "nodeId": "freeze",
      "narration": "你现在该做：冻结已验证配置，禁止再乱改",
      "suggestion": "确认冻结当前映射包"
    },
    {
      "id": "ai-export",
      "nodeId": "export",
      "narration": "你现在该做：导出可复用资产包",
      "suggestion": "导出到资产中枢"
    },
    {
      "id": "ai-city-home",
      "nodeId": "city-home",
      "narration": "今天优先处理：Prove 双签卡点",
      "suggestion": "打开运营脉搏并通知业务负责人"
    },
    {
      "id": "ai-ops-pulse",
      "nodeId": "ops-pulse",
      "narration": "运营脉搏：先消卡点，再催权限",
      "suggestion": "先打给张工确认金蝶凭证权限"
    },
    {
      "id": "ai-asset-hub",
      "nodeId": "asset-hub",
      "narration": "资产中枢：把已验证包复用到新租户",
      "suggestion": "选 D1 报工通病包复用到五系统客户"
    },
    {
      "id": "ai-workbench",
      "nodeId": "workbench",
      "narration": "工作台：用当前职能跑主业务链",
      "suggestion": "切换按钮/聊天/多模态完成同一次执行"
    }
  ],
  "roles": [
    { "id": "platform_admin", "label": "平台超管", "surface": "platform" },
    { "id": "tenant_admin", "label": "租户管理员", "surface": "tenant" },
    { "id": "integrator", "label": "实施顾问", "surface": "tenant" },
    { "id": "business_owner", "label": "业务负责人", "surface": "tenant" },
    { "id": "supervisor", "label": "现场主管", "surface": "tenant" }
  ],
  "chains": [
    {
      "id": "chain-integrator-connect",
      "roleId": "integrator",
      "title": "钉钉金蝶连通自检",
      "steps": ["选模板", "测连通", "记录结果"],
      "primaryAction": "开始连通自检"
    },
    {
      "id": "chain-tenant-admin-approve",
      "roleId": "tenant_admin",
      "title": "影子转开写审批",
      "steps": ["看证明", "核对权限", "批准开写"],
      "primaryAction": "提交开写审批"
    },
    {
      "id": "chain-business-owner-sign",
      "roleId": "business_owner",
      "title": "Prove 业务双签",
      "steps": ["打开证明", "确认口径", "签字确认"],
      "primaryAction": "完成双签"
    },
    {
      "id": "chain-supervisor-exception",
      "roleId": "supervisor",
      "title": "现场异常上报",
      "steps": ["登记异常", "选责任人", "通知闭环"],
      "primaryAction": "提交异常单"
    }
  ]
}
```

### 🔁 本次需求涉及到的存量接口（字段未改）

**`GET /v1/studio/flows`** — Studio 六步壳元数据（MSW `FLOWS_FIXTURE`）。本功能只加引导层，不改六步名序。

### 脚手架占位（create:module · 业务页不消费）

| 方法 | 路径 | 出参 |
|------|------|------|
| GET | `/v1/ops/pulse` | `{"moduleId":"ops-pulse","ok":true}` |
| GET | `/v1/asset/hub` | `{"moduleId":"asset-hub","ok":true}` |
| GET | `/v1/city/workbench` | `{"moduleId":"city-workbench","ok":true}` |

脉搏/资产/工作台 UI 数据均切片自 **catalog**，不走上述占位。

## 6. 文件 ↔ 接口对账表

| 文件 | 接口/AC | 说明 |
|------|---------|------|
| `mocks/mvp-city/{tenants,systems,ops,assets,ai-scripts,roles,chains,index}.ts` | M-08 | 假数据唯一真源 |
| `mocks/handlers/mvp-city.ts` | GET `/v1/mvp-city/catalog` | 只读目录，无内联业务数据 |
| `api/functions/city-home/catalog.fn.ts` | 同上 | 仅 HTTP |
| `api/query/hooks/useMvpCityCatalog.ts` | W-02 · W-03 | pages 唯一取数入口 |
| `pages/city-home/CityHomePage.lazy.tsx` | M-01 · §8.1 · W-06 | 四象限；Link 接入/脉搏/资产 |
| `layout/modules/city/CityShellLayout.tsx` | M-01 · Step8 | 端切换 + 城市导航 |
| `layout/modules/platform/PlatformShellLayout.tsx` | M-01 | 平台壳 |
| `pages/platform-tenants/PlatformTenantsPage.lazy.tsx` | M-01 · §8.2 | 双系统/五系统卡片 |
| `components/studio-guide/StudioGuideBar.tsx` + `pages/studio-*` | M-02 · M-06 · §8.3 | 六步引导；数据来自 ai-scripts |
| `pages/ops-pulse/OpsPulsePage.lazy.tsx` | M-02 · §8.4 | catalog.ops 四卡 |
| `pages/asset-hub/AssetHubPage.lazy.tsx` | M-02 · §8.5 | catalog.assets + 复用向导 |
| `pages/city-workbench/CityWorkbenchPage.lazy.tsx` | M-03～05 · §8.6 | catalog.chains + 三模式 |
| `components/ai-coach/AiCoach.tsx` | M-07 | nodeId 对齐 aiScripts |
| `store/modules/mvp-session/` | M-01 | surface/role/tenantId |
| `router/browser-router.tsx` | W-06 | `/` → `/city` |
| `e2e/city-shell.spec.ts` · `e2e/shell.spec.ts` | W-06 | 新城主路径 + Studio 存量 |
| `mocks/handlers/{ops-pulse,asset-hub,city-workbench}.ts` | 脚手架 | 占位 GET；非 SSOT |

## 7. 结论

**结论：通过**

- plan AC **M-01～M-09**、本功能用到的 **W-00 / W-02 / W-04 / W-06**，以及 WEB-PROFILE 工程项 **W-01 / W-03 / W-05 / W-07～W-10** 均有本回合命令证据。
- **W-11** 迁出仓不在本 plan 交付范围（N/A）。
- 无阻断。不要求 `风险接受并继续`。

非阻断备注（与已闭合 Step7/8 一致，不改结论）：

- 扫码/拍照工作台入口可见，无独立识别 Mock（T7-03 覆盖语音）。
- 部分页 AiCoach `onAdopt` 为空操作（「采纳」按钮仍在）。
- create:module 占位 `/v1/ops/pulse` · `/v1/asset/hub` · `/v1/city/workbench` 已聚合，业务走 catalog。
- `rbac/contracts` 存在重复行登记；harness 仍绿。
- `e2e/city-shell.spec.ts` 与 `e2e/shell.spec.ts` 各有一份 CITY_CATALOG fixture。

### 下一步（用户）

1. 若尚未执行：`cd src/apps/web-admin && ./scripts/web_gate step --step 8`
2. WEB **没有** `./scripts/web_gate delivery`；终轮盘 `activate.sh` 已绿。
3. 请发 **`可以提交`** 后再 commit。提交时隔离 `docs/`、`docs.zip`、`dist/`、`storybook-static`、`tsconfig.tsbuildinfo`。
