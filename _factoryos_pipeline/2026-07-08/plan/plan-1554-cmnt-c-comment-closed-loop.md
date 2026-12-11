# 预开发说明：CMNT-C · 注释闭环 v2（增量严审 + 自动补齐）

- **日期**：2026-07-08
- **阶段**：**CMNT-C**（注释治理专项 · **硬前置 1b STU-UI 联调**）
- **用户决策**：**先不做 Studio 联调**；在用户 **`确认规划 CMNT-C`** 并完成本专项前，**禁止**进入 `plan-1524` 实现
- **对照契约**：`contracts/comment-gate-spec.md`（将升 v2.0.0）· `docs/文档/架构/编码绝对门禁.md` §3
- **硬 Gate**：commit 仅严审 **staged**；PR/`gate pr` **全量**兜底；`comment_fix --staged` 可一键补齐骨架

## 1. 迭代目标

把注释从「全量扫仓 + 手工补」升级为 **四层闭环**：

```text
生成（comment_fix --staged）→ 校验（check_comments --staged）→ 拦截（pre-commit）
    → 兜底（pre-push / gate pr --full）
```

**核心策略（用户拍板）**：

| 时机 | 扫什么 | 严格度 |
|------|--------|--------|
| **git commit** | **仅 staged** 业务文件（整文件 P0～P3） | 严格 |
| **git push / gate pr** | 全量 server + 前端 src | 严格（防债回流） |
| 未 stage 的脏文件 | 不拦 commit | — |

## 2. AC 对账表

| AC ID | 标题 | 本迭代 | 验证方式 |
|-------|------|--------|----------|
| CMNT-C01 | `--staged` 只审本次提交 | 是 | 仅 stage 1 个违规 `.py` → pre-commit FAIL；unstaged 违规不拦 |
| CMNT-C02 | Python staged P0～P3 | 是 | `check_comments.py --staged` 覆盖 os_core/api |
| CMNT-C03 | TS staged P0/P2/P3 | 是 | staged `web-admin` `.ts` 文件头 + export JSDoc |
| CMNT-C04 | `comment_fix --staged --apply` | 是 | 新文件缺注释 → fix 后 `--staged` 绿 |
| CMNT-C05 | pre-commit 改造 | 是 | commit 不跑全量 `python_comments`；pre-push 仍全量 |
| CMNT-C06 | 规格 v2 + 文档同步 | 是 | `comment-gate-spec.md` v2 · ACTIVATION · scripts/README |
| CMNT-C07 | 单测锁 staged 行为 | 是 | `test_comment_gate_staged.py` ≥6 cases |
| CMNT-C08 | 1b 解锁条件 | 是 | CMNT-C 全 Step 绿 + 用户 **`可以继续`** → 才开 `plan-1524` |

**回归保绿**：现有 `test_comment_gate_rules.py` · CMNT-05 全量 · `gate pr`

## 3. 红线对账

| 红线 | 本迭代 | 负向测试 |
|------|--------|----------|
| 禁止 CI 静默改业务代码 | `comment_fix` 仅本地 `--apply` | CI 不调用 fix |
| 编码绝对门禁 §3 | staged 与 full 规则一致 | 同一文件 staged/full 结果一致 |
| 1b 不抢跑 | workflow `blocked_until: CMNT-C08` | 无 `studio-*` 业务 UI 改动 |

## 4. 交付物清单

| 文件 | 作用 |
|------|------|
| `scripts/check_comments.py` | 统一入口：`--staged` / `--changed` / `--full` |
| `scripts/comment_fix.py` | 增量自动补：Python + TS staged |
| `scripts/comment_gate_lib.py` | 增 `git_staged_paths()` 工具（或 `comment_gate_git.py`） |
| `scripts/devkit/comment_gate_ts_lib.py` | 增 `check_files(paths)` 单文件列表模式 |
| `.pre-commit-config.yaml` | staged 注释 hook；static_quality 注释拆出 |
| `contracts/comment-gate-spec.md` | v2.0.0 两层门禁说明 |
| `src/tests/workflow/test_comment_gate_staged.py` | staged 行为单测 |

## 5. 分步计划

### Step 1 — `check_comments.py` 三层模式

| 项 | 内容 |
|----|------|
| AC ID | CMNT-C01～C03 |
| 行为 | `--staged`：`git diff --cached --name-only` 过滤 `.py`/`.ts`/`.tsx`；无文件则 OK |
| Python | 对 staged 列表跑 `comment_gate_lib.check_file_rules`（整文件） |
| TS | 对 staged 列表跑 `check_ts_file` + harness 文件头（或复用 `frontend_contract_lib`） |
| Harness | `pytest test_comment_gate_staged.py` · 手工 `git add` 夹具验证 |
| 风险 | 重命名/仅 mode 变更需覆盖单测 |

### Step 2 — `comment_fix.py` 增量补齐

| 项 | 内容 |
|----|------|
| AC ID | CMNT-C04 |
| 行为 | `--staged` + `--dry-run` / `--apply`；合并 backfill 逻辑为函数级 API |
| Python | 文件头模板 · 公开函数 doc · Field description 占位 · 复杂体 `#` 骨架 |
| TS | 七标签文件头 · export JSDoc · `//` 块注释骨架 |
| Harness | 新建夹具文件 → fix → check `--staged` 绿 |
| 风险 | 禁止覆盖已有合格注释；仅补缺失项 |

### Step 3 — pre-commit / pre-push 分层

| 项 | 内容 |
|----|------|
| AC ID | CMNT-C05 |
| pre-commit 新增 | `factoryos-comments-staged` → `check_comments.py --staged` |
| pre-commit 调整 | `check_static_quality.py` **移除**内嵌全量 `python_comments`（或 `--no-comments`） |
| pre-push 新增/保留 | `check_comments.py --full` 或依赖现有 harness full |
| Harness | 模拟 commit：stage 违规文件 → hook FAIL |
| 风险 | 开发者需 `pre-commit install` 刷新钩子 |

### Step 4 — 规格 · 文档 · 1b 解锁

| 项 | 内容 |
|----|------|
| AC ID | CMNT-C06～C08 |
| 文档 | `comment-gate-spec.md` v2 · `编码绝对门禁.md` · `ACTIVATION.md` · `.cursor/rules/编码绝对门禁.mdc` |
| workflow | `blocked_until` 解除 · `current_stage` 保持 `1b_stu_ui` 但 **phase=WAIT_CONFIRM** |
| 交付 | `summary/cmnt-c-closure-delivery.md` |
| Harness | `gate pr` 绿 · CMNT-C07 单测绿 |

## 6. Harness 验收盘（全局）

```bash
# 开发日常（commit 前）
uv run python scripts/comment_fix.py --staged --apply   # 可选
uv run python scripts/check_comments.py --staged        # pre-commit 同款

# PR / 交付
uv run python scripts/check_comments.py --full
uv run pytest src/tests/workflow/test_comment_gate_staged.py src/tests/workflow/test_comment_gate_rules.py -q
./scripts/gate pr
```

## 7. 与 1b 关系

```text
1a.5 注释债 ✅ → CMNT-C 闭环（本 plan）→ 用户 可以继续 → 1b STU-UI plan-1524
```

**本专项完成前**：不实现 Studio 六步 UI · 不改 `pages/studio-*` 业务逻辑。

## 注释门禁（须满足）

本 plan 实施时自身遵守 P0～P3；新脚本须有文件头中文注释。
