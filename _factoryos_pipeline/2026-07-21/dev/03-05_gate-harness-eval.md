# Gate 结论：`gate-harness-eval`

- 时间(UTC): 2026-07-21T03:05:48Z → 2026-07-21T03:05:48Z
- exit_code: 0
- cmd: `/Users/sunhailiang/hasen-project/FactoryOS/.venv/bin/python3 /Users/sunhailiang/hasen-project/FactoryOS/scripts/check_harness_eval.py`

## stdout
```text
[OK] HE-01 plan 缺 Step 总览应失败 (expect_errors=True) — plan-he01.md: 缺少「## 4. Step 总览」— plan-template v2 硬要求（见 DEV-GATES Gate 3）
[OK] HE-02 最小合法 plan v2 应通过 (expect_errors=False) — no errors
[OK] HE-03 新功能材料 N/A 应失败 (expect_errors=True) — plan-he03.md: 类型=新功能 禁止「材料准入：N/A」
[OK] HE-04 新功能+materials 文件应通过 (expect_errors=False) — no errors
[OK] HE-05 UI 待实现应失败 (expect_errors=True) — plan-he05.md: UI 命中=是，缺少 §8.2 接口字段对账表
[OK] HE-06 step-stop 缺 UI 对账应失败 (expect_errors=True) — step-stop-0900-step1.md: 缺少「UI字段对账」自检项（第 11 项或 §4b；未命中须填 N/A）
[OK] HE-07 step-stop 缺运行时证据应失败 (expect_errors=True) — step-stop-0900-step1.md: 缺少「运行时证据」节（须填健康检查/日志/截图路径，或 `N/A`+理由） — 税则 FT-RUNTIME-EVIDENCE
[OK] HE-08 Verify 结论阻断不可当通过 (expect_errors=True) — verify-0900-step1.md: 结论=阻断 — 须「通过」才能继续联动链
[OK] HE-09 新功能禁止 materials mode=na (expect_errors=True) — /var/folders/1b/zr7sx3115nx6bw7wh6dqzqqh0000gp/T/tmpjmx3j7bl/plan-he09.md: 类型=新功能 禁止 materials.ok mode=na — 须 ./scripts/gate materials --materials <path>
[OK] HE-10 失败税则表完整可回灌 (expect_errors=False) — no errors

harness-eval 10/10 passed
Gate harness-eval OK
```

## stderr
```text

```
