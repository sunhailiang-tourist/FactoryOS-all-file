# browser-use × Chrome 自主摸路 — 草案（求证收敛稿）

**版本**：DRAFT-v0.1 · 2026-11-12  
**性质**：求证结论收敛 · 供正式方案抽取 · **非**开工令  
**主路径**：browser-use 1.x + 专用 Google Chrome（CDP）  
**明确**：本能力 **平台级独立**；与 REA 对接、Stagehand/Skyvern 固化/兜底 **不在本草案范围**

---

## 求证锁死的最强组合

专用 Chrome（独立 profile + loopback CDP）→ `Browser(cdp_url, keep_alive=True)` → `mode=ultrafast` + 保留视觉 + `js`/`cdp` → Cursor 兼容 LLM（难任务 high）→ 分阶段 `add_new_task` 跑通 **增删改查** → `output_model_schema` + workspace 结构化轨迹；`allowed_domains` 仅防跑外站。

## 平台一句话

任意项目的任意业务叶：在捕获浏览器就绪时，由平台 **BrowserExplore Port** 自主进页、发现控件、执行 CRUD 全链路尝试，并产出可验证的操作轨迹产物——**不绑厂商、不绑单叶、不依赖 REA**。

## 边界草稿

| 做 | 不做 |
|----|------|
| Chrome 附着 / 会话保持 | Browser Use Cloud 默认浏览器 |
| 站内 CRUD 摸路与轨迹 | REA scenario / HAR 转证（另轮） |
| 结构化 steps JSON | Stagehand 固化、Skyvern 视觉主路径（另轮） |
| 平台通用 Port + Adapter | 业务系统专名写进核心 |

## 待正式方案补齐

DoD · Port 契约 · 产物 Schema · 分阶段 AC · 诚实失败码 · 与现有 Job/叶盘挂载点（只挂接口）。

**正式方案（已出）**：同目录 `browser-use-Chrome自主摸路平台落地方案-2026-11-12.md`（PLAT-BU-v1.0.1）。  
本草案保留为求证收敛底稿；**开工以正式方案为准**。  
**补丁**：落地必建 `adapters/browser_use/rea_transfer/` 作 REA 对接中转站（本轮只建仓，不实现对接）。
