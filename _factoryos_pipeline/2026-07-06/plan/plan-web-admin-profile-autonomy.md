# 预开发说明：web-admin · WEB-PROFILE 前端工程自治

- **日期**：2026-07-06（**决策修正** · 废止前端与 STU/后端 plan 混轨）
- **轨名**：**WEB-PROFILE**（与 STU-001 · UX-001 **无依赖**）
- **对照契约**：`contracts/acceptance/验收用例-WEB-PROFILE-前端工程自治.md`
- **架构真源**：[ARCHITECTURE.md](../../../src/apps/web-admin/ARCHITECTURE.md) · [ENGINEERING.md](../../../src/apps/web-admin/ENGINEERING.md)
- **明确排除**：`src/server/**` · STU pytest · Studio 业务页 · D1 · 哈森 · 前后端「闭环」设计

---

## 0. 自治原则（钉死）

| 原则 | 含义 |
|------|------|
| **独立自治** | `web-admin` 是完整前端产品工程；FactoryOS monorepo 内仅 **托管**，不 **吞并** |
| **零后端依赖** | 架构 / harness / `pnpm check` **不** 要求 API 进程 · **不** 以 STU Step 为验收盘 |
| **规则不冗余** | 前端治理真源 = App 内 `ENGINEERING.md` + `devkit.profile.yaml` + `check_harness.py`；根目录 **只调度** |
| **契约只消费** | OpenAPI / error-registry 为 **可选 pinned 镜像**（umbrella 读 `contracts/`；standalone 用 `vendor/`）；**不** 拥有契约真源 |
| **联调后置** | 业务页接 API 属于 **INTEGRATION 联调轨**（STU plan Step4+），**不得** 反向定义 WEB-PROFILE |

**唯一激活 / 验收盘**：

```bash
cd src/apps/web-admin
./scripts/activate.sh    # pnpm check + scripts/check_harness.py
```

Standalone 迁出后 **同一命令**，无需 FactoryOS 父仓。

---

## 1. 与错误决策的对照（废止）

| 废止 | 修正 |
|------|------|
| STU Step1 含 `web-admin` 脚手架 | STU Step1 **仅** `server/api` Studio RBAC；前端见本 plan |
| `devkit.profile` `ac_scope: STU-001` | 改为 **`WEB-PROFILE`** |
| WEB-S1 与 STU「并行对账」 | WEB-PROFILE **独立** AC `W-01～W-05` |
| 以 OpenAPI 某 path 是否实现驱动基座 | 基座用 **MSW + mock**；codegen 校验 **镜像新鲜度** 即可 |
| `src/tests/**` pytest 作为前端 S 级条件 | 前端验收盘 **仅** App 内 Vitest + harness |

---

## 2. 演进路线（纯前端 · 非业务）

| 阶段 | 内容 | AC | 状态 |
|------|------|-----|------|
| v1.6 | module-id · 样式 · charts · DevKit | — | ✅ |
| **v1.7 S1** | codegen 链 · Query · MSW · RTL | W-01～W-05 | ✅ 代码已落 · 待 WEB-PROFILE Verify |
| v1.8 S2 | Playwright 壳层 · size-limit | W-06～W-07 | 待 |
| v1.9 S3 | Storybook · RHF+Zod · sector 矩阵 | W-08～W-10 | 待 |
| **S** | standalone `activate.sh` 零父仓全绿 | W-11 | 待 |

实现细节见 [plan-web-admin-s1-base-v17.md](./plan-web-admin-s1-base-v17.md)（**仅** v1.7 分步 · 已去 STU 耦合）。

---

## 3. Harness 验收盘

```bash
cd src/apps/web-admin
pnpm check
python scripts/check_harness.py
```

Umbrella 可选：`./scripts/gate step --step N -k 'W-0N'`（**仅** 改 `src/apps/web-admin/**` 时）。

---

## 4. 与 STU / 联调轨关系

- **STU-001**：后端（**1a STU-API**）+ 浏览器联调（**1b STU-UI**）；pytest **不替代** 1b。
- **1b 联调**：业务 pages 接真 API；前置 **WEB-PROFILE v1.7+ / s5 已绿**；**仍属阶段 1 平台**，**不是** 阶段 2 h5-worker。
- **禁止**：在 STU step-stop / verify 中宣称「平台完成」或开 UX-001，除非 **1b** 闭合。
- **禁止**：在 STU step-stop / verify 中宣称 WEB-PROFILE 已结案，除非 `W-01～W-05` 独立 Verify 绿。
