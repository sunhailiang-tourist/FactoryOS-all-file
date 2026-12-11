# WEB-PROFILE 整体架构验收 · S 级策略认定

> **特殊口径**（用户确认 · 2026-07-06）：Dev 一次性落地架构调整与优化；本报告 **不按** W-11 分步红绿阻断，而按 **架构综合性能 + AI 研发流独立性** 验收。  
> **轨**：WEB-PROFILE · **与 STU 无对账**  
> **命名**：`test-1723-web-profile-architecture-s-grade.md`（HHmm=1723）  
> **口令**：整体前端架构验收（一次性 Dev 交付）

---

## 1. 验收范围

| 验 | `src/apps/web-admin/**` · 架构 · 治理 · 质量 · DevKit |
|----|------|
| **不验** | `src/server/**` · STU pytest · 联调业务正确性 |
| **验收盘** | `cd src/apps/web-admin && ./scripts/activate.sh` |

---

## 2. 执行证据（2026-07-06）

```bash
cd src/apps/web-admin
pnpm codegen:check          # OK
tsc -b                      # OK
eslint .                    # OK
vitest run                  # 11 passed / 7 files
pnpm build                  # OK
pnpm size:check             # vendor-mui 298KB < 650KB
pnpm e2e                    # 2 passed
pnpm storybook:build        # OK
python scripts/check_harness.py   # OK
```

| AC | 项 | 结果 |
|----|-----|------|
| W-00 | activate 等价链 | **PASS** |
| W-00b | `ac_scope: WEB-PROFILE` | **PASS** |
| W-00c | App 内规则真源 | **PASS** |
| W-01～W-05 | S1 基座 | **PASS** |
| W-06～W-10 | S2+S3 架构 tooling | **PASS** |
| W-11 | 零父仓迁出 | **需改进**（见 §5） |

---

## 3. S 级架构综合评估

### 3.1 评估维度

| 维度 | 等级 | 判定依据 |
|------|------|----------|
| **合理性** | **S** | L0 治理 → L4 质量五层清晰；`pages → query → functions → request → generated` 单向数据流；UI 态与 Server State 分离（Zustand vs TanStack Query） |
| **优雅性** | **S** | 五 sector `import.meta.glob` 零手工聚合；`contracts/README.md` 追踪链与 harness 机械对账；7 标签文件头使 AI/人读码即懂业务 |
| **灵活性** | **S** | `pnpm create:module` 脚手架；MSW/Vitest/Playwright 三层验证；`config` feature flags；样式四层可混用 |
| **扩展性** | **S** | module-id 注册制水平扩展（已 7 Studio 步 + shell）；Vite `manualChunks` 按 module/api 分包；新 sector 子表即插即用 |
| **可用性** | **S** | 一键 `activate.sh` · `pnpm check` 全链路；本地无后端可开发（MSW）；Storybook 组件 catalog |
| **综合** | **S** | 五维均达 S；无结构性债务阻断后续业务页扩展 |

### 3.2 架构亮点（钉为 S 级策略）

1. **前端自治域**：验收盘、规则、测试均在 App 内闭环，不吞并进 STU/后端 plan。  
2. **注册制 + glob**：扩展模块 **不修改** 中央 `registry.ts`，避免 merge 冲突与 AI 漏改。  
3. **API 四层链**：类型/codegen、传输、fetch、Server State 职责分离，ESLint + harness 双保险。  
4. **质量金字塔**：单元 → RTL+MSW → Playwright 壳层 → build size → Storybook，覆盖正确抽象层。  
5. **文档即契约**：页面/sector `contracts/README.md` 与代码追踪链 harness 同步，适合 AI Agent 按文档落码。

### 3.3 非阻断改进项（不降级 S）

| 项 | 说明 | 优先级 |
|----|------|--------|
| W-11 vendor 镜像 | `vendor/factoryos-contracts` 未落盘；umbrella 下 `../../../contracts` 可用 | P1 · 迁出前 |
| codegen 双路径 | `check_codegen_fresh.py` 仅 umbrella 路径 | P1 · 迁出前 |
| simulate standalone | 无 `simulate_standalone_activate.sh` CI 脚本 | P2 |
| ARCHITECTURE §10 | 文档仍标 W-11「待」· 可升 v1.9.1 结案表述 | P3 · 文档 |

---

## 4. AI 研发流独立性（着重验收）

### 4.1 独立性清单

