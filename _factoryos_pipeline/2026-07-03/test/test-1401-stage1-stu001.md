# 测试用例与改动面：阶段 1 平台打磨 · STU-001 failing tests

- **对照 plan**：`_factoryos_pipeline/2026-07-03/plan/plan-1356-stage1-platform-stu001.md`
- **命名**：`test-1401-stage1-stu001.md`
- **目的**：**新增** · 阶段 1 Step1～5 failing tests（STU-01～11 · Gate 0 后首迭代）

## 1. 改动文件（Test Agent 本轮）

| 路径 | 变更 | Step | 职责 |
|------|------|------|------|
| `src/tests/integration/stu_helpers.py` | 新增 | 共用 | RBAC 头 · system_relations 计数 |
| `test_stu001_step1_stu09.py` | 新增 | 1 | STU-09 RBAC · web-admin 壳 |
| `test_stu001_step2_integration_api.py` | 新增 | 2 | STU-02 · STU-03 · STU-11 |
| `test_stu001_step3_path_templates.py` | 新增 | 3 | STU-10 path-a/b/c · tenant provision |
| `test_stu001_step4_studio_flow.py` | 新增 | 4 | STU-01 · STU-04 · STU-05 |
| `test_stu001_step5_package_copy.py` | 新增 | 5 | STU-06 · STU-07 · STU-08 |

## 2. AC 用例

| ID | 标题 | Step | 文件 | 期望 |
|----|------|------|------|------|
| STU-09 | integrator 权限 | 1 | step1 | operator 403 · integrator 200 |
| STU-02 | Registry API 落库 | 2 | step2 | system_relations 经 API |
| STU-03 | Prove Shadow | 2 | step2 | 未批准无生产写 |
| STU-11 | secrets_ref | 2 | step2 | 无明文 secret |
| STU-10 | Path 模板 | 3 | step3 | path-a/b/c |
| STU-01 | onboard 零仓库 | 4 | step4 | API 六步闭环 |
| STU-04 | 开写双签 | 4 | step4 | audit write_approved |
| STU-05 | Graph freeze | 4 | step4 | audit graph.frozen |
| STU-06 | Package export | 5 | step5 | P-01 契约 |
| STU-07 | 第二家 import | 5 | step5 | tenant B resolve |
| STU-08 | 禁止 Git 配置 | 5 | step5 | Runbook 无 YAML 手改 |

**回归保绿（每 Step 停机）**：BASE-001 `-m 'not pending'` · 118 pytest 基线

## 3. Harness（Step 停机验收盘）

```bash
./scripts/gate step --step 0 -k 'BASE-001'   # 基线回归
./scripts/gate step --step 1 -k 'STU-09'
./scripts/gate step --step 2 -k 'STU-02'
./scripts/gate step --step 3 -k 'STU-10'
./scripts/gate step --step 4 -k 'STU-01'
./scripts/gate step --step 5 -k 'STU-06'
./scripts/gate delivery
```

## 4. 标准测试用例（摘要）

| ID | 前置 | 步骤 | 期望 |
|----|------|------|------|
| STU-09 | API 启动 | GET `/v1/studio/flows` operator/integrator | 403 / 200 |
| STU-09 | 仓库 | web-admin package.json · vite · /studio | 文件存在 |
| STU-02 | migrated DB | connect/register + discover | system_relations++ |
| STU-03 | frozen graph | prove + shadow execute | simulated/403 |
| STU-11 | — | PUT mappings 含 password | 422 或 secrets_ref |
| STU-10 | — | GET path-templates | path-a/b/c |
| STU-01 | — | connect→export API 链 | 200 全链 |
| STU-04 | — | PUT settings write_approved | audit 事件 |
| STU-05 | — | freeze graph | audit graph.frozen |
| STU-06 | — | POST packages/export | graphs+rulesets+connectors |
| STU-07 | export 包 | import tenant B | health ok |
| STU-08 | — | 读实施手册 | 无禁止短语 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| plan 路径 | `plan-1356-stage1-platform-stu001.md` ✓ |
| 阶段 | 1_platform_polish · STU-001 P0 ✓ |
| 禁止项 | 无 H5/哈森/D1/os_core major ✓ |
| RBAC 头约定 | `X-Actor-Role` · `X-Actor-User-Id`（Dev Step1 实现） |

## Gate A–G 摘要

| Gate | 结论 |
|------|------|
| A 复盘 | Gate 0 116 pytest · STU-001 11 P0 · 平台先行策略 |
| B 目的 | **新增** — STU failing tests 驱动阶段 1 红→绿 |
| C 协作 | plan Step0～5 与测试文件一一对齐 |
| D 质量 | 每 Step Test 验收交付架构评估 |
| E 接口 | 见下方分区 |
| F 字段 | integration 新 API · studio flows · path-templates |
| G 命名 | `test-1401` = 落盘当下 HHmm |

## 📦 本次新增接口（测 · OpenAPI 已有/待实现）

```json
GET /v1/studio/flows
Headers: { "X-Actor-Role": "integrator" }
```

```json
POST /v1/integration/connect/register
{
  "tenant_id": "default",
  "pack_id": "conn-mock",
  "lifecycle": "connected"
}
```

```json
POST /v1/integration/discover
{
  "tenant_id": "default",
  "pack_id": "kingdee-mock",
  "sample_paths": ["/work_orders"]
}
```

```json
PUT /v1/integration/mappings/{packId}
{
  "tenant_id": "default",
  "mappings": { "entity": "work_order" },
  "secrets_ref": "vault://tenant/default/conn-mock"
}
```

```json
POST /v1/integration/prove/run
{
  "tenant_id": "default",
  "pack_id": "conn-mock",
  "approve_write": false
}
```

```json
GET /v1/registry/path-templates
POST /v1/registry/tenants
{
  "tenant_id": "tenant-stu10-demo",
  "path_template_id": "path-a"
}
```

## 🔁 本次需求涉及到的接口（字段调整）

- `PUT /v1/tenants/{id}/settings`：STU-03/04 须写 `shadow_mode` · `write_approved` + Audit
- `POST /v1/packages/export|import`：STU-06/07 复用 P-01～P-03（W7 已绿 · 回归）

## 红测证据

```bash
uv run pytest src/tests/integration/test_stu001_*.py -v
# 13 failed · 4 passed（2026-07-03 编码前）
uv run pytest src/tests/ --ignore=src/tests/integration/test_stu001_*.py -q
# 117 passed · 1 skipped（Gate 0 基线保绿）
```

## 结论

Test-plan 就绪 → `./scripts/gate test` → Dev **`可以开始`** Step 0/1
