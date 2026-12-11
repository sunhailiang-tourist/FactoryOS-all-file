# 预开发说明：Harness L4 外环落地

- **类型**：重构优化
- **材料准入**：N/A（Harness 元改动 · materials.ok mode=na）
- **目标**：落地 harness-eval / 失败税则 / PostToolUse 传感器 / 运行时证据 / GC

## 2. AC 对账表（必填）

| AC ID | 标题 | 本 plan 覆盖 |
|-------|------|--------------|
| G-01 | Gate / harness 治理 | 是（脚本与门禁，非业务 API） |

## 4. Step 总览（必填 · 一眼看全部分步）

| Step | 名称 | 解决什么问题 | 接口 | 关键函数/模块 | UI | 文件数 | 验收 |
|------|------|--------------|------|---------------|-----|--------|------|
| 1 | L4 外环 | 缺 eval/税则/传感器/证据/GC | 无 HTTP | harness_eval_lib 等 | 否 | ~12 | `gate harness-eval` |

## 6. 分步详表

### Step 1 — L4 外环

#### 6.1 本 Step 功能

落地 P0–P2：10 题 eval、FT 税则、post-edit-sensor、step-stop 运行时证据、harness_gc。

#### 6.2 接口

无（不改 OpenAPI / 业务路由）。

#### 6.3 函数（新增 / 修改）

| 符号 | 文件路径 | 新增/改 | 作用 |
|------|----------|---------|------|
| `run_all` | `scripts/harness_eval_lib.py` | 新增 | 跑黄金题 |
| `TAXONOMY` | `scripts/failure_taxonomy_lib.py` | 新增 | 失败税则 |
| `scoped_check` | `scripts/sensor_scoped_check.py` | 新增 | 编辑后传感器 |
| `check_step_stop_runtime_evidence` | `scripts/step_chain_lib.py` | 新增 | 运行时证据门禁 |
| `gate_harness_eval` | `scripts/gate_cli.py` | 新增 | CLI 入口 |

#### 6.4 文件落位

| 路径 | 新/改 | 是否合理 | 有无重复 | 说明 |
|------|-------|----------|----------|------|
| `scripts/harness_eval_lib.py` | 新 | 是 | 无 | 与 check_plan_spec 同层 |
| `scripts/check_harness_eval.py` | 新 | 是 | 无 | CLI |
| `scripts/failure_taxonomy_lib.py` | 新 | 是 | 无 | 税则真源 |
| `scripts/harness_gc.py` | 新 | 是 | 无 | GC |
| `.cursor/hooks/post-edit-sensor.py` | 新 | 是 | 替代 hint | 强传感器 |
| `.cursor/factoryos/HARNESS-EVAL.md` | 新 | 是 | 无 | 文档 |
| `.cursor/factoryos/FAILURE-TAXONOMY.md` | 新 | 是 | 无 | 税则镜像 |
| `src/tests/workflow/test_step_chain_gate.py` | 改 | 是 | 无 | fixture 补证据 |

#### 6.5 怎么用

```bash
./scripts/gate harness-eval
./scripts/gate harness-gc
```

#### 6.6 入参数据结构

| 字段 | 类型 | 说明 |
|------|------|------|
| `--case` | str | 可选 HE-ID |

#### 6.7 返回数据结构

| 字段 | 说明 |
|------|------|
| exit 0/1 | 全绿 / 有回退 |
| stdout | 逐题 OK/FAIL |

#### 6.8 gate step 命令

```bash
./scripts/gate harness-eval
```

（本 plan 无业务 Step 编码；不跑业务 `gate step`。）

## 7. 红线

- 不改 `src/server/os_core` / `src/server/api` 业务实现
- 不手写 `.gates/*.ok`

## 8. UI / 原型字段对账

- **命中判定**：否（无 HTTP/UI）
