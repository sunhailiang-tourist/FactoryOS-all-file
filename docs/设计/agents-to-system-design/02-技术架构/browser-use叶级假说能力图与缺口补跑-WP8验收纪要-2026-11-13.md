# 能力图与缺口补跑 · WP8 验收纪要

**版本**：WP8-AC-**v1.0.0** · 2026-11-13  
**对照**：PLAT-BU-CFM-v1.1.0 · FD-BU-CFM-v1.0.0  
**叶盘产物根**：`browser_use/v1/能力图/`（直白中文）

---

## 1. 交付核对

| 项 | 状态 | 证据 |
|----|------|------|
| 真实层 Compile（无 R1 可跑） | ✅ | `cfm_compile` + 验收叶 `compile_status=full` |
| AI 建议 + 无出处丢弃 | ✅ | `cfm_enrich` + `test_cfm_align` |
| 摸路参考（无逐步剧本） | ✅ | `摸路参考.json` + AC-07 测 |
| 摸完强制缺口清单 | ✅ | phase_runner 钩子 + `缺口清单.json` |
| 覆盖率 ≠ L1 | ✅ | summary.`cfm` 与 `gate.qualified` 并列；工作台文案 |
| intent 归一（编辑/改为 + phase） | ✅ | 验收叶 L1 Q6 转绿 |
| Brief 读 field_allowlist | ✅ | expect_controls 非空 |
| 缺口补跑 API + 回写 | ✅ | 单条兼容；主路径见下 |
| 一键补跑 + 不拦跳过 + 清单结案 | ✅ | `run-batch` · `缺口补跑批次` · `缺口清单结案` · 工作台「一键补跑」（方案 v1.2） |
| 叶内中文目录 | ✅ | `能力图/` 下直白文件名 |

---

## 2. 验收叶抽象对账（专名不进常量）

| 指标 | 结果（本轮） |
|------|----------------|
| 真实层业务能力数 | 24 |
| 已 verified | 4 |
| coverage_real | ~0.17 |
| 开放缺口 | 20（required 约 6） |
| L1.qualified | true（与覆盖率正交） |
| prior_compare 旧 3 条 intent match | 仍可能 match；能力图已升维揭假完整 |

路径形态：

```text
{leaf}/browser_use/v1/能力图/
  真实层.json · AI建议.json · 对齐结果.json · 缺口清单.json
  摸路参考.json · 观察.json · 编译报告.json · 补足报告.json
  缺口补跑/{gap_id}.json
```

---

## 3. 自动化

```text
.venv/bin/pytest tests/test_cfm_*.py -q
→ 20 passed（含 gap_run + gap_batch/结案）

叶盘 smoke（员工任岗）：mark_gap_run_started → finalize_gap_runs_for_job
→ 写出 能力图/缺口补跑/gap_Audit.json；清单仍 20 开放（未 verified 不删）
```

---

## 4. 已知边界（诚实）

- 能力命中仍靠 step 文案含 display/id；细能力需补跑才能抬覆盖率  
- Enrich 无 LLM 时走文档启发式降级  
- AI→真实层升格本版不做  
- 缺口 autorun 默认关（须人手点补跑）

---

## 5. 结论

**WP8：方案核心闭环已验收通过。**  
假完整（数条 CRUD match）已被能力图分母 + 缺口清单打破；工作台可展示并触发补跑；补跑 Job 结束可回写 `缺口补跑/` 与清单状态。
