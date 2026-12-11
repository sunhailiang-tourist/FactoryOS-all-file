# WEB-PROFILE 回归 · Test 验收计划 · web-admin v1.7

> **2026-07-06 修正**：**废止** 与 STU-001 并行对账。真源 [WEB-PROFILE AC](../../contracts/acceptance/验收用例-WEB-PROFILE-前端工程自治.md)

- **对照 plan**：`_factoryos_pipeline/2026-07-06/plan/plan-web-admin-profile-autonomy.md` · [v1.7 分步](../plan/plan-web-admin-s1-base-v17.md)
- **对照 step-stop**：`step-stop/step-stop-web-admin-s1-v17.md`
- **验收盘**：`cd src/apps/web-admin && ./scripts/activate.sh`

---

## 范围

| 验 | `src/apps/web-admin/**` · WEB-PROFILE W-01～W-05 |
|----|------|
| **不验** | `src/server/**` · STU pytest · 联调 |

---

## 命令

```bash
cd src/apps/web-admin
pnpm check
python scripts/check_harness.py
```

---

## AC 对账

| ID | 期望 |
|----|------|
| W-00 | `activate.sh` 全绿 · `ac_scope: WEB-PROFILE` |
| W-01 | codegen fresh |
| W-02 | Query bootstrap + 示例 hook（MSW） |
| W-03 | query_layer_boundary |
| W-04 | RTL ≥1 绿 |
| W-05 | ARCHITECTURE · ENGINEERING · profile |

**废止**：`pytest -k STU-09` 作为 WEB-PROFILE 通过条件。

---

## 结论模板

- WEB-PROFILE **W-00～W-05 全绿** · `pnpm check` · `check_harness.py` **OK**
