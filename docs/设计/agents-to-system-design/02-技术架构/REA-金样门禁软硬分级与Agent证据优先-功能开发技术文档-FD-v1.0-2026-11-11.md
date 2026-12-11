# REA · 金样门禁软硬分级与 Agent 证据优先 · 功能开发技术文档（FD）

**版本**：FD-GOLD-SOFT-v1.0.4 · 2026-11-11  
**相对 v1.0.3**：兜底再核一次挖尽——G2≡C4（含 hard_pass）；§1.2 禁伪 live 与 §7.2 同构；`report_reason_count` 对齐盘面=2；A4 补成交价单测 A-T5；产品意图「不拒收 HAR」。  
**策略真源**：[`REA-金样门禁软硬分级与Agent证据优先-修改策略-2026-11-11.md`](./REA-金样门禁软硬分级与Agent证据优先-修改策略-2026-11-11.md)（**策略-v0.2.1**）  
**关联**：[`REA-资料切片与活证印证闭环-功能开发技术文档-FD-v1.0-2026-11-11.md`](./REA-资料切片与活证印证闭环-功能开发技术文档-FD-v1.0-2026-11-11.md)（印证包；本 FD **不**改 binding）  
**本文角色**：策略 **无折扣**可编码规格；**1:1** 落码；冲突以策略 + 本文为准。  
**编码门禁**：授权前禁止改业务码。口令：`确认金样软硬分级策略，可以开始`

**产品意图（钉死）**：

```text
不限制 REA 能力上限；核验层不得卡死执行层
→ 金样池后置净化（不拒收 HAR；所有 extract 调用方继承）
→ 行级：可用金样 ∪ 功能包库表；皆无 → skipped（不挡已执行）
→ 有可用真行就核（可 <MIN）+ seed_incomplete；没有就 skip/library
→ Agent：印证包+资源图契约记账核对；禁止当行级金样；miss/mismatch 不挡
→ 不新增 R5 相位；禁假绿（local_db 下任意 gold_align 不得伪 live）
```

**基线实据（2026-11-11）**：

| 项 | 值 |
|----|-----|
| 触发叶 | `…/公共资料/岗位信息` · Job `4b59cd6a-400b-452d-a5a2-4609050ad364` |
| samples | 20 = 可用 raw 列表 11 + dict raw 9 |
| `cap_biz_row` | 11（payload 含 FNumber/FName） |
| `live_verify` | `ok=false` · 仅 `gold_row_unnormalizable[11..19]` · cases 0–10 pass · 有 `checked_at` |
| 印证包 | openapi=`exact` · sql=`miss` · 无 rows |
| 资源图包 | coverage.state=`S1` · aligned=true · channels_hit含 openapi+sql_schema（**与印证 sql=miss 可 diverge**） |
| 资源图报告 | coverage 与包等值；`reasons`=`["autofill_skipped|manifest_present","pack_ok"]` → count=**2** |
| `GOLD_SAMPLES_MIN` | **2**（`reverse_jobs.py`；不改数值） |

**工程根**：

```text
docs/设计/agents-to-system-design/07-工程实现/后端-api/
docs/设计/agents-to-system-design/07-工程实现/前端-web/
```

---

## 0. 落码顺序

| 序 | 章 | 策略 |
|----|----|------|
| 1 | §1 架构/爆破半径 | — |
| 2 | §2 配置/类型 | B5 |
| 3 | §3 A 净化 | A |
| 4 | §4 B soft align | B |
| 5 | §5 C+D 接线 | C/D |
| 6 | §6 E′ Agent | E′ |
| 7 | §7 FE | C3/C4/G4 |
| 8 | §8 准改清单 | — |
| 9 | §9 单测 | — |
| 10 | §10 DoD | — |
| 11 | §13 兜底对账 | — |

落码包：§3→§4→§5→§6→§7 → §9 绿 → §10 岗位 R5 soft 绿。

---

## 1. 总架构与爆破半径

### 1.1 数据流

