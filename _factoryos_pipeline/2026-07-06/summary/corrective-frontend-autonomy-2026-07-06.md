# 决策修正：web-admin 前端自治 · 2026-07-06

## 问题

此前将 **web-admin 基座** 与 **STU-001 Step1**、后端 RBAC pytest **混轨**，违反：

- 前端项目 **独立自治**、随时迁出
- 与后端 **唯一关联 = 联调阶段**
- 前后端 **规则不冗余**

## 修正动作

| 项 | 修正 |
|----|------|
| Profile | `ac_scope: STU-001` → **`WEB-PROFILE`** |
| 新 charter | `plan-web-admin-profile-autonomy.md` |
| 新 AC | `验收用例-WEB-PROFILE-前端工程自治.md` |
| STU plan Step1 | **仅** `server/api` Studio RBAC；移除 web-admin 交付 |
| WEB v1.7 plan | 去除 STU 并行 / OpenAPI 业务 path 驱动表述 |
| App 文档 | README · ARCHITECTURE · ENGINEERING 去 STU/D1 硬 Gate |
| workflow_state | 分列 **WEB-PROFILE 轨** 与 **STU 轨** |

## 验收盘（钉死）

```bash
cd src/apps/web-admin && ./scripts/activate.sh
```

## 未改（刻意）

- STU-001 业务 AC 与 pytest（后端 + 联调轨）
- 已落盘 verify / step-stop **历史文件**（加废止头注，不删审计链）
