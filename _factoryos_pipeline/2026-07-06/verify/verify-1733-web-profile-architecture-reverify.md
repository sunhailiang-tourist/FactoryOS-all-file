# Verify 回合：WEB-PROFILE 整体架构 · 二轮复验（W-11 补齐）

> **轨**：WEB-PROFILE · **与 STU 无对账**  
> **上轮**：`verify-1726-web-profile-architecture.md`（W-11 需改进）  
> **本轮**：用户声明缺失项已补 · Verify 机械复跑 + **数据化水准评估**  
> **落盘**：`verify-1733-web-profile-architecture-reverify.md`（HHmm=1733）

- **Charter**：`plan-web-admin-profile-autonomy.md`
- **Test 基准**：`test-1723-web-profile-architecture-s-grade.md` · `test-1710-web-profile-w11-standalone.md`
- **对照 AC**：`验收用例-WEB-PROFILE-前端工程自治.md` · W-00～W-11

---

## 1. 机械门禁（2026-07-06 17:32 · Verify 复跑）

### 1.1 主验收盘

```bash
cd src/apps/web-admin && CI=true ./scripts/activate.sh          # exit 0 · ~26s
python scripts/check_standalone_ready.py                        # OK
bash scripts/simulate_standalone_activate.sh                    # OK · 零父仓 temp 绿
.venv/bin/pytest src/tests/web_profile/test_w11_standalone.py   # 5 passed
.venv/bin/python scripts/check_web_admin_harness.py             # OK
.venv/bin/python scripts/check_devkit_profiles.py               # OK · 2 profiles
```

| 阶段 | 命令 | 数据 |
|------|------|------|
| codegen | `pnpm codegen:check` | OK · umbrella `contracts/openapi/工厂操作系统-v1.1.yaml` |
| 类型 | `tsc -b` | 0 errors |
| Lint | `eslint .` | 0 errors |
| 单元 | `vitest run` | **11/11** · 7 files · **2.09s** |
| 构建 | `vite build` | **788 modules** · **1.45s** |
| 体积 | `size:check` | vendor-mui **298,205 B** / 650,000 B (**45.9%**) |
| E2E | `playwright test` | **2/2** · **4.9s** |
| Storybook | `storybook:build` | OK · **927ms** preview |
| App harness | `check_harness.py` | **12/12** profile checks 绿 |
| W-11 pytest | repo 级 | **5/5** |
| 零父仓模拟 | `simulate_standalone_activate.sh` | bootstrap + vendor codegen + harness 绿 |

### 1.2 W-11 补齐项（上轮缺失 · 本轮验证）

| 项 | 状态 | 证据 |
|----|------|------|
| `vendor/factoryos-contracts/` | ✅ | 16 schemas · OpenAPI · error-registry · **PIN=`core-v1.0.0`** |
| codegen 双路径 | ✅ | `contracts_paths.py` · standalone 读 vendor 路径已绿 |
| `check_standalone_ready.py` | ✅ | harness `standalone_ready` 登记 |
| `simulate_standalone_activate.sh` | ✅ | temp 目录 bootstrap + 全链 exit 0 |
| `devkit.profile.yaml` | ✅ | `standalone_ready` in checks |

---

## 2. AC 全表对账

| ID | 结果 | 机械证据 |
|----|------|----------|
| W-00 | **Pass** | `activate.sh` exit 0 |
| W-00b | **Pass** | `ac_scope: WEB-PROFILE` |
| W-00c | **Pass** | App 内 ENGINEERING + harness |
| W-01～W-05 | **Pass** | S1 链全绿 |
| W-06～W-10 | **Pass** | e2e · size · storybook · forms · sector ESLint |
| **W-11** | **Pass** | pytest 5/5 · simulate standalone 绿 |

**结论：W-00～W-11 全绿（无「特殊口径」豁免）。**

---

## 3. 客观数据画像（web-admin · 2026-07-06）

### 3.1 代码规模

| 指标 | 数值 | 说明 |
|------|------|------|
| 手写 TS/TSX 文件 | **90** | 不含 `generated/` |
| 手写 LOC | **2,374** | 不含 OpenAPI 生成物 |
| 生成 LOC | **3,362** | `api/generated/openapi.d.ts` ×1 |
| 页面模块 | **7** | Studio 六步 + shell |
| sector `contracts/README.md` | **16** | 追踪链 + harness 对账 |
| DevKit harness 项 | **12** | `devkit.profile.yaml` |
| vendor 契约镜像 | **16** JSON schemas + OpenAPI + error-registry | pin `core-v1.0.0` |

### 3.2 质量金字塔（实测）

| 层 | 数量 | 耗时/阈值 | 覆盖评价 |
|----|------|-----------|----------|
| L0 静态 | tsc + eslint | 0 问题 | **满配** |
| L1 单元/组件 | 11 tests / 7 files | 2.09s | **结构覆盖优**（registry · query 界 · MSW · forms） |
| L2 E2E 壳层 | 2 tests / 1 spec | 4.9s | **关键路径**（redirect · nav · lazy） |
| L3 构建体积 | 10 chunks | vendor 45.9% 上限 | **余量充足** |
| L4 文档化 UI | 1 story | storybook build 绿 | **薄**（仅 PageLoading） |
| L5 工程 harness | 12 项机械检查 | 每次 activate | **行业偏上** |

### 3.3 测试密度（诚实指标）

