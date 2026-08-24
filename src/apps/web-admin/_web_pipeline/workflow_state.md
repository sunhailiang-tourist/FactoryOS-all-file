# WEB 工作流状态机

> Agent 收到关键词后更新；stamp 仅 `./scripts/web_gate` 可写。

```yaml
phase: STEP0
agent: web-dev
step: 0
plan:
test_plan:
materials: _web_pipeline/2026-08-18/plan/materials-1143-saas-平台作业流.md
step_stop:
test_regression:
verify:
updated: 2026-08-18
goal: 平台作业流（接入→管理→沉淀→复用→进入客户）· 登录两档
```

## 变更

- 2026-08-18 材料已齐 · `web_gate materials` 绿 → materials-1143 · Step0 待「可以继续」
- 2026-08-18 通读 docs/文档 对账：作业流 = Studio+Pack+租户 · 落盘 pm-1146
- 2026-08-18 Step2 实现停机 · 五域 AxAppShell + 首页 KPI/待办 · vitest 92 绿 · 相关 e2e 绿 · harness 仍红（figma_make_demo）· 待 WebTest/Verify
- 2026-08-18 可以继续 · Step2 五域壳 + 首页层次（口令跳过 web_gate start；Step1 Test 仍为需改进）
- 2026-08-18 WebTest Step1 验收 · 结论需改进（harness：figma_make_demo 未登记）· V-01/V-02 绿 · 待删除该目录后复验
- 2026-08-18 Step1 实现停机 · 登录 1:1 · vitest 7 绿 · e2e 哨兵 3 绿 · 待 WebTest/Verify
- 2026-08-18 视觉重构立项 · 材料/plan stamp 已对齐本轮
- 2026-08-17 WebTest 终轮回归 · 结论通过（test-1718）· 待可以提交（MVP 功能）