```text
执行层（不限 REA）：capture/scenario/CDP/CLI/HAR
       ↓
extract_gold_rows_from_har ──A──► 仅可用标量 raw（enrich/gold_from_har 等调用方一并生效）
       ↓
R3 advance：usable 计数 ──D──► soft 默认：usable<MIN 仍写 R4 + seed_incomplete
       ↓
R5：代码包+init+lookup(local_db=库投影为 EQ)
       + align_gold_to_eq(policy) ──B──
       + soft 禁止 gold_samples</aligned_gold< 单票否决
       + agent_corroboration ──E′──（记账不挡）
       ↓
无硬红 → r5_code_verified + gold_align=* ；有硬红 → r5_blocked
       ↓
FE 展示 gold_align / skipped / agent_corroboration / checked_at
```

### 1.2 相位（硬）

| 允许 | 禁止 |
|------|------|
| `r5_code_verified` / `r5_blocked` | 任何新 phase 字符串 |
| `status=needs_human` | soft/skip/library_pass/hard_pass → `succeeded`（未人收） |
| `live_verify.gold_align` | `local_db`/非真 live 下**任意** `gold_align`（含 hard_pass）文案宣称「真 live 已查目标系统」（≡C4/G2） |

### 1.3 准改 / 禁改

| 模块 | 可以 | 不可以 |
|------|------|--------|
| `adapters/rea/__init__.py` | A 过滤 extract | 拒 HAR；改 scenario/CDP/CLI 上限 |
| `r5_code_package.py` | policy/align/count API | 改 MVC 主生成；改表结构（只读 count） |
| `reverse_jobs.py` | R3/R5 soft 门；live_verify 字段 | 新 phase；改 R2；改 closure full/slice |
| 印证/资源图 | **只读** | 当行级金样；写 binding |
| FE | 展示字段 + R5 error | 新 phase Chip |
| `src/server/**` | — | 禁碰 |

### 1.4 无关锁

`test_chain_rea_compare` · `test_web_rea_orchestrate` · `test_units_advance_and_r5`（unit/slice）· 成交价 `{in,out}`（A 只滤 raw 抽取，不改 normalize 异形分支）

---

## 2. 配置 / 类型

### 2.1 `ARW_GOLD_ALIGN_POLICY`

| 值 | 默认 | 含义 |
|----|------|------|
| `soft` | **是** | 本文默认；R3 D3 放行；R5 soft 对齐 |
| `strict` | 否 | 旧行为回滚；R3 usable&lt;MIN → `r3_gold_blocked` |

`resolve_gold_align_policy() -> Literal["soft","strict"]`（非法→`soft`），放 `r5_code_package.py`，`reverse_jobs` import。

### 2.2 常量

`GOLD_SAMPLES_MIN = 2`（`reverse_jobs.py`）**不改数值**。

### 2.3 `gold_align`

| 值 | 条件（最终裁定 §5.3.3） |
|----|------------------------|
| `hard_pass` | `align.reasons` 空 · missing=0 · usable≥MIN · skipped=0 |
| `soft_pass` | soft · reasons 空 · missing=0 · usable≥1 ·（skipped&gt;0 **或** usable&lt;MIN）；usable&lt;MIN ⇒ `seed_incomplete=true` |
| `library_pass` | soft · usable=0 · max(lib,eq)≥MIN · 无硬红 |
| `skipped` | soft · usable=0 · max(lib,eq)&lt;MIN · 无硬红 → **仍** `r5_code_verified` |
| `hard_fail` | 硬红；或 missing&gt;0；或 `align.reasons` 非空 |

**EQ 定义**：lookup 返回的 `got_dicts`。`mode=local_db_contract` 时即 `cap_biz_row` 投影（策略「∈ EQ/库」在此模式下等价）。

### 2.4 `live_verify` 必写增量（与 §6 同构）

