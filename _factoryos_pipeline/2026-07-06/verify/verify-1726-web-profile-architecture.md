# Verify 回合：WEB-PROFILE 整体架构 · S 级策略认定

> **轨**：WEB-PROFILE（**与 STU 无对账**）  
> **特殊口径**：用户确认一次性架构验收 · 不按 W-11 分步阻断（见 `test-1723-web-profile-architecture-s-grade.md`）  
> **落盘**：`verify-1726-web-profile-architecture.md`（HHmm=1726）

- **Charter**：`_factoryos_pipeline/2026-07-06/plan/plan-web-admin-profile-autonomy.md`
- **Test 验收**：`test-1723-web-profile-architecture-s-grade.md`（结论：通过 · S 级）
- **存量 Test**：`test-1508-web-s1-regression.md` · `test-1702-web-profile-s2s3-regression.md`
- **step-stop**：`step-stop-web-admin-s1-v17.md`（S1 · W-01～W-05）
- **对照 AC**：`contracts/acceptance/验收用例-WEB-PROFILE-前端工程自治.md` · W-00～W-11

## 1. 机械门禁（Verify 复跑 · 2026-07-06 17:26）

```bash
cd src/apps/web-admin && CI=true ./scripts/activate.sh   # exit 0
.venv/bin/python scripts/check_web_admin_harness.py      # OK
.venv/bin/pytest src/tests/web_profile/test_w11_standalone.py -v  # 5 failed（预期）
```

| 命令链 | 结果 |
|--------|------|
| `pnpm codegen:check` | OK |
| `tsc -b` | OK |
| `eslint .` | OK |
| `vitest run` | **11 passed** / 7 files |
| `pnpm build` | OK |
| `pnpm size:check` | vendor-mui **298KB** < 650KB |
| `pnpm e2e` | **2 passed** |
| `pnpm storybook:build` | OK |
| `scripts/check_harness.py` | OK |
| 根 `check_web_admin_harness.py` | OK |
| 根 `check_static_quality.py` | OK（WEB-PROFILE 不依赖，umbrella 无回退） |

## 2. AC 对账

| ID | 项 | Verify | 证据 |
|----|-----|--------|------|
| W-00 | 独立验收盘 | **Pass** | `activate.sh` 全绿 · 无 server/pytest |
| W-00b | `ac_scope: WEB-PROFILE` | **Pass** | `devkit.profile.yaml` |
| W-00c | 规则真源在 App | **Pass** | ENGINEERING + harness · 非 STU gate |
| W-01 | codegen 新鲜度 | **Pass** | `check_codegen_fresh.py` |
| W-02 | Query 基座 | **Pass** | bootstrap · MSW 示例 hook |
| W-03 | query 层界 | **Pass** | ESLint + harness `query_layer_boundary` |
| W-04 | MSW + RTL | **Pass** | StudioHomePage RTL · 11 vitest |
| W-05 | 文档与 profile | **Pass** | ARCHITECTURE v1.8 · ENGINEERING v1.4 |
| W-06 | Playwright 壳层 | **Pass** | e2e 2/2 · redirect + nav |
| W-07 | size-limit | **Pass** | vendor chunk 298KB |
| W-08 | Storybook | **Pass** | `storybook:build` OK |
| W-09 | 表单基座 | **Pass** | RHF+Zod · ApiErrorBanner vitest |
| W-10 | sector ESLint | **Pass** | `eslint .` 绿 |
| W-11 | Standalone 迁出 | **需改进** | pytest 5/5 FAIL · vendor 未落盘 |

## 3. 架构核对（只读 · 对齐 Test §3）

| 维度 | Test 认定 | Verify | 依据 |
|------|-----------|--------|------|
| 合理性 | S | **同意** | L0～L4 五层 · 单向数据流 · UI/Server State 分离 |
| 优雅性 | S | **同意** | glob 注册制 · contracts 追踪链 · 7 标签文件头 |
| 灵活性 | S | **同意** | create:module · MSW/Vitest/Playwright 三层 |
| 扩展性 | S | **同意** | 7 Studio 模块 · manualChunks 分包 |
| 可用性 | S | **同意** | `activate.sh` 一键 · 本地无后端可开发 |
| **综合** | **S** | **同意** | 无结构性债务阻断业务页扩展 |

## 4. AI 研发流独立性（着重 · Test §4）

| 能力 | Verify |
|------|--------|
| Profile / 文档真源 | **Pass** |
| `activate.sh` umbrella | **Pass** |
| App harness 自给 | **Pass** |
| `devkit/kernel` 快照 | **Pass** |
| standalone manifest + bootstrap | **Pass**（机制完备） |
| 日常不依赖 STU pytest | **Pass** |
| 零父仓 vendor + codegen 双路径 | **需改进**（W-11 最后一英里） |

**独立性等级**：**S-（Ready-to-Detach）** — monorepo 内完全独立；迁出前补 vendor 即 S+。

## 5. 范围与红线

| 项 | 结果 |
|----|------|
| 未验 `src/server/**` | **Pass**（本轨正确边界） |
| 未以 STU gate 代替 WEB-PROFILE | **Pass** |
| 联调后置原则 | **Pass**（ARCHITECTURE §0 钉死） |
| Test 特殊口径 W-11 不阻断 | **采纳**（与 Test 一致） |

## 6. 结论（必填）

结论：通过

**架构等级认定**：**S 级前端工程策略（WEB-PROFILE）**

阻断理由（若有）：无（W-11 记为 **需改进 · 迁出前 P1**，不阻断本次整体架构结案）

## 7. 建议

1. **W-11 运维任务**（单独开）：`vendor/factoryos-contracts` + codegen 双路径 + `check_standalone_ready.py`。
2. Dev 更新 `workflow_state.md` WEB-PROFILE 行 → Verify 绿 · v1.7～v1.9 结案。
3. STU 联调轨（Step4+）前置本轨已绿；业务 pages 接 API **后置**，不反向改架构。
