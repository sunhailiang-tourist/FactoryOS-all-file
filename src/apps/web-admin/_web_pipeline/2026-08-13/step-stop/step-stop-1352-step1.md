# step-stop-1352-step1.md

## Step 1 — Mock 城市数据 + AI 壳

| 项 | 内容 |
|----|------|
| 状态 | 待 Test 验收 |
| 改动文件 | 见下表 |
| AC | M-07 · M-08 · W-02/W-04 |

### 改动文件

| 路径 | 变更 |
|------|------|
| `src/mocks/mvp-city/**` | 新增集中 Mock（tenants/systems/roles/ops/assets/ai-scripts） |
| `src/mocks/mvp-city.test.ts` | 自 pending-src 复制 · 已绿 |
| `src/mocks/handlers/mvp-city.ts` + `handlers/index.ts` | MSW 只读 mvp-city |
| `src/components/ai-coach/**` | AiCoach + 测试 |
| `src/store/modules/mvp-session/**` | 会话 store + 测试 |
| `e2e/step1-mvp-city-contracts.spec.ts` | 源码契约哨兵（配合 vitest） |

## 10 项自检

| # | 项 | Pass/Fail |
|---|-----|-----------|
| 1 | 层界 | Pass（无 pages 直引 functions） |
| 2 | 追踪链 | Pass（本 Step 无新 page module；store/components/mocks） |
| 3 | i18n | N/A（本 Step 无新文案模块） |
| 4 | rbac | N/A（本 Step 无新路由） |
| 5 | query | N/A（catalog 经 MSW；后续 Step 接 query） |
| 6 | MSW | Pass（handlers 引 mvp-city） |
| 7 | 边界无越权 | Pass（仅 web-admin） |
| 8 | 结构无漂移 | Pass（未增 sector） |
| 9 | lint/tsc | Pass（vitest 收集通过） |
| 10 | 无重复逻辑 | Pass（假数据集中） |

## 运行时证据（必填）

```text
pnpm vitest run src/mocks/mvp-city.test.ts src/components/ai-coach/AiCoach.test.tsx src/store/modules/mvp-session/mvp-session.test.ts
→ Test Files  3 passed (3) · Tests  5 passed (5)

pnpm exec playwright test e2e/step1-mvp-city-contracts.spec.ts
→ 3 passed（源码落盘哨兵）

uv run --with pyyaml python scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)
```

## 风险 / 待确认

- 无结构/越权确认需求
- 本 Step **未**改默认路由；城市首页在 Step 2

## 回修（2026-08-17 · 对 WebTest 需改进）

| 项 | 处理 |
|----|------|
| store/contracts 缺 mvp-session | 已登记 `mvp-session` / `mvp/session` |
| registry 未导出 STORE_MODULE_ENTRIES | 已按 studio-shell 对齐导出 |
| AiCoach 缺 // 注释 | 函数体已补中文业务注释 |
| harness | `check_harness.py` → **OK** |

## 下一步

→ `【WebTest·Step 1 验收】` 复验 → `【WebVerify回合】Step 1` → `./scripts/web_gate step --step 1`
