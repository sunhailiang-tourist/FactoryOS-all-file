# Step 1 单步验收 · WebTest 硬性验收报告

- **对照 plan**：`_web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md` · Step 1
- **对照 test-plan**：`_web_pipeline/2026-08-13/test/test-1731-step1-mvp-city-ai-coach.md`
- **对照 step-stop**：`_web_pipeline/2026-08-13/step-stop/step-stop-1352-step1.md`
- **命名**：`test-1053-step1-regression.md`
- **口令**：`【WebTest·Step 1 验收】`（Dev step-stop 之后 · Verify 之前）
- **日期**：2026-08-17

## 1. git diff 改动面（本 Step）

未提交工作区（相对 HEAD）：

| 路径 | 变更 | plan 预期落位 | 实际落位 | 结论 |
|------|------|---------------|----------|------|
| `src/mocks/mvp-city/**` | 新增集中 Mock | `src/mocks/mvp-city/` | 同左 | PASS |
| `src/mocks/mvp-city.test.ts` | 自 pending-src 复制 | `src/mocks/mvp-city.test.ts` | 同左 | PASS |
| `src/mocks/handlers/mvp-city.ts` | 新增 · 只读 catalog | `handlers/mvp-city.ts` | 同左 | PASS |
| `src/mocks/handlers/index.ts` | 聚合 mvpCityHandlers | 已有 handlers 聚合 | 同左 | PASS |
| `src/components/ai-coach/**` | AiCoach 壳 + RTL | `src/components/ai-coach/` | 同左 | PASS |
| `src/store/modules/mvp-session/**` | 会话 store + 单测 | `src/store/modules/mvp-session/` | 同左 | 部分（见 §5） |
| `e2e/step1-mvp-city-contracts.spec.ts` | 源码契约哨兵 | e2e | 同左 | PASS |
| `src/mocks/README.md` | 登记 mvp-city | mocks 文档 | 同左 | PASS |

无越权路径（未写 `server/` · `h5-worker` · FactoryOS `contracts/`）。无 12 sector 增删。

## 2. 本 Step 硬性验收计划（执行记录）

| AC ID | 验收项 | 命令 / 证据 | 结果 |
|-------|--------|-------------|------|
| M-08 | Mock 唯一真源：tenants/systems/ops/assets/aiScripts；钉钉+金蝶 + 五系统租户 | `pnpm vitest run src/mocks/mvp-city.test.ts` · T1-01 / T1-01b / T1-02 | PASS |
| M-08 | handlers 不内联业务假数据 | 静态：`handlers/mvp-city.ts` 仅 `import { mvpCityCatalog }` + `GET /v1/mvp-city/catalog` | PASS |
| M-07 | AiCoach 旁白、建议、采纳 | `pnpm vitest run src/components/ai-coach/AiCoach.test.tsx` · T1-03 | PASS |
| Step1-role | surface/role/tenantId 可设可读 | `pnpm vitest run src/store/modules/mvp-session/mvp-session.test.ts` · T1-04 | PASS |
| W-04 | 冒烟可跑 | vitest 5 绿 + playwright 源码哨兵 3 绿 | PASS |
| W-02 | Query + MSW/RTL 冒烟 | 本 Step 无 query 层（step-stop 已标 N/A；plan 亦列 Step 8） | 延期 Step 8 |
| M-09 | 无 H5 独立交付 | 改动面无 h5-worker | PASS |
| W-02/W-04 | boundary | `FACTORYOS_ROOT=… bash scripts/py.sh scripts/check_boundary_lock.py` → `OK: web-admin boundary lock (static)` | PASS |
| Step1 验收盘 | harness | `FACTORYOS_ROOT=… bash scripts/py.sh scripts/check_harness.py` | **FAIL** |

### 运行时证据（本轮复跑）