```json
{
  "gold_align": "soft_pass",
  "gold_policy": "soft",
  "usable_sample_count": 11,
  "skipped_unnormalizable": [11, 12, 13, 14, 15, 16, 17, 18, 19],
  "skipped_reasons": ["gold_row_unnormalizable[11]"],
  "library_row_count": 11,
  "seed_incomplete": false,
  "checked_at": "2026-11-11T06:35:11+00:00",
  "agent_corroboration": {
    "pack_present": true,
    "resource_map_present": true,
    "form_id": "HR_ORG_HRPOST",
    "form_id_match": true,
    "openapi_status": "exact",
    "openapi_candidate_count": 20,
    "sql_status": "miss",
    "rules_status": "miss",
    "resource_map_coverage_state": "S1",
    "resource_map_aligned": true,
    "resource_map_channels_hit": ["openapi", "sql_schema"],
    "report_coverage_state": "S1",
    "report_reason_count": 2,
    "blocks_execution": false
  }
}
```

`live_verify.ok`：

| policy | ok |
|--------|-----|
| strict | 旧：无否决 reasons 且对齐达标 |
| soft | `gold_align∈{hard_pass,soft_pass,library_pass,skipped}` **且** 无 §5.3.5 硬红 |

`units_not_all_verified`（full）等既有硬红仍可否决——本 FD 不改结案。

---

## 3. WP-A · 金样池净化

**文件**：`adapters/rea/__init__.py`

### 3.1 `_is_usable_gold_raw(row, *, field_keys="") -> bool`

- `row` 必须 `list` 且非空  
- 元素仅 `str|int|float|bool|None`（拒绝 dict/list）  
- `field_keys` 非空 ⇒ `len(row)==len(keys.split(','))`  

### 3.2 改 `extract_gold_rows_from_har`

对 `_table_rows_from_json_value` 每行先 `_is_usable_gold_raw`；失败 `continue`；**过滤后**再 `len(out)>=20` 截断。

**继承**：`gold_from_har_observation` / `enrich_auto_gold_rows_from_har` 等凡调用 extract 者自动生效——**禁止**另开未过滤入口。

**禁止**：删/拒 HAR；**不在采证路径拒 HAR**；采证路径因无金样中止 REA；FormId 白名单。

### 3.3 单测 A

| ID | 期望 |
|----|------|
| A-T1 | 二维标量表 + UI dict 同 HAR → 只要标量行 |
| A-T2 | store dict → 不入 out |
| A-T3 | keys 长度不匹配 → 丢 |
| A-T4 | 既有 gzip/二维表仍绿 |
| A-T5 | 成交价 `{in,out}` 夹具路径不因 extract 过滤误伤（非 raw 列表契约仍走既有 normalize） |

---

## 4. WP-B · `align_gold_to_eq`

**文件**：`r5_code_package.py`

### 4.1 签名

```python
def align_gold_to_eq(
    *, samples, field_keys, eq_rows, required_min,
    policy: str | None = None,
) -> dict: ...
```

### 4.2 双策略共同义务（硬）

对每个 sample：

1. `normalize_gold_row` → None ⇒ **必**写入 `skipped_indices` + `skipped_reasons`（`gold_row_unnormalizable[i]`）  
2. **soft**：上述 **不进**否决 `reasons`（仅 skipped_*）  
3. **strict**：上述 **同时**进 `reasons`（旧行为）  
4. soft **禁止**写 `aligned_gold<MIN` 进 `reasons`（条数上交 §5）  
5. strict 保持 `aligned_gold<`  

返回必含：`ok, gold_align(建议), expected, expected_count, eq_count, missing_indices, missing_sample_indices, skipped_indices, skipped_reasons, reasons, usable_sample_count`

`ok`：strict=无 reasons 且 expected≥MIN；soft=`missing` 空（允许 expected=0）。

### 4.3 normalize

保持现逻辑；`raw=dict`→None；`{in,out}` 无 FieldKeys→None（成交价）。

### 4.4 单测 B

B-T1…B-T5（含 usable=1）；另 **B-T6**：strict+脏行 ⇒ `reasons` 含 unnormalizable **且** `skipped_indices` 非空。

---

## 5. WP-C / WP-D · R3 / R5

### 5.1 `count_usable_gold_samples(samples, field_keys)`

```python
sum(1 for s in samples if normalize_gold_row(s, field_keys) is not None)
```

`field_keys=[]` 时：normalize 内可回退 sample.`fieldKeys`/`FieldKeys`（岗位实盘有此字段）。若仍无 keys 且 raw 为标量列表：计入 **临时** `usable_raw_lists` 仅供 R3 展示，**R5 对齐仍需可 normalize**（无 keys 则 usable=0 走 library/skip）。

