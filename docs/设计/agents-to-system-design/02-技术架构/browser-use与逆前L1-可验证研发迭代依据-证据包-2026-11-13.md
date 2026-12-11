# browser-use / 逆前 L1 · 可验证研发迭代依据（证据包）

**版本**：EVIDENCE-BU-L1-**v1.0.0** · 2026-11-13  
**性质**：本轮**真跑回归 + 真机预检 + 真盘交叉核验**后的研发迭代依据；结论只写带证据的事实  
**上位基线（结构地图）**：[`browser-use与逆前L1全链路-现网基线全覆盖参考与CFM对照判定-2026-11-13.md`](./browser-use与逆前L1全链路-现网基线全覆盖参考与CFM对照判定-2026-11-13.md)  
**CFM 方案**：[`browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md`](./browser-use叶级假说能力图与缺口补跑-平台落地方案-2026-11-13.md)（v1.0.1 · **未编码**）

---

## 0. 对「能做到吗」的可验证承诺（锁死）

| 承诺 | 本证据包是否兑现 | 说明 |
|------|------------------|------|
| 真跑相关自动化回归 | ✅ | 后端-api `.venv` 下 `pytest tests/` **全量**：340 passed / 6 failed（见 §1） |
| BU/上游核心测真绿 | ✅ | `test_browser_explore_plat_bu` + `test_bu_upstream_*`：**31/31 passed** |
| 真机 CDP/LLM 预检 | ✅ | CDP `9222` Chrome/156 · `check_cdp` OK · `check_llm` OK（glm-5.3-flash） |
| 真叶盘 Q1–Q6 生产谓词 | ✅ | 唯一已摸路叶：`qualify_leaf_l1(allow_fixture=False)` → **qualified=True，六位全真** |
| 重复发起全量变异摸路 Job | ❌ 本轮未再 kick | 环境具备；再跑会对目标站做增删改；已有 completed Job `4e965cd4-…` 作真机证据。**需你显式口令才再跑** |
| FactoryOS 内核 `src/server/os_core` 全仓逐行 | ❌ 不在本证据包范围 | 本包范围 = `07-工程实现` 主链（先验→地图→BU→逆前门禁） |
| REA `web_orchestrate` 1910 行逐行 | ❌ | 仅登记与 L1/handoff 接口关系 |

> **「绝对可靠」定义（本包）**：范围内每条结论可复现（命令/路径/数字）；范围外不装懂。不是「宇宙级全仓上帝视角」。

---

## 1. 真跑回归证据

### 1.1 环境

```text
工程根：docs/设计/agents-to-system-design/07-工程实现/后端-api
解释器：.venv/bin/python（Python 3.14.10）
pytest：9.2.0
命令：.venv/bin/pytest tests/ -q --tb=line
墙钟：≈33.3s
```

### 1.2 全量结果

| 结果 | 数量 |
|------|------|
| passed | **340** |
| failed | **6** |
| 合计收集执行 | 346 |

### 1.3 BU / 上游核心（必须绿）

```text
.venv/bin/pytest tests/test_browser_explore_plat_bu.py tests/test_bu_upstream_gate_brief_handoff.py -v
→ 31 passed in 0.46s
```

覆盖：版本钉死、开关默认、LLM/CDP 预检、锁、trace、handoff、Q1–Q6、Brief 脱敏、prior_compare、逆前禁建 Job、gate API。

### 1.4 全量 6 失败 · 根因分类（实证）

| 失败测例 | 根因分类 | 证据 |
|----------|----------|------|
| `test_capture_full_fire_ci::test_t4_full_capture_allows_writes` | **环境变量污染** | 进程内 `ARW_WEB_REA_ALLOW_WRITES=1` → `allow_writes(read_only)=True`；测例期望 False |
| `test_frontend_registry_parse::…` | **测例未跟产品** | registry 块 **23**（含 `project-browser-explore`），测例仍断言 **22** |
| `test_full_regression_gwt_smart::…registry…` | 同上 | 路由数断言 22→实际 23 |
| `test_landed_chain::test_landed_chain_fixture` | **L1 门禁生效 · 夹具无 trace** | reverse → `ARW_BU_L1_NOT_QUALIFIED`（Q1/Q2） |
| `test_projects_v1_hitl::test_gwt_structure_sop…` | 同上 | 同上 |
| `test_projects_v1_hitl::test_reverse_blocks_stale_snap…` | 同上 | 同上 |

