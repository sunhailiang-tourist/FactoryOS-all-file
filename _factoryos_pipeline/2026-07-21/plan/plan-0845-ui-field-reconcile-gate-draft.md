# 草案 · UI/原型字段对账硬门禁（纪律层回补）

- **日期**：2026-07-21
- **状态**：**已落地**（用户确认落地 · 2026-07-21）+ **harness 已同步**
- **真源**：`.cursor/factoryos/STEP0.md` · `templates/plan-template.md` §8 · `step-stop-template.md` · `DEV-GATES.md` · `TEST-GATES.md` · `factoryos-dev-workflow.mdc`
- **机械**：`scripts/check_plan_spec.py`（`gate plan`）· `step_chain_lib.check_step_stop_ui_gate`（`gate step` 链）
- **目的**：服务端**新增/改响应面的业务接口**时，按需求资料做像素级字段对账，保证契约与实现不漏字段；命中时强制，未命中写 N/A
- **口径**：与 **server 业务 API 开发强关联**；core / 纯前端 → N/A
- **前置**：新功能须先过 **材料准入**（`材料已齐`）再 Step 0；本门禁为材料齐备后的接口字段像素对账

## 决策落地（D1–D4 均按草案默认）

| # | 结论 |
|---|------|
| D1 | 服务端接口契约开发命中范围 |
| D2 | 自检 10→11 项（UI 字段对账） |
| D3 | 已同步三套 devkit kernel |
| D4 | Test Step/终轮已加核对句 |

## 适用范围（摘要）

须同时：server 接口字段形状有变 + 有图/标注资料 + 字段需进 request/response。  
详见真源 `STEP0.md` §UI / 原型字段对账。
