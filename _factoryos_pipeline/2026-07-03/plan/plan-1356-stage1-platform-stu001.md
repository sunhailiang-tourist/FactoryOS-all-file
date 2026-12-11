# 预开发说明：阶段 1 平台打磨 · STU-001

> **2026-07-06 修正**：`src/apps/web-admin/**` **不属于** 本 plan 工程交付；前端见 [WEB-PROFILE plan](../../2026-07-06/plan/plan-web-admin-profile-autonomy.md)。本 plan **仅** `server/api` · integration · pytest **联调轨** 才引用 web-admin 业务页。

- **日期**：2026-07-03（Step1 范围 **2026-07-06 勘误**）
- **阶段**：1_platform_polish（[PLATFORM-FIRST-EXECUTION-STRATEGY.md](../../../.cursor/factoryos/PLATFORM-FIRST-EXECUTION-STRATEGY.md) v1.0.0）
- **对照契约**：`contracts/openapi/工厂操作系统-v1.1.yaml` · `contracts/acceptance/验收用例-STU-001-Studio配置主路径.md`
- **硬 Gate**：STU-001 P0 全绿（11 条）
- **明确排除**：`src/apps/web-admin/**` 工程基座（→ **WEB-PROFILE**）· `h5-worker` · 钉钉 OAuth · 哈森现场 · D1 · `os_core` major 改动

## 1. 迭代目标

把 FactoryOS 做成 **顾问零仓库** 可演示的集成平台：在 **Integration Studio**（`web-admin` `/studio/*`）走完 connect→discover→map→prove→freeze→export，配置经 Registry API 落库，Shadow 未批准前无生产写。

可测要点：

1. Studio 六步 UI + 对应 API 全通（mock/Shadow，非真 ERP）
2. tenant/relation 经 change-request 审批写入 Registry（非手改 Git YAML）
3. Graph freeze、开写双签、Package export/import 上屏并有 Audit
4. 第二家 import 向导可演示；operator 访问 Studio 403
5. STU-001 P0 pytest 全绿

## 2. AC 对账表

| AC ID | 标题 | 本迭代 | 验证方式 |
|-------|------|--------|----------|
| STU-01 | onboard 零仓库 | 是 | pytest `STU-01` · Studio E2E 流程 |
| STU-02 | Registry 写入经 API | 是 | pytest `STU-02` · DB `system_relations` |
| STU-03 | Prove 与 Shadow | 是 | pytest `STU-03` · shadow 未批无生产写 |
| STU-04 | 开写双签 | 是 | pytest `STU-04` · Audit `integration.write_approved` |
| STU-05 | Graph freeze 上屏 | 是 | pytest `STU-05` · Audit `GRAPH_FREEZE` |
| STU-06 | Package export | 是 | pytest `STU-06` · P-01～P-03 |
| STU-07 | 第二家 import | 是 | pytest `STU-07` |
| STU-08 | 禁止 Git 日常配置 | 是 | pytest `STU-08` · 交付记录审查 |
| STU-09 | integrator 权限 | 是 | pytest `STU-09` · **server** `/v1/studio/*` operator 403 |
| STU-10 | Path 模板 | 是 | pytest `STU-10` · path-a/b/c |
| STU-11 | 凭证 secrets_ref | 是 | pytest `STU-11` · 无明文 secret |

**复用（不新写 AC，回归保绿）**：BASE-001 内核 · registry ADR-008 已有测试 · graphs G-05 freeze · package export/import

## 3. 红线对账

| 红线（REDLINES.md） | 本迭代涉及 | 负向测试 |
|---------------------|------------|----------|
| R01 Agent 禁直写 | Prove/开写须经 Harness 语义；Studio 不直写 Legacy | STU-03/04 |
| R02 写经 execution | integration API 不写 Legacy；写仍经 execution_service | 回归 E-08 |
| R03 未 freeze 禁写 | freeze 前禁止 L2 写 | STU-05 + G-03 回归 |
| R07 Shadow 先行 | Shadow 先于生产写 | STU-03/04 |
| R09 禁 Agent freeze | change-request 须人审 approve；AI 不自动 publish | STU-02 + registry 回归 |
| STU-R1～R5 | Studio 唯一生产配置路径 | STU-01/08 |

