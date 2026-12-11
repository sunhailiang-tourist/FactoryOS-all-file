# Verify 回合：WEB-PROFILE 整体架构 · 短板闭合复验

> **轨**：WEB-PROFILE · **与 STU 无对账**  
> **上轮**：`verify-1733-web-profile-architecture-reverify.md`（诚实短板：测试密度 8.9% · Storybook 1/7 · E2E 2 · §10 文档）  
> **Test 补齐**：`test-1740-web-profile-gap-close.md`  
> **落盘**：`verify-1745-web-profile-gap-close-reverify.md`（HHmm=1745）

- **Charter**：`plan-web-admin-profile-autonomy.md`
- **对照 AC**：`验收用例-WEB-PROFILE-前端工程自治.md` · W-00～W-11

---

## 1. 机械门禁（Verify 独立复跑 · 2026-07-06 17:45）

```bash
cd src/apps/web-admin && CI=true ./scripts/activate.sh     # exit 0 · ~40s
pnpm test:w11                                              # OK
pytest src/tests/web_profile/test_w11_standalone.py          # 5/5
python scripts/check_web_admin_harness.py                    # OK
```

| 阶段 | 本轮数据 | 上轮（verify-1733） | Δ |
|------|----------|---------------------|---|
| vitest | **27/27** · **16** files · 3.83s | 11/11 · 7 files · 2.09s | **+145%** 用例 |
| e2e | **10/10** · 17.2s | 2/2 · 4.9s | **+400%** 场景 |
| storybook:build | OK · **8** stories | OK · 1 story | **+700%** |
| vendor-mui | 298,205 B (**45.9%**) | 同 | — |
| harness | 12/12 绿 | 同 | — |
| W-11 | 5/5 + simulate 绿 | 同 | — |
| `activate.sh` | **exit 0** | exit 0 | ESLint 全绿（上轮 test-1733 曾报 playwright 缓存误扫 · **已不现**） |

---

## 2. AC 全表

| ID | 结果 | 证据 |
|----|------|------|
| W-00～W-11 | **Pass** | 上表 + vendor pin `core-v1.0.0` |

---

## 3. 短板闭合对账（Verify 独立度量）

| 短板（上轮） | Test 声称 | **Verify 实测** | 闭合？ |
|--------------|-----------|-----------------|--------|
| 文件级测试密度 8.9% | 15.2% | **16/106 = 15.1%** · 27 cases | ✅ **实质闭合**（+6.2pp） |
| Storybook 1/7 | 8 stories | **8**（7 页 + PageLoading） | ✅ **满覆盖** |
| ARCHITECTURE §10 | ✅ W-11 | §262 已标 **✅ WEB-PROFILE W-11** | ✅ |
| E2E 2 场景 | 10 | **10/10** · 六步路由 + 概览 + 侧栏 | ✅ |

### 3.1 代码规模（本轮）

| 指标 | 数值 |
|------|------|
| 手写 TS/TSX 文件 | **106**（+16 vs 上轮 90） |
| 手写 LOC | **2,772**（+398） |
| 测试文件（src 内） | **16** |
| Storybook stories | **8** |
| 页面模块目录 | **7** Studio 步 + shell |
| harness 机械项 | **12** |

### 3.2 质量金字塔（实测）

| 层 | 本轮 | 评价 |
|----|------|------|
| L0 静态 | tsc + eslint 0 | **满配** |
| L1 单元/组件 | 27 tests / 16 files | **A-**（基座 sector 已铺） |
| L2 E2E | 10 / 1 spec | **A-**（壳层 + 六步路由全覆盖） |
| L3 体积 | vendor 45.9% | **A+** |
| L4 Storybook | 8 / 7 页模块 | **A** |
| L5 harness | 12 项 | **S** |

---

## 4. 五维 + 可测试性（数据化 · 环比）

| 维度 | verify-1733 | **本轮** | 依据 |
|------|-------------|----------|------|
| 合理性 / 优雅 / 灵活 / 扩展 | A～A+ | **维持 A～A+** | 架构未改 · 仅补测 |
| 可用性 | A | **A** | activate ~40s（e2e 变长属预期） |
| **可测试性** | **B+**（8.9%） | **A-**（15.1%） | 27 vitest + 10 e2e |
| **文档一致性** | B+ | **A** | §10 已同步 |
| **可迁出性** | A+ | **A+** | W-11 仍 5/5 |
| **WEB-PROFILE AC** | S | **S** | W-00～W-11 全绿 |

### 4.1 综合等级

| 口径 | 等级 |
|------|------|
| 验收盘 + AC | **S** |
| 工程治理 | **S** |
| 测试成熟度（基座） | **A-**（由 B+ 升格） |
| **整体前端模板** | **S** |

---

## 5. 仍存在的诚实项（不降级 S · 联调后补）

| # | 项 | 数据 | 优先级 |
|---|-----|------|--------|
| 1 | 文件级测试密度 | **15.1%**（未达联调目标 30%） | P2 · STU Step4+ |
| 2 | RR v7 future flags | vitest stderr · 3 文件警告 | P3 |
| 3 | pnpm msw build scripts | install 警告 | P3 |
| 4 | 业务/API 正确性 | 仍 MSW mock · 无 live API 断言 | 联调轨 |

> **判定**：以上为 **基座阶段合理残余**，不构成架构或验收盘阻断；Test「S 级短板闭合」主张 **Verify 采纳**。

---

## 6. 结论（必填）

结论：通过

**架构等级认定**：**S 级（WEB-PROFILE）· W-00～W-11 全绿 · 短板闭合已 Verify 独立证实**

阻断理由（若有）：无

---

## 7. 建议

1. Dev 更新 `workflow_state.md`：WEB-PROFILE v1.7～W-11 + gap-close → **Verify 绿**。
2. 进入 STU 联调时：业务表单/API 深度测，文件级密度目标 **≥30%**。
3. 可选：ESLint ignore `.playwright-browsers/` 防回归（test-1733 曾踩坑 · 本轮未复现）。