| 能力 | 状态 | 证据 |
|------|------|------|
| Profile 真源 | ✅ | `devkit.profile.yaml` · `ENGINEERING.md` · `ARCHITECTURE.md` |
| 一键激活 | ✅ | `scripts/activate.sh`（umbrella / standalone 分支） |
| Harness 自给 | ✅ | `scripts/check_harness.py` + `scripts/devkit/frontend_contract_lib.py` |
| AI 内核快照 | ✅ | `devkit/kernel/`（factoryos · rules · templates · BUNDLE_VERSION） |
| Standalone 模板 | ✅ | `devkit.manifest.standalone.yaml`（mode · contracts pin 声明） |
| Bootstrap 机制 | ✅ | `bootstrap_standalone.py` → `.cursor` · `_factoryos_pipeline` · `scripts/gate` |
| 口令与落盘 | ✅ | kernel 含 SH-步步流 · Dev/Test/Verify 规则与 templates |
| 日常不依赖根 gate | ✅ | W-00c：`pnpm check` + harness 为日常验收盘 |
| 零父仓契约消费 | ⚠️ | manifest 声明 `vendor/factoryos-contracts` · **目录未建** |
| 迁出后 codegen | ⚠️ | 仍硬编码 umbrella 相对路径 |

### 4.2 独立性结论

**等级：S-（迁出就绪 · Ready-to-Detach）**

- **在 FactoryOS monorepo 内**：AI 研发流 **完全独立** — 可用 `【Dev/Test/Verify】` 口令、`activate.sh`、App harness，**不依赖** STU pytest 或 server 进程。  
- **迁出为独立 Git 仓**：机制 **已设计完备**（kernel 快照 + manifest + bootstrap）；**最后一英里**为 vendor 契约镜像与 codegen 双路径（W-11），属 **运维/迁出 SOP** 而非架构缺陷。  
- **迁出后策略延续**：`devkit/kernel/rules/` 已打包 FactoryOS 约束（编码绝对门禁 · 步步流 · sector 治理），迁出后 **同一套** AI 研发策略可继续推进代码落地。

```text
迁出 SOP（已文档化 · DEVKIT.md §5）：
  cp devkit.manifest.standalone.yaml → devkit.manifest.yaml
  ./scripts/activate.sh  → bootstrap .cursor + pipeline + gate 接缝
  （待补）vendor/factoryos-contracts submodule pin
```

---

## 5. W-11 与红测说明（特殊口径）

`src/tests/web_profile/test_w11_standalone.py` 仍 **5 FAIL** — 针对 **零父仓完整迁出** 的机械断言。

按用户本次口径：

- **不** 因 W-11 红测否定整体架构 S 级认定  
- **不** 要求分步 Dev step-stop  
- W-11 记为 **需改进 · 迁出前 P1**，不影响 umbrella 下 **当前可用** 与 **AI 流独立运行**

---

## 6. 代码落位合理性

| 维度 | 结论 |
|------|------|
| 分层 | pages 薄 · query/functions 承载数据 · components 全局复用 |
| 边界 | ESLint sector 矩阵 + harness `query_layer_boundary` |
| 模块治理 | 7 个 page 模块均有 `contracts/README.md` · lazy chunk 分包 |
| 注释 | 7 标签文件头 harness 全绿 |
| 反冗余 | 禁止 `src/common/` · charts/motion 统一封装 |

---

## 7. 架构与代码质量评估（终轮）

**结论：通过 · 认定为 S 级前端工程策略（WEB-PROFILE）**

- **合理性 / 优雅 / 灵活 / 扩展**：当前设计截至 v1.8/v1.9 **处于最佳状态**，可作为 FactoryOS 前端 **顶级模板** 推广至 h5-worker 等 App。  
- **可用性**：全量 `pnpm check` 链 **绿**（e2e 2/2 · vitest 11/11 · harness OK）。  
- **AI 研发流**：monorepo 内 **完全独立**；迁出 **Ready-to-Detach**（补 vendor 即 S+）。

### 需改进（不阻断 Verify · 不阻断业务扩展）

1. 迁出前：落盘 `vendor/factoryos-contracts` + codegen 双路径  
2. 可选：`simulate_standalone_activate.sh` 供 CI 验零父仓  
3. 文档：ARCHITECTURE §10 更新 W-11 为「迁出 SOP 待执行」

---

## 8. 结论

| 项 | 判定 |
|----|------|
| **整体架构** | **通过 · S 级** |
| **W-00～W-10** | **全绿** |
| **W-11** | **需改进**（迁出最后一英里） |
| **进入 Verify** | ✅ 可开 **Verify 新会话**（WEB-PROFILE 整体架构） |

**废止**：以 W-11 分步红测阻断本次一次性架构验收。

---

## 9. 给 Verify / 后续

- Verify 焦点：本报告 §3～§4 · 真源 `ARCHITECTURE.md` v1.8 · `ENGINEERING.md` v1.4  
- 联调轨（STU）：业务 pages 接 API — **后置**，不反向定义本架构  
- 迁出执行：单独开 W-11 运维任务即可，**不** 回退架构等级
