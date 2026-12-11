# 审核纪要 · 目录抓取与独立 SOP 归零（2026-10-21）

## 现场证据

| 项 | 值 |
|----|-----|
| Meta 现状 | 3879 叶全部 `catalog_only`，`structure` 全空 |
| 磁盘报告 | `structure_precheck_report.json` 曾写 **sop_ready=1752 / blocked=2127** |
| 日志 | L1 曾 200；其后又有 `discover` 200；期间大量 `sqlite3.OperationalError: database is locked` |

## 根因（逐行）

1. **菜单叶又出现**：上一轮为修「空表」临时把 `menu_leaves` 列加回主表，违反「菜单叶不作主指标」门禁。  
2. **独立 SOP=0**：`discover_map` `DELETE` 全量 `map_nodes` 后重插，**不写 `sop_grade/structure_json`** → 预核被物理抹掉；磁盘报告未失效，造成「报告有数、界面为 0」的假象。  
3. **不健壮**：L1 在**同一 SQLite 写事务**内循环打金蝶 SQL（3879 次），长时间锁库 → 地图/列表 500，用户误以为失败后再点抓取，二次踩坑。

## 加固（已落地）

| 改动 | 作用 |
|------|------|
| 再抓取按 FormId 恢复预核/HITL | 禁止「点抓取 → SOP 全变 0」 |
| 无恢复时报告改 `.stale` | 禁过期报告冒充真相 |
| L1：先算后分批短事务写 | 解 `database is locked` |
| SQLite WAL + busy_timeout | 读写可并行 |
| summary.`catalog_phase` / `precheck_needed` | 机读阶段 |
| UI 隐藏菜单叶列；抓取确认；阶段提示 | 主指标回归 SOP |

## 操作建议（当前试金石项目）

数据已被再抓取清空，**须再跑一次 L1**（现已可与读请求并存）。跑完后独立 SOP 应回到千级（非 0）。

---

## 全链路复盘加固（第二轮 · 2026-10-21）

| 漏洞 | 修复 |
|------|------|
| discover 空结果仍可能 DELETE | 空树 / 无功能叶 → 拒绝覆盖 |
| discover 非显式事务 | `BEGIN IMMEDIATE` + rollback |
| discover∥L1 并发互踩 | `catalog_job_lock` |
| L1 同 FormId 重复打金蝶库 | FormId 级 structure cache |
| L1 报告「sop_ready」=叶数，UI=去重 | 报告对齐 summary 去重，另报 `*_leaves` |
| 子系统 `kind=module` 灌水模块表 | 改为 `subsystem` |
| 前端 500 非 JSON 崩 | `apiClient` 安全解析 |
| non_sop 仅在有 FormId 时拦 | 名称命中即 blocked |