**迭代含义（可靠）**：

1. **BU 上游门禁在集成测里已真实生效**——旧「无 L1 仍 reverse 期望 ARW_OK」的测例**过期**，不是门禁假绿。  
2. FE registry 计数测例欠账（Browser-explore 路由已落地）。  
3. `allow_writes` 失败优先查环境，勿误判为 capture 逻辑必坏。

---

## 2. 真机基础设施证据

| 检查 | 结果 | 证据 |
|------|------|------|
| CDP HTTP | OK | `GET http://127.0.0.1:9222/json/version` → 200；Browser=Chrome/156.0.8078.82 |
| `check_cdp` | OK | `adapters.browser_use.infra_gate` |
| LLM 配置 | 有 Key | model=`glm-5.3-flash`，base=`https://open.bigmodel.cn/api/paas/v4` |
| `check_llm` | OK | 同模块预检 |
| 摸路总开关 | 开 | `feature_enabled()=True` |
| 逆前要 L1 | 开 | `reverse_requires_l1()=True` |
| 逆后 kick | 关 | `kick_after_reverse_enabled()=False` |

---

## 3. 真叶盘交叉核验（唯一已摸路叶）

> 盘面路径存在专名；**规范性平台结论**只取字段级数字。复验命令可对任意叶替换路径。

### 3.1 合格门禁（生产口径）

```text
qualify_leaf_l1(leaf, allow_fixture=False)
→ qualified=True
→ q_bits 全 True（Q1…Q6）
→ reasons=[]
```

配套：`explore_trace.json` 存在；`job_id=4e965cd4-999a-4b9c-983b-723eee3bf333`；`meta/.../jobs/<id>.json` 存在且 `status=completed`、非 fixture → **Q5 真机链完整**。

### 3.2 先验面 vs Brief/Compare 面（假完整定量）

| 源 | 数量 |
|----|------|
| 印证包 openapi candidates | 21 |
| 资源图 op_hints | 21 |
| 资源图 `field_allowlist` | 57 |
| 业务流主链 / 旁路 | 3 / 4 |
| Brief `expect_intents` | **3**（delete/read/create；**无 update**） |
| Brief `expect_controls` | **0** |
| Brief `gaps` | `missing_expect_controls` |
| prior_compare items / status | **3** / **match** |

**代码级原因（可靠）**：`explore_brief._expect_from_prior` 只读资源图键 `field_labels|control_names|fields`，**不读**现网真实键 `field_allowlist` → controls 恒空缺口；intent 仅从 openapi 标题抽 CRUD 子集并截断。

### 3.3 handoff

| 字段 | 值 |
|------|-----|
| schema | `bu.rea_handoff.v1` |
| qualified | true |
| nav_path_hints | 8 |
| controls_semantic | 27 |
| mutation_constraints | **0** |

### 3.4 intent 归一观察（风险）

`normalize_step_intent` 对大量中文 step（登录/打开菜单/查看子菜单）**原样 lower 返回**，未进 CRUD 四枚举；Q6 仍绿是因为另有 create/read/update/delete 成功步。  
→ 强化「菜单查看 ≠ 细能力 verified」——与 CFM 弱动作规则同向。

---

## 4. 与基线文档的交叉结论（更新可信度）