### 5.2 R3 `advance_reverse_job`（D）

```text
usable = count_usable_gold_samples(...)
policy = resolve_gold_align_policy()
# 已通过 compare.ok（或本对话已落地的 REA env 软放行）后才进入本段

if usable >= GOLD_SAMPLES_MIN:
    写 R4；gold_verify.ok=True；sample_count=usable；raw_sample_count=len(samples)
elif policy == "soft":          # ≡ 策略 D3；**默认必 soft**；进本段前 compare 已 ok
    仍写 R4；phase=r4_capability_draft
    gold_verify.ok=False；seed_incomplete=True；usable_sample_count=usable
    blockers 可含 seed_incomplete（软）；不得 r3_gold_blocked
else:  # strict = D4 显式回滚；禁止当默认
    phase=r3_gold_blocked（现网）
```

单测 D-T1…D-T4。

### 5.3 R5

#### 5.3.1 前置条数（B3 洞）

soft：**禁止**追加 `gold_samples<` / `aligned_gold<`。  
`biz_seed<`：soft 且（`library_n>=MIN` 或 最终将 `skipped`/`library_pass`）→ 不红；strict 保持。

#### 5.3.2 对齐

```python
align = align_gold_to_eq(..., policy=policy)
# 只 extend align["reasons"]；禁止 extend skipped_reasons
```

#### 5.3.3 最终 `gold_align`（**含 v1.0.1 漏洞修复**）

```text
library_n = count_biz_rows(...)
eq_n = len(got_dicts)
usable = align.usable_sample_count
skipped_n = len(align.skipped_indices)
missing_n = len(align.missing_indices)
reasons_align = list(align.reasons or [])
seed_incomplete = False

if hard_red(§5.3.5):
    gold_align = hard_fail 或硬因主导；phase 稍后 blocked
elif missing_n > 0:
    gold_align = hard_fail
elif reasons_align:                    # ★ 必修：strict 脏行即使 skipped_n 误为 0
    gold_align = hard_fail
elif policy=="soft" and usable==0 and max(library_n, eq_n) >= MIN:
    gold_align = library_pass
elif policy=="soft" and usable==0 and max(library_n, eq_n) < MIN:
    gold_align = skipped
elif usable >= MIN and skipped_n == 0:
    gold_align = hard_pass
elif policy=="soft" and usable >= 1 and (skipped_n > 0 or usable < MIN):
    gold_align = soft_pass
    seed_incomplete = (usable < MIN)
else:
    gold_align = hard_fail
    reasons.append("gold_align_undecidable")
```

#### 5.3.4 相位

```text
live_ok = (无§5.3.5硬红) and gold_align in {hard_pass, soft_pass, library_pass, skipped}
→ verified + awaiting_r6 或 blocked
live_verify.seed_incomplete = seed_incomplete
live_verify.checked_at = 新 UTC ISO（每次 R5 必刷新）
```

策略 C1：`hard_pass`/`soft_pass`/`library_pass`/`skipped` + 代码包 + init_ok + 无 C2 → verified。

#### 5.3.5 硬红

`skeleton_mode_forbidden` · `lookup_not_ok`/`lookup_error:*` · `output_field_keys_mismatch` · `ct_integrity_failed:*`/`ct_file_missing` · `package_tree_incomplete:*` · `init_all_*` · `gold_not_in_eq[*]` · full:`units_not_all_verified:*`

### 5.4 单测 C

| ID | 期望 |
|----|------|
| C-T1 | soft+脏+足够真行 → verified+soft_pass |
| C-T2 | strict+脏 → blocked |
| C-T3 | usable0+库≥MIN → library_pass |
| C-T4 | 真行∉EQ → hard_fail |
| C-T5 | usable=1∈EQ → soft_pass+seed_incomplete |
| C-T6 | strict+脏且模拟 skipped_indices 空但 reasons 有 unnormalizable → **不得** hard_pass |

---

## 6. WP-E′ · Agent 契约

