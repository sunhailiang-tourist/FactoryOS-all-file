# WEB 工作流状态机

> Agent 收到关键词后更新；stamp 仅 `./scripts/web_gate` 可写。

```yaml
phase: AWAITING_SUBMIT
agent: web-test
step: final
plan: _web_pipeline/2026-08-13/plan/plan-1716-mvp-管理端智能城市演示.md
test_plan: _web_pipeline/2026-08-13/test/test-1636-step8-city-polish.md
materials: _web_pipeline/2026-08-13/plan/materials-1649-mvp-闭环演示前端.md
step_stop: _web_pipeline/2026-08-13/step-stop/step-stop-1652-step8.md
test_regression: _web_pipeline/2026-08-13/test/test-1718-final-regression.md
verify: _web_pipeline/2026-08-13/verify/verify-1709-step8.md
updated: 2026-08-17
goal: MVP 管理端闭环演示（Mock+全节点模拟AI·不做H5）
```

## 变更

- 2026-08-17 WebTest 终轮回归 · 结论通过（test-1718）· activate 绿 · vitest 83 · e2e 42 · harness-eval 10/10 · 待可以提交
- 2026-08-17 WebVerify Step8 · PASS（verify-1709）
- 2026-08-17 WebTest Step8 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step8 实现停机 · vitest 6 绿 · e2e 12+42 绿 · pnpm check 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step8 先红已落盘（test-1636）· 待可以开始
- 2026-08-17 Step7 链闭合 · `web_gate step --step 7` 绿 · 待 Step8 WebTest 先红
- 2026-08-17 WebVerify Step7 · PASS（verify-1631）
- 2026-08-17 WebTest Step7 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step7 实现停机 · vitest 8 绿 · e2e 3 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step7 先红已落盘（test-1604）· 待可以开始
- 2026-08-17 Step6 链闭合 · `web_gate step --step 6` 绿 · 待 Step7 WebTest 先红
- 2026-08-17 WebVerify Step6 · PASS（verify-1557）
- 2026-08-17 WebTest Step6 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step6 实现停机 · vitest 5 绿 · e2e 3 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step6 先红已落盘（test-1546）· 待可以开始
- 2026-08-17 Step5 链闭合 · `web_gate step --step 5` 绿 · 待 Step6 WebTest 先红
- 2026-08-17 WebVerify Step5 · PASS（verify-1534）
- 2026-08-17 WebTest Step5 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step5 实现停机 · vitest 5 绿 · e2e 3 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step5 先红已落盘（test-1511）· 待可以开始
- 2026-08-17 Step4 链闭合 · `web_gate step --step 4` 绿 · 待 Step5 WebTest 先红
- 2026-08-17 WebVerify Step4 · PASS（verify-1500）
- 2026-08-17 WebTest Step4 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step4 实现停机 · vitest 15 绿 · e2e 3 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step4 先红已落盘（test-1444）· 待可以开始
- 2026-08-17 Step3 链闭合 · `web_gate step --step 3` 绿 · 待 Step4 WebTest 先红
- 2026-08-17 WebVerify Step3 · PASS（verify-1428）
- 2026-08-17 WebTest Step3 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step3 实现停机 · vitest 3 绿 · e2e 2 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step3 先红已落盘（test-1155）· 待可以开始
- 2026-08-17 Step2 链闭合 · `web_gate step --step 2` 绿 · 待 Step3 WebTest 先红
- 2026-08-17 WebVerify Step2 · PASS（verify-1148）
- 2026-08-17 WebTest Step2 验收 · 结论通过 · 待 WebVerify
- 2026-08-17 Step2 实现停机 · vitest 8 绿 · e2e 3 绿 · harness 绿 · 待 WebTest/Verify
- 2026-08-17 WebTest 模式启动 · Step2 先红已落盘（test-1133）· 待可以开始
- 2026-08-17 WebTest Step2 验收 · 结论阻断（无实现/无 step-stop/无 code.ok）· 待先红
- 2026-08-17 Step1 链闭合 · `web_gate step --step 1` 绿 · 待 Step2 WebTest 先红
- 2026-08-17 WebVerify Step1 · PASS（verify-1106）
- 2026-08-17 WebTest Step1 复验 · 结论通过 · 待 WebVerify
- 2026-08-17 WebTest Step1 验收 · 结论需改进（harness 未绿）· 已回修闭合
- 2026-08-14 Step1 实现停机 · vitest 5 绿 · 待 WebTest/Verify
- 2026-08-13 WebTest Step1 · test.ok
- 2026-08-13 确认规划 · plan.ok
- 2026-08-13 材料已齐 · materials.ok
- 2026-07-21 WEB L4