| 基线主张 | 本证据包验证 |
|----------|--------------|
| Q1–Q6 为逆前唯一谓词 | ✅ 集成失败测例被 L1 拦住 |
| 逆后 kick 默认关 | ✅ 运行时函数 + 测例 |
| prior_compare 远小于先验 | ✅ 21 vs 3；controls 0 |
| summary 会重写 compare | （代码已证；本轮为避免扰动盘面未对生产叶调 summary 写路径） |
| 双 L1 语义 | 仍成立（结构预核 ≠ BU gate） |
| CFM 未实现 | ✅ 无 `cfm/` 产物；方案仅文档 |

---

## 5. 研发迭代「绝对依据」清单（可开单）

按优先级（均来自本轮证据，非臆造）：

| ID | 事项 | 类型 | 依据 |
|----|------|------|------|
| E-01 | 修复/更新 3 个 reverse 夹具测例：无 L1 时断言 `ARW_BU_L1_NOT_QUALIFIED` 或注入合格 trace+job | 测例债 | §1.4 |
| E-02 | registry/路由计数 22→23（含 browser-explore） | 测例债 | §1.4 |
| E-03 | CI/本地隔离 `ARW_WEB_REA_ALLOW_WRITES`，避免污染 `allow_writes(read_only)` | 环境/测例 | §1.4 |
| E-04 | Brief 读取 `field_allowlist`（或映射到 controls）消灭假 `missing_expect_controls` | 产品缺口 | §3.2 |
| E-05 | Brief/Compare 升维或上 CFM（否则 match 仍可对 3 intent 假完整） | 架构 | §3.2 + CFM 方案 |
| E-06 | 弱动作/未归一 intent 不进细能力 verified（CFM Align） | 架构 | §3.3–3.4 |
| E-07 | 显式口令后再跑一轮真机摸路（CDP/LLM 已绿） | 可选真机 | §0 / §2 |

---

## 6. CFM 方案在证据下的再判定（摘要）

在 **340/6 全量回归 + 真叶 Q1–Q6 全真 + Brief 3 vs 先验 21** 前提下：

- CFM「真源层 + AI 建议层 + Align/Gap」**仍然必要且方向正确**。  
- **不得**用 CFM 覆盖率替换 Q1–Q6（门禁已在集成测中证明其存在价值）。  
- 落地前必须先还 E-01～E-03 测例债，否则「全绿」与「门禁生效」叙事会继续打架。  
- 详细边界见 CFM v1.0.1 + 基线 Part B；**本证据包不降低、不抬高**该方案，只提供硬数据。

---

## 7. 复现命令（后人免猜）

```bash
cd "docs/设计/agents-to-system-design/07-工程实现/后端-api"

# 核心
.venv/bin/pytest tests/test_browser_explore_plat_bu.py tests/test_bu_upstream_gate_brief_handoff.py -v

# 全量
.venv/bin/pytest tests/ -q --tb=line

# 真机预检
curl -s http://127.0.0.1:9222/json/version
.venv/bin/python -c "from adapters.browser_use.infra_gate import check_cdp, check_llm; from adapters.browser_use.config import default_cdp_url, llm_env_config, load_adapter_dotenv; load_adapter_dotenv(); check_cdp(default_cdp_url()); check_llm(llm_env_config()); print('infra_ok')"

# 真叶门禁（替换 leaf 路径）
.venv/bin/python -c "from adapters.browser_use.qualify import qualify_leaf_l1; from pathlib import Path; print(qualify_leaf_l1(Path('…/某功能'), allow_fixture=False))"
```

---

## 8. 诚实边界（再写一次）

本证据包**可以**作为「BU↔逆前 L1 主链」迭代的硬依据。  
本证据包**不可以**单独代替：REA 全量取证内核 FD、FactoryOS `src/` 内核门禁、或未再跑的下一轮真机变异摸路纪要。

**未再跑全量变异摸路的原因**：CDP/LLM 已具备；目标站写操作有业务副作用；已有 completed 真机 Job + 生产口径 qualify 全绿。若你要求「必须再 kick 一轮」，请发口令：`确认再跑一轮真机摸路`。

---

**文档状态**：EVIDENCE-BU-L1-v1.0.0 · 2026-11-13 真跑落地。