| 指标 | 数值 | 解读 |
|------|------|------|
| 含测试的源文件 | **8 / 90**（8.9%） | 文件级覆盖 **偏低** |
| vitest 用例 / 手写文件 | **11 / 90**（12.2%） | 用例集中在 **基座与 shell** |
| E2E / 页面模块 | **2 / 7**（28.6% 场景） | 壳层已验 · **业务页未深测**（符合基座阶段） |
| repo W-11 pytest | **5 / 5** | 迁出机制 **满配** |

> **判定**：测试策略与阶段匹配（基座 > 业务页），但 **文件级覆盖率不是 S 级**；靠 harness 12 项补足工程治理缺口。

### 3.4 性能与体积（build 产物）

| Chunk | Raw | Gzip | 占上限 |
|-------|-----|------|--------|
| vendor-mui | 298 KB | 96 KB | **45.9%** of 650KB |
| module-studio-shell | 40 KB | 13 KB | 6.2% |
| index (runtime) | 74 KB | 25 KB | 11.3% |
| 6 lazy 子模块 | ~0.3 KB each | — | 按需加载 ✅ |

首屏相关 vendor 余量 **>54%**，扩展 MUI/图表仍有空间。

### 3.5 AI 研发流独立性（数据）

| 能力 | 本轮 |
|------|------|
| umbrella `activate.sh` | ✅ 26s 全绿 |
| standalone 模拟（零父仓 temp） | ✅ bootstrap + codegen(vendor) + harness |
| kernel 快照 | ✅ `devkit/kernel/` |
| 口令/落盘接缝 | ✅ bootstrap → `.cursor` + `_factoryos_pipeline` + `scripts/gate` |
| 契约消费 | ✅ vendor pin · 双路径 codegen |

**独立性等级：S（由上轮 S- 升格）** — W-11 最后一英里已机械验证。

---

## 4. 五维架构评估（有数据依据 · 非主观吹捧）

| 维度 | 等级 | 数据依据 | 扣分/备注 |
|------|------|----------|-----------|
| **合理性** | **A+** | L0～L5 五层门禁 · 12 harness · 单向 API 链 | — |
| **优雅性** | **A** | 16 contracts README · glob 注册制 · 7 标签文件头全绿 | generated 3.3k LOC 属正常 |
| **灵活性** | **A** | MSW 无后端 · `create:module` · feature flags | — |
| **扩展性** | **A+** | 7 lazy chunks · manualChunks · sector 矩阵 | vendor 余量 54% |
| **可用性** | **A** | 一键 activate 26s · 本地全链可跑 | pnpm msw build script 警告（非阻断） |
| **可测试性** | **B+** | 11+2+5 测例绿 · 金字塔完整 | **8.9% 文件有测试** · Storybook 仅 1 story |
| **可迁出性** | **A+** | W-11 5/5 · simulate 绿 · vendor pin | 真迁出 Git 仓待运维 SOP（非代码缺口） |
| **文档一致性** | **B+** | ENGINEERING v1.4 · ARCHITECTURE v1.8 | **§10 仍写「W-11 待」** · 与代码不一致 |

### 4.1 综合等级（加权）

| 口径 | 等级 | 说明 |
|------|------|------|
| **WEB-PROFILE AC（W-00～W-11）** | **S** | 全部机械门禁绿 · 无豁免 |
| **前端工程治理** | **S** | 12 harness · 16 contracts · DevKit 双模式 |
| **测试成熟度（基座阶段）** | **B+** | 结构优 · 密度待业务页接入后补 |
| **整体推荐（FactoryOS 前端模板）** | **S** | 可作为 h5-worker 复制模板；联调前不必再改架构 |

**与上轮差异**：W-11 从「需改进」→ **Pass**；独立性 **S- → S**；综合仍 **S**，但本轮有 **全 AC 无豁免** 的更强证据。

---

## 5. 非阻断改进项（客观 · 不降级 S）

| # | 项 | 数据 | 优先级 |
|---|-----|------|--------|
| 1 | ARCHITECTURE §10 | 仍标「W-11 待」 | P3 文档 |
| 2 | Storybook 覆盖 | 1 story / 7 模块 | P2 随业务页 |
| 3 | 文件级测试密度 | 8.9% | P2 联调轨补 RTL |
| 4 | RR v7 future flags | vitest stderr 2 warnings | P3 |
| 5 | pnpm msw build scripts | install 警告 | P3 |

---

## 6. 范围边界确认

| 不验 | 说明 |
|------|------|
| `src/server/**` | ✅ 本轨未改验收盘 |
| STU pytest | 全仓 **128 pass / 10 fail**（Step4 联调红测 · **与 WEB-PROFILE 无关**） |
| 业务 API 正确性 | 后置联调轨 |

---

## 7. 结论（必填）

结论：通过

**架构等级认定**：**S 级前端工程策略（WEB-PROFILE）· W-00～W-11 全绿**

阻断理由（若有）：无

---

## 8. 建议

1. Dev 更新 `ARCHITECTURE.md` §10：W-11 → ✅；`workflow_state.md` WEB-PROFILE 全轨结案。
2. 进入 STU 联调（Step4+）时补业务页 RTL/E2E，目标文件级测试 **>30%**。
3. 真 Git 迁出执行走 DEVKIT.md §5 SOP（代码已 Ready，运维动作与架构验证分离）。
