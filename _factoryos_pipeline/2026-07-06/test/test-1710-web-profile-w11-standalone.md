# 测试用例与改动面：WEB-PROFILE W-11 Standalone S · 红测

- **对照 plan**：`_factoryos_pipeline/2026-07-06/plan/plan-web-admin-w11-standalone.md`
- **Charter**：`_factoryos_pipeline/2026-07-06/plan/plan-web-admin-profile-autonomy.md`
- **命名**：`test-1710-web-profile-w11-standalone.md`（HHmm=1710）
- **目的**：**新增** · W-11 standalone 红测驱动；**不** 破坏 W-00～W-10 umbrella 存量

## Gate A–G

| Gate | 结论 |
|------|------|
| A 复盘 | W-00～W-10 umbrella：`check_harness.py` OK · vitest 11/11 · S2/S3 见 `test-1702` |
| B 目的 | **新增** — W-11 迁出仓零父仓 activate 全绿 |
| C 协作 | 对齐 `plan-web-admin-w11-standalone.md` Step1～2；**禁止** STU gate 关键字 |
| D 质量 | Step 验收须评估 codegen 双路径 · vendor pin · bootstrap 自给 |
| E 接口 | **无** REST 新增；契约 **只读消费** vendor 镜像 |
| F 字段 | **无** Schema 破坏性调整 |
| G 命名 | 本文件 HHmm=1710 |

**风险**：低 — 仅 `src/apps/web-admin/**` + `src/tests/web_profile/**`（Test 红测，非 WEB-PROFILE 验收盘）

## 1. 改动文件（Test Agent 本轮）

| 路径 | 变更 | 职责 |
|------|------|------|
| `src/tests/web_profile/test_w11_standalone.py` | 新增 | W-11 红测（repo 级 · 只读断言） |
| `src/tests/web_profile/README.md` | 新增 | 说明与 WEB-PROFILE 验收盘边界 |

**钉死**：WEB-PROFILE **验收盘**仍为 `cd src/apps/web-admin && ./scripts/activate.sh`；本 pytest **不** 替代 App 内 Vitest/harness。

## 2. AC 用例

| ID | 标题 | 类型 | 期望（Dev 后） |
|----|------|------|----------------|
| W-11a | vendor 契约镜像 | 结构 | `vendor/factoryos-contracts/openapi/` 存在且 pin 可读 |
| W-11b | codegen 双路径 | 脚本 | `check_codegen_fresh.py` standalone 读 vendor |
| W-11c | simulate activate | 脚本 | `simulate_standalone_activate.sh` exit 0 |
| W-11d | harness 登记 | profile | `devkit.profile.yaml` 含 `standalone_ready` |
| W-11e | 红测全绿 | pytest | `test_w11_standalone.py` 全 PASS |

## 3. 红测命令（编码前 · 须 FAIL）

```bash
uv run pytest src/tests/web_profile/test_w11_standalone.py -v
# 预期：5 failed（W-11 未实现）
```

## 4. WEB-PROFILE 验收盘（存量 · 须保持绿）

```bash
cd src/apps/web-admin
CI=true pnpm codegen:check && pnpm exec vitest run && python scripts/check_harness.py
# 注：pnpm check 含 e2e · 本地需 Chrome；CI 沙箱 e2e 可能 EPERM
```

## 5. 与 plan 核对

| 项 | 结论 |
|----|------|
| 范围仅 web-admin + vendor | ✅ |
| 未改 `src/server/**` | ✅ |
| 未用 STU gate step 代替 | ✅ |
| 红测已落盘 | ✅ 待 Dev 变绿 |

## 6. 给 Dev

- 口令顺序：`确认规划` → `./scripts/gate test` → **`可以开始`**
- 实现后：`pnpm test:w11`（若 App 内登记）+ pytest 绿 → `【Test·Step N 验收】`
