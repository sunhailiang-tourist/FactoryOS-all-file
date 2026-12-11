# CMNT-C 注释闭环 v2 · 交付摘要

- **plan**：`plan-1554-cmnt-c-comment-closed-loop.md`
- **时间**：2026-07-08

## 策略（双速双严）

| 时机 | 命令 |
|------|------|
| **git commit** | `check_comments.py --staged`（仅 staged 整文件 P0～P3） |
| **push / gate pr** | `check_comments.py --full` |

## 交付物

| 文件 | 作用 |
|------|------|
| `scripts/check_comments.py` | 统一验收入口 |
| `scripts/comment_fix.py` | `--staged --apply` 自动补骨架 |
| `scripts/comment_gate_git.py` | Git staged/changed 路径解析 |
| `scripts/comment_fix_lib.py` | Python/TS 补齐逻辑 |
| `.pre-commit-config.yaml` | commit=staged · pre-push=full |
| `contracts/comment-gate-spec.md` | v2.0.0 |

## 验证

| 项 | 结果 |
|----|------|
| `test_comment_gate_staged.py` | 7 passed |
| `test_comment_gate_rules.py` | 4 passed |
| `check_comments --full` | 193 py + 132 ts OK |
| E2E staged→fix→staged | FAIL→fix→OK |

## 日常 SOP

```bash
git add <files>
uv run python scripts/comment_fix.py --staged --apply   # 可选
uv run python scripts/check_comments.py --staged
git commit -m "..."
# push 前
uv run python scripts/check_comments.py --full
```

## 解锁

用户 **`可以继续`** → 解除 `blocked_until: CMNT-C08` → 可开 1b plan-1524