**禁止**：`integration/` import `os_core` 私有 API · Agent 写 Legacy · 手改 `integration/tenants/` 作生产接入

## 4. 接口清单

| 方法 | 路径 | 状态 | Step |
|------|------|------|------|
| POST | `/v1/integration/connect/test` | 已有 | 4 |
| POST | `/v1/integration/discover` | **新增** | 2 |
| POST | `/v1/integration/blueprint/validate` | **新增** | 2 |
| PUT | `/v1/integration/mappings/{packId}` | **新增** | 2 |
| POST | `/v1/integration/prove/run` | **新增** | 2 |
| GET | `/v1/registry/packs` 等读 API | 已有 | 3 |
| POST | `/v1/registry/change-requests` | 已有 | 3 |
| POST | `/v1/registry/change-requests/{id}/approve` | 已有 | 3 |
| POST | `/v1/registry/tenants`（provision） | **新增或经 change-request** | 3 |
| POST | `/v1/graphs/{id}/versions/{v}/freeze` | 已有 | 4 |
| PUT | `/v1/tenants/{id}/settings` | 已有 | 4 |
| POST | `/v1/packages/export` | 已有 | 5 |
| POST | `/v1/packages/import` | 已有 | 5 |

## 5. 模块与文件

| 模块 | 路径 | 变更 |
|------|------|------|
| Studio API | `src/server/api/modules/studio/` · auth middleware | Step1 RBAC · flows 读接口 |
| Integration API | `src/server/api/modules/integration/` | 补齐 discover/blueprint/mappings/prove |
| Registry API | `src/server/api/modules/registry/` | tenant provision · path 模板种子 |
| Integration 服务层 | `src/server/os_core/integration_service/`（或 api 邻域 service） | 业务逻辑；**os_core 仅薄扩展/bugfix** |
| Pack 源码 | `src/integration/packs/` · `catalog/` | 金蝶 mock Blueprint · path 模板 YAML |
| Path 模板 | `src/integration/catalog/path-templates/` | path-a/b/c |
| 测试 | `src/tests/integration/test_stu001_*.py` | STU-01～11 failing→绿 |
| **web-admin 业务 UI** | `src/apps/web-admin/src/pages/**` | **仅 Step4 联调** · 前置 WEB-PROFILE 绿 |

## 6. 增量流程图

```mermaid
flowchart LR
  subgraph Studio["web-admin /studio/*"]
    S1[Connect] --> S2[Discover/Map]
    S2 --> S3[Prove Shadow]
    S3 --> S4[Freeze Graph]
    S4 --> S5[Export Package]
    S6[Import 第二家]
  end
  subgraph API["server/api"]
    I1["/v1/integration/*"]
    R1["/v1/registry/*"]
    G1["/v1/graphs/*/freeze"]
    P1["/v1/packages/*"]
  end
  subgraph DB["PostgreSQL Registry"]
    T[tenant_profiles]
    SR[system_relations]
    CR[change_requests]
  end
  Studio --> API --> DB
  S3 --> Audit[Audit events]
  S4 --> Audit
```

## 7. 分步计划

### Step 0 — 开工仪式（人工 + 文档对齐）

| 项 | 内容 |
|----|------|
| AC ID | 策略 P3 · BASE-001 回归保绿 |
| 内容 | ① 人工打 `core-v1.0.0` tag（若未打）② 未提交策略文档对齐 commit（用户 `可以提交` 时）③ `./scripts/gate pr` 基线绿 |
| Harness 验收盘 | `./scripts/gate step --step 0 -k 'BASE-001'`（基线回归） |
| 风险 | tag 未打则 os_core 改动纪律难 enforce |

