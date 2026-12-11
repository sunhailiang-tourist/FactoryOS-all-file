# Step 停机：Step 5 — CMNT-04～07 B3 终轮 + 全量门禁硬化

- **plan**：`_factoryos_pipeline/2026-07-08/plan/plan-0910-server-comment-debt-closure.md`
- **时间**：2026-07-08

## 1. Step 标识

Step 5 — B3：`api/config` · `api/application` · `api/router` · `main` + os_core 残留 · **全量 0 违规**

## 2. 改动文件

| 类别 | 数量 | 说明 |
|------|------|------|
| B3 `*.py` | 38 | 文件头 + middleware dispatch + handler doc |
| 回填脚本 | 1 | `scripts/backfill_api_config_comments.py` |
| 门禁硬化 | 3 | `check_static_quality` · `check_harness` 全量注释 · `enforced_paths` 31 条 |
| 测试 | 1 | 启用 CMNT-04 · CMNT-05 pytest |

## 3. AC

| AC ID | 结果 |
|-------|------|
| CMNT-04 | ✅ B3 config+application 0 违规 |
| CMNT-05 | ✅ **全量 src/server 0 违规** |
| 注释债 | 153→**0** |
| pytest | **145 passed** · 2 skipped |
| static | ruff + pyright + 全量 comment OK |

## 4. 门禁硬化

- `check_static_quality.py`：`python_comments` 改全量（非 `--gate`）
- `check_harness.py`：step/full tier 全量注释扫描
- `enforced_paths`：+19 controllers · B3 关键路径

## 5. 1a.5 结案条件

Test → Verify（五问抽检 ≥30 函数）→ `./scripts/gate step --step 5 -k 'CMNT-05'` → **`可以继续`** → 解锁 **1b STU-UI**
