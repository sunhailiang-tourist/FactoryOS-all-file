# ARW 产品主路径 — 全量目录 → 点选 → 真逆向

**生效**：2026-10-21（纠偏）  
**一句话**：**先**从目标系统抓取真实模块/功能目录并裁定可独立闭环叶；**再**按人点选执行真逆向。禁止夹具冒充目录，禁止跳过全量梳理直接试金石开拆。

---

## 1. 主路径（锁死）

```
双验通建项（Web+SQL）
    → 全量抓取功能目录（真源：金蝶菜单元数据 SQL；后续可叠加 REA 菜单行为）
    → 机器标「可独立候选 / 存疑 / 非闭环」
    → 业务 HITL 清洗确认（确认门）
    → 人点选模块/功能叶
    → 对该叶跑真逆向（REA ∥ SchemaCrawler ∥ 只读 SQL + 黄金对照）
    → 观测窗看真实 Job
```

| 必须 | 禁止 |
|------|------|
| 目录来自目标系统真源 | 用夹具几条「成交价」冒充全系统 |
| 先全量目录，再点选开拆 | 先试金石单叶跳过全景 |
| 开拆走证据 Adapter | 假阶段时间线当成功 |
| 未确认目录禁止逆向 | Chat 当主精度通道 |

---

## 2. 全量目录真源（本阶段）

**主通道**：项目 SQL Secret → 只读查询金蝶：

- `T_META_SUBSYSTEM` / `_L`（子系统）
- `T_META_CONSOLESUBFUNC` / `_L`（模块）
- `T_META_CONSOLEDETAIL` / `_L`（菜单功能）+ `FOBJECTID`（FormId）

产出：`系统 / 子系统 / 模块 / 功能` 树；`source_hint=sql:T_META_CONSOLEDETAIL`。

**闭环候选启发式（仅候选，人可改）**：有 FormId 且名称含查询/列表/回查等 → `closed_loop` 候选；报表/设置类默认非闭环；无法判定 → `suspect`。

**辅通道（后续）**：REA 登录抓主控台菜单，与 SQL 目录对账；差异进存疑。

---

## 3. 点选后再逆向

- 仅 `map_status=confirmed` 且叶 `confirmed` + `closed_loop` 可点「逆向」
- Job 必须调用真实 evidence / verify；失败显式码
- 夹具模式仅 `ARW_DISCOVER_MODE=fixture`（单测），UI 须打「演示」章

---

## 4. 页面

| 路由 | 用途 |
|------|------|
| `/projects/new` | 双验通 |
| `/projects/:id/map` | **全量真实目录** HITL；按钮文案「抓取全量功能目录」 |
| `/projects/:id/suspects` | 存疑裁定 |
| `/projects/:id/workbench` | 真 Job 观测 |

---

## 5. 真逆向增强（方案登记 · 2026-10-21）

平台「点逆向」增强指南：[`../02-技术架构/架构落地-优化步骤-真逆向Job增强.md`](../02-技术架构/架构落地-优化步骤-真逆向Job增强.md)（R0–R4：异步 Job · ExecuteBillQuery · 真源裁定 · 黄金闸 · capability.draft）。

**门禁以现行工程为准**：叶须 `sop_ready|rea_reachable` + 人工闭环 + 动词 → **升待命** → 方可逆向。  
R0–R1：启动 Job 落证据骨架；无匹配 HAR / 未跑 ≥3 黄金 → `needs_human`（**禁止假 succeeded**）。  
（本节早期「须 map confirmed」表述让位于待命目录可靠 / 独立 SOP 预核已落地门禁。）