### 6.1 只读路径

| 源 | 路径 |
|----|------|
| 印证包 | `leaf_corroboration_pack_path` → `先验/印证包/v1.json` |
| 资源图包 | `leaf_resource_map_v1_dir`/`包.json` |
| 资源图报告 | 同目录 `报告.json` |

缺文件 → 对应 `*_present=false`；不 raise；`blocks_execution=false`。

### 6.2 字段映射（= §2.4 示例）

| 字段 | 来源 |
|------|------|
| `pack_present` / openapi/sql/rules_* / form_id* | `先验/印证包/v1.json` |
| `resource_map_present` / `resource_map_coverage_*` / channels_hit | `先验/资源图/v1/包.json` → coverage |
| `report_coverage_state` | `先验/资源图/v1/报告.json` → coverage.state（可与包同值；缺则 null） |
| `report_reason_count` | `报告.json` → `len(reasons)`（reasons 为 list；缺→0） |
| `blocks_execution` | **恒 false** |

含 `form_id_match`（Pack.form_id == 裁决 FormId；无 Pack→null）。  
**允许**印证 `sql=miss` 与资源图 `channels_hit` 含 sql_schema 同时出现（岗位实盘如此）——只记账，不挡，不强制对齐。  
**禁止** Pack/资源图 → gold rows。

### 6.3 单测 E

E-T1 exact+match · E-T2 缺省不挡 · E-T3 coverage.state · **E-T4** form_id_match=false 仍可 verified（其它条件满足）。

---

## 7. 前端

### 7.1 类型

`ReverseLiveVerify` 增：`gold_align, gold_policy, usable_sample_count, skipped_unnormalizable, library_row_count, agent_corroboration, seed_incomplete, checked_at?`（checked_at 可已存在则复用）。

### 7.2 UI（C3/C4/G2/G4）

- 展示 `gold_align` / usable / library / skipped 条数 / `checked_at`  
- 每次 R5 响应后用结果刷新摘要（**含 checked_at**）  
- soft_pass：说明跳过不可规范化样例，非整单失败口吻  
- blocked：`setR5Error(gold_align + reasons)`  
- **C4 禁止文案**（`mode=local_db_contract` 或非真 live）：**任意** `gold_align`（含 `hard_pass`/`soft_pass`/`library_pass`/`skipped`）不得写「真 live 已查目标系统」「已 live 验证通过（目标系统）」「R5 真 live 已对齐黄金」等  
- **例外**：仅 `mode=live_execute_bill_query` 且对齐通过，后端既有「真 live」句可保留  
- **允许**：`local_db` / `soft_pass` / `library_pass` / `skipped` /「待 R6」  

---

## 8. 准改文件

| 路径 | 动作 |
|------|------|
| `adapters/rea/__init__.py` | A |
| `app/features/projects/r5_code_package.py` | policy + align + count |
| `app/features/projects/reverse_jobs.py` | R3/R5/E′ |
| `tests/test_gold_rows_from_har.py` | A-T* |
| `tests/test_align_gold_soft.py` | **新建** B-T* |
| `tests/test_r3_advance_happy.py` | D-T* |
| `tests/test_r5_code_live.py` | C-T* |
| `前端-web/.../reverseJobModel.ts` | 类型 |
| `前端-web/.../ReverseHitlPanel.tsx` | UI |

禁新建业务目录；仅准新建上述测试文件。

---

## 9. 出门闸

```bash
cd docs/设计/agents-to-system-design/07-工程实现/后端-api
.venv/bin/python -m pytest \
  tests/test_gold_rows_from_har.py \
  tests/test_align_gold_soft.py \
  tests/test_r3_advance_happy.py \
  tests/test_r5_code_live.py \
  tests/test_chain_rea_compare.py \
  tests/test_units_advance_and_r5.py \
  -q
```

---

## 10. DoD · 岗位信息

1. soft 默认；`POST .../r5`  
2. `phase=r5_code_verified` · `gold_align=soft_pass` · skipped 9 条 · `library_row_count=11` · openapi exact · `needs_human` · 有新 `checked_at` · 无违禁 live 文案  
3. strict 烟：同叶可因脏行 blocked（开关有效）  
4. 未新 phase；未改 MIN 数值；§8 外无业务改动  