### Step 1 — Studio RBAC API（**仅 server · 废止 web-admin 脚手架归属本 Step**）

| 项 | 内容 |
|----|------|
| AC ID | STU-09 |
| 接口 | GET `/v1/studio/flows` · auth middleware Studio 路径 RBAC |
| 模块路径 | `src/server/api/modules/studio/` · `src/server/api/config/auth/middleware.py` |
| Harness 验收盘 | `./scripts/gate step --step 1 -k 'STU-09'`（**pytest · 非** web-admin harness） |
| 风险 | operator 403 · integrator 200；**前端壳层** 见 WEB-PROFILE |

### Step 2 — integration 六步 API 补齐

| 项 | 内容 |
|----|------|
| AC ID | STU-02 · STU-03 · STU-11 |
| 接口 | POST discover · blueprint/validate · PUT mappings/{packId} · POST prove/run |
| 模块路径 | `src/server/api/modules/integration/` · 邻域 service（禁 os_core 大改） |
| Harness 验收盘 | `./scripts/gate step --step 2 -k 'STU-02'` |
| 风险 | prove 须 respect shadow_mode；secrets 仅存 ref |

### Step 3 — Registry tenant + Path 模板

| 项 | 内容 |
|----|------|
| AC ID | STU-10 · STU-02 |
| 接口 | tenant provision（change-request 或专用 POST）· path-a/b/c 种子 |
| 模块路径 | `src/server/api/modules/registry/` · `src/integration/catalog/path-templates/` |
| Harness 验收盘 | `./scripts/gate step --step 3 -k 'STU-10'` |
| 风险 | change-request approve 链须与 ADR-008 一致 |

### Step 4 — Studio 页面 **联调**接 API + Shadow Prove + Freeze

| 项 | 内容 |
|----|------|
| AC ID | STU-01 · STU-03 · STU-04 · STU-05 |
| 前置 | **[WEB-PROFILE](../../2026-07-06/plan/plan-web-admin-profile-autonomy.md) W-01～W-05 绿** |
| 接口 | 复用 Step 2/3 + graphs freeze · tenant settings write_approved |
| 模块路径 | `src/apps/web-admin/src/pages/studio/*`（**联调**）· 金蝶 mock Pack |
| Harness 验收盘 | `./scripts/gate step --step 4 -k 'STU-01'` |
| 风险 | 开写双签 UI + Audit 事件对齐 Playbook G-WRITE-APPROVE |

### Step 5 — Package import + STU-001 全绿

| 项 | 内容 |
|----|------|
| AC ID | STU-06 · STU-07 · STU-08 · STU-01～11 全量 |
| 接口 | packages import/export · Studio import 向导 |
| 模块路径 | `src/apps/web-admin/` · `src/tests/integration/test_stu001_*.py` |
| Harness 验收盘 | `./scripts/gate step --step 5 -k 'STU-06'` · 终轮 `./scripts/gate delivery` |
| 风险 | 第二家故事须界面为主；Git YAML 路径负向断言 |

## 8. Harness 验收盘（全局）

```bash
# 每 Step 停机
./scripts/gate step --step N -k '<AC-ID>'

# 交付
./scripts/gate delivery
./scripts/gate pr
```

## 9. 开工前置确认

| # | 项 | 状态 |
|---|-----|------|
| 1 | `core-v1.0.0` tag | **待人工**（Step 0） |
| 2 | 118 pytest 基线绿 | ✅ |
| 3 | platform_registry 迁移 004 | ✅ |
| 4 | 阶段 1 禁止项已写入 plan | ✅ |

## 10. Test 分工（Dev 不写 test 实现）

Test Agent 在各 Step `可以开始` 前落盘 failing tests：

- `test-XXXX-step1-stu09-rbac.md` + `test_stu009_*.py`
- `test-XXXX-step2-integration-api.md` + `test_stu002_*.py` …
- 终轮：`test-XXXX-stu001-full.md`
