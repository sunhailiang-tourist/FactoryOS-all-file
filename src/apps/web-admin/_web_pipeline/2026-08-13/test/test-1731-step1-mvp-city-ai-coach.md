# test-1731-step1-mvp-city-ai-coach

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md`
- **Step**：1 — Mock 城市数据 + AI 壳
- **模式**：WebTest · failing first
- **命名**：`test-1731-step1-mvp-city-ai-coach.md`

## 1. 改动文件（仅测试）

| 路径 | 变更 | 职责 |
|------|------|------|
| `_web_pipeline/.../test/test-1731-step1-mvp-city-ai-coach.md` | 本文件 | Test 计划 |
| `e2e/step1-mvp-city-contracts.spec.ts` | 新增 · **先红** | Step1 契约占位（可执行） |
| `test/pending-src/mvp-city.test.ts` | 新增 · 待复制入 src | M-08 Vitest 契约 |
| `test/pending-src/AiCoach.test.tsx` | 新增 · 待复制入 src | M-07 RTL 契约 |
| `test/pending-src/mvp-session.test.ts` | 新增 · 待复制入 src | 会话契约 |

> **门禁说明**：写 `src/**` 须 `code.ok`。故 Vitest 正文先落在 `pending-src/`；用户 `可以开始` → `web_gate start --step 1` 后，WebTest/Dev **必须先复制**到：
> - `src/mocks/mvp-city.test.ts`
> - `src/components/ai-coach/AiCoach.test.tsx`
> - `src/store/modules/mvp-session/mvp-session.test.ts`
> 再实现业务使测试转绿。

## 2. AC 用例

| ID | 标题 | 类型 | 期望 |
|----|------|------|------|
| M-08 | Mock 唯一真源 | unit | `mvp-city` 导出 tenants/systems/roles/ops/assets/aiScripts；含钉钉+金蝶与五系统租户 |
| M-07 | AiCoach 可见 | RTL | 旁白、建议、采纳按钮 |
| Step1-role | 会话角色 | unit | surface/role/tenantId 可设可读 |
| W-04 | 冒烟可跑 | vitest/e2e | 先红后绿 |

## 3. 验收命令

```bash
cd src/apps/web-admin
pnpm exec playwright test e2e/step1-mvp-city-contracts.spec.ts   # 当前应红
# code.ok 并复制 pending-src 后：
pnpm vitest run src/mocks/mvp-city.test.ts src/components/ai-coach src/store/modules/mvp-session
```

## 4. 标准测试用例

| ID | 标题 | 期望（先红） |
|----|------|--------------|
| T1-01 | mvp-city 导出完整 | 模块可解析；双系统+五系统租户 |
| T1-02 | 角色枚举齐全 | ≥5 角色 |
| T1-03 | AiCoach 采纳 | 旁白+建议+「采纳」 |
| T1-04 | 会话切换 | set/get 一致 |

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 仅 Step 1 | ✅ |
| 不改业务实现 | ✅ |
| test.ok | ✅ 已 stamp |

## 6. Dev 必须实现的公开 API（供转绿）

```ts
// @/mocks/mvp-city
export const mvpCityCatalog: { tenants; systems; ops; assets; aiScripts }
export function getDemoTenants()
export function getSystemsForTenant(id: string)
export function listRoles()
export function listAiScripts()
// tenant ids: tenant-duo-dingtalk-kingdee · tenant-multi-five

// AiCoach props: nodeId, narration, suggestion, onAdopt
// useMvpSessionStore: surface, role, tenantId, setSurface, setRole, setTenantId, reset
```
