# 预开发说明：web-admin · WEB-PROFILE Standalone S（W-11）

> **Charter**：[plan-web-admin-profile-autonomy.md](./plan-web-admin-profile-autonomy.md) · 阶段 **S**  
> **日期**：2026-07-06  
> **轨名**：**WEB-PROFILE**（与 STU-001 **无对账**）  
> **对照契约**：`contracts/acceptance/验收用例-WEB-PROFILE-前端工程自治.md` · **W-11**  
> **前置**：W-00～W-10 已在 umbrella 模式绿（`test-1702` · S1 `test-1508`）

## 1. 迭代目标

迁出仓 **零父仓** 条件下，`./scripts/activate.sh` 与 umbrella 内 **同等质量**：

1. `cp devkit.manifest.standalone.yaml devkit.manifest.yaml` 后，repo 根 = `web-admin` 根
2. 契约镜像改读 `vendor/factoryos-contracts`（pin `core-v1.0.0`），`pnpm codegen:check` 仍绿
3. `bootstrap_standalone.py` 从 `devkit/kernel/` 快照 bootstrap `.cursor` · `_factoryos_pipeline` · `scripts/gate`
4. `scripts/simulate_standalone_activate.sh`（CI/红测）在无 FactoryOS 父路径时可复现 activate 全绿
5. `devkit.profile.yaml` 登记 `standalone_ready` harness check

**禁止**：依赖 `../../../contracts/` 硬编码路径作为 standalone 唯一真源；**禁止** STU pytest 作为本 Step 验收盘。

## 2. AC 对账

| AC ID | 标题 | 验证 |
|-------|------|------|
| W-11 | Standalone S | 迁出仓 `activate.sh` 零父仓全绿 |

## 3. 分步计划

### Step 1 — vendor 契约镜像 + codegen 双路径

| 项 | 内容 |
|----|------|
| AC | W-11（契约子项） |
| 交付 | `vendor/factoryos-contracts` 占位或 submodule 说明 · `check_codegen_fresh.py` umbrella/standalone 双路径 |
| 验收盘 | `python scripts/check_standalone_ready.py`（子项 vendor） |

### Step 2 — simulate activate + harness 登记

| 项 | 内容 |
|----|------|
| AC | W-11 |
| 交付 | `simulate_standalone_activate.sh` · `devkit.profile` `standalone_ready` · `check_harness.py` 接线 |
| 验收盘 | `pnpm test:w11` 绿 · `cd src/apps/web-admin && ./scripts/activate.sh`（umbrella 仍绿） |

## 4. 验收盘（钉死）

```bash
cd src/apps/web-admin
./scripts/activate.sh
# standalone 迁出后同一命令，FACTORYOS_ROOT=本仓根
```

Test 红测（非验收盘）：`uv run pytest src/tests/web_profile/test_w11_standalone.py -v`