---

## 11. 回滚

`ARW_GOLD_ALIGN_POLICY=strict`；或 revert 本 FD commit。

---

## 12. 优先级

1. 策略-v0.2.1 → 2. 本文 v1.0.4 → 3. 旧单测（以 C-T 改造为准）→ 4. 印证闭环 FD（只读）

---

## 13. 兜底两轮对账（一次挖尽 · v1.0.4）

### 13.1 第一轮 · 策略条款 → FD（全量）

| ID | 策略要点 | FD | 终态 |
|----|----------|-----|------|
| 意图 | 不限 REA / 不拒收 HAR / 禁假绿 / 不新相位 | 文首 · §1 · §3 | 合 |
| A1–A4 | 净化+单测+成交价；A2 不在采证拒 HAR | §3 · A-T5 | 合 |
| B1 | skip **不进** reasons(soft) | §4.2 | 合 |
| B2 | 有就拿含 &lt;MIN | §2.3 · §5.3.3 | 合 |
| B3 | skipped 不挡 | §5.3.4 · §5.3.1 | 合 |
| B4 | 字段集含资源图+报告 | §2.4 · §6.2 | 合 |
| B5 | soft 默认 | §2.1 | 合 |
| C1 | hard/soft/library/skipped | §5.3.4 | 合 |
| C2 | 硬红 | §5.3.5 | 合 |
| C3 | UI+checked_at | §7.2 | 合 |
| C4 | local_db 任意 gold_align 禁伪 live | §1.2 · §7.2 | 合 |
| D1–D4 | soft 写 R4；strict 仅回滚 | §5.2 | 合 |
| E1 | 包+报告 coverage·reasons | §6.2 · 基线 count=2 | 合 |
| E2 | 记账/mismatch 不挡 | §6.2 · E-T4 | 合 |
| E3/E4 | 禁行级 / 不新源 | §6 · §1.3 | 合 |
| G1–G5 | 禁假绿；**G2≡C4** | §13.3 · §1.2 | **v1.0.4 齐** |

### 13.2 第二轮 · 实盘+算法推演

| # | 输入 | 期望 | 结果 |
|---|------|------|------|
| P1 | 岗位 soft（usable[0–10]∈EQ + dirty[11–19]） | soft_pass→verified | 合（cases 11 pass · lib 11） |
| P2 | usable0+lib11 | library_pass | 合 |
| P3 | 全空 soft | skipped→verified | 合 |
| P4 | usable1∈EQ | soft_pass+seed | 合 |
| P5 | usable1∉EQ | hard_fail | 合 |
| P6 | soft 条数前置 | 不单票否决 | 合 |
| P7 | strict+脏+reasons 有值 | hard_fail | 合 |
| P8 | 印证 sql=miss vs 图含 sql_schema；报告 reasons=2 | 双写不挡；count=2 | 合 |
| P9 | R5 刷新 checked_at | 必变 | 合 |
| P10 | local_db+hard_pass | 禁「真 live」；G2≡C4 | 合 |

`UNDEFINED_FREE`：§5.3.3 全分支覆盖，无静默。

### 13.3 G 锚点

| G | FD |
|---|-----|
| G1 | §3 不补行；§6 禁 Pack→rows |
| G2 | §1.2 · §7.2 ≡ 策略 C4（含 hard_pass） |
| G3 | §1.2 · §5.3.4 needs_human；禁 succeeded |
| G4 | §2.4 · §7 |
| G5 | §5.3.5 skeleton |

### 13.4 签字

- [x] 条款全覆盖（含 G2≡C4、报告 reasons=2、A-T5）  
- [x] 推演含岗位实盘 + strict 漏洞案 + 伪 live  
- [x] §2.4↔§6 同构  
- [ ] 授权后落码 · §9/§10 实盘  

---

**状态**：FD-GOLD-SOFT-**v1.0.4** 与策略-v0.2.1 **兜底终检 1:1**。  
**下一步**：口令 `确认金样软硬分级策略，可以开始` → 按 §0 落码。
