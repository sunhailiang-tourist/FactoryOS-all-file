# 注释债基线扫描 · 2026-07-08

> Step 0 落盘 · 全量 `check_python_comments.py`（`src/server/os_core` + `src/server/api`）

## 摘要

| 指标 | 值 |
|------|-----|
| 扫描 `.py` 文件 | 193 |
| 已绿文件 | 37 |
| 有违规文件 | 156 |
| 违规条目 | **647** |
| 已强制路径（绿） | 9 |

## 违规类型分布

| 类型 | 约计 |
|------|------|
| 文件头缺标签 | 391 |
| 公开函数缺功能/业务 | 119 |
| 文件头过短 | 87 |
| 缺 docstring | 40 |

## 分批（详见 `contracts/python_comment_backfill_batches.yaml`）

| 批次 | 违规 | 有问题文件 |
|------|------|------------|
| B2 api/modules | 370 | 83 |
| B3 api/config | 115 | 28 |
| B1b 横切 os_core | 29 | 9 |
| B1a Studio 主链余 | 24 | 6 |
| B3 api 其他 | 21 | 6 |
| B1 connector_sdk | 20 | 7 |
| B1 graph_service | 19 | 4 |
| B0 shared_contracts | 19 | 7 |
| B3 application | 12 | 2 |
| B1 rule_engine | 11 | 2 |
| B0 tenant_service | 7 | 2 |

## 下一步

执行 [plan-0910-server-comment-debt-closure.md](../plan/plan-0910-server-comment-debt-closure.md) Step 1～5；**1b 开工前 CMNT-07 须绿**。