```text
$ pnpm vitest run src/mocks/mvp-city.test.ts src/components/ai-coach/AiCoach.test.tsx src/store/modules/mvp-session/mvp-session.test.ts
→ Test Files  3 passed (3)
→ Tests  5 passed (5)
→ Duration  1.32s
（AiCoach RTL 有 React Router v7 future flag 警告，不影响断言）

$ pnpm exec playwright test e2e/step1-mvp-city-contracts.spec.ts
→ 3 passed (1.4s)
  T1-01 / T1-03 / T1-04 源码落盘哨兵

$ FACTORYOS_ROOT=/Users/sunhailiang/hasen-project/FactoryOS bash scripts/py.sh scripts/check_boundary_lock.py
→ OK: web-admin boundary lock (static)

$ FACTORYOS_ROOT=/Users/sunhailiang/hasen-project/FactoryOS bash scripts/py.sh scripts/check_harness.py
→ web-admin DevKit harness FAIL:
  - store/contracts/README.md 登记索引缺少 module-id `mvp-session` (已存在 store/modules/mvp-session/)
  - src/components/ai-coach/AiCoach.tsx:1: AiCoach — complex body missing // block comment
```

## 3. 代码落位合理性

| 维度 | 检查 | 结论 |
|------|------|------|
| 分层 | Mock 在 `mocks/`；handlers 只读；AiCoach 在 `components/`；会话在 `store/modules/`；无 pages 直引 functions | PASS |
| 写路径 | 本 Step 无业务写后端 | N/A |
| 红线 | R-WEB-01～05、R-WEB-07、R-WEB-09 本步未越权 | PASS |
| 注释 | 文件头齐全；AiCoach 函数体缺 `//` 块注释（harness） | **FAIL** |
| 模块治理 | 未增 sector；mvp-session 目录已建但 contracts 索引未登记；registry 未导出 `STORE_MODULE_ENTRIES` | **FAIL** |
| 假数据 | 业务假数据集中 `mvp-city/`；handlers 无内联租户/系统字面量 | PASS |

## 4. 已改动代码测试报告（本 Step）

| 用例ID | AC | 步骤 | 结果 |
|--------|-----|------|------|
| T1-01 | M-08 | catalog 含 tenants/systems/ops/assets/aiScripts；≥2 租户 | PASS |
| T1-01b | M-08 | `tenant-duo-dingtalk-kingdee` 含 dingtalk+kingdee；`tenant-multi-five` ≥5 系统 | PASS |
| T1-02 | M-08 | 5 角色 + aiScripts ≥1 | PASS |
| T1-03 | M-07 | 旁白+建议文案可见；点击「采纳」调用 onAdopt 1 次 | PASS |
| T1-04 | Step1-role | setSurface/setRole/setTenantId 读回一致 | PASS |
| e2e T1-01/03/04 | W-04 | 源码与测试文件已落盘 | PASS |

## 5. 架构与代码质量评估（本 Step）

- **分层**：PASS。数据/壳/会话边界清晰。
- **落位**：Mock / component / store 路径符合 plan。
- **耦合**：handlers → catalog 单向；session 只引 mvp-city 类型。
- **可维护性**：需改进（见下）。`store/registry.ts` glob 读 `STORE_MODULE_ENTRIES`，当前 `mvp-session/registry.ts` 只导出 `MVP_SESSION_STORE_ID`，聚合结果为空——即使补 README，运行时注册表仍缺该板块。

### 须 WebDev 回修（Test 禁止改业务 / store / 组件实现）

1. **`src/store/contracts/README.md`**：登记索引增加 `mvp-session` 行（对齐 `studio-shell`）。
2. **`src/store/modules/mvp-session/registry.ts`**：导出 `STORE_MODULE_ENTRIES`（`key` / `moduleId: "mvp-session"` / `summary`），否则 glob 注册不到。
3. **`src/components/ai-coach/AiCoach.tsx`**：`AiCoach` 函数体内增加 ≥1 条含中文（或 ≥6 字）的 `//` 注释，满足 complex-body 门禁。

回修后请再跑：

```bash
cd src/apps/web-admin
FACTORYOS_ROOT=<repo-root> bash scripts/py.sh scripts/check_harness.py
```

## 6. 结论

**结论：需改进**

- 功能 AC（M-07 · M-08 · Step1-role · W-04）与 boundary **已绿**。
- plan Step 1 验收盘含 **harness**；当前 harness **未绿**，按 WEB-步步流 **不得宣称通过**，**禁止进入 Verify / `web_gate step`**。
- 阻断项非功能回归，为注册表索引 + 注释门禁 + store 子表导出形状。
- WebDev 完成 §5 三项后，请再发 **`【WebTest·Step 1 验收】`**。不建议 `风险接受并继续`：`./scripts/web_gate step --step 1` 会再跑 `check_harness.py`，仍会失败。
