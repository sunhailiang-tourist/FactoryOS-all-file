# 架构落地 · 锁定 — REA「任意 Web 系统」逆向最强策略

**登记日**：2026-10-28  
**状态**：**§11 已落地（S0–S3）** · 默认 off · 金蝶 capture 双轨（S4 插件迁徙未做）  
**产品口径**：不限厂商（金蝶仅为训练场）；输入可为任意 **Web URL + 账号密码**；**禁止**把金蝶 FormId/ExecuteBillQuery 写进默认主路径。

---

## 0. 取证与印证记录（可复核 · 禁捏造）

| 步骤 | 动作 | 结果数据 |
|------|------|----------|
| G1 | `git clone` sparse → `.tmp-rea-upstream` | 远程 `morluto/rea` @ `2b8fb387…`（2026-10-28） |
| G2 | 上游 `docs/**/*.md` | **272** 篇 |
| G3 | 权威 Web 文档精读抽取 | 见 §1；`agent-environments.md` 纳入 |
| L0 | 升级 | `npm i -g rea-agents@6.8.0`（自 6.7.0） |
| L1 | `rea --version` / `npm list -g` | **6.8.0** |
| L2 | `rea mcp doctor --json` | `healthy:true`；tools **229/229**；prompts **6/6** |
| L3 | `rea --help` | CLI **175** |
| L4 | Web 核心 42 + Env 4 逐条 `--help` | **OK 46 / MISS 0**（2026-10-28 终验） |
| L5 | 关键词扫 CLI 相对旧锁的 EXTRA | 仅 `inspect-kernel-module`（内核模块，**非 Web**，不纳入） |
| L6 | ARW `adapters/rea` | 仍仅调用 **2/46**：`inspect-web-network-capture`、`capture-browser-scenario` |
| L7 | Node | **v22.22.0**；包要求 `^22.23.4 ‖ ^24.22.1 ‖ ≥26.12.1`（有 EBADENGINE 警告，CLI/doctor 可用；建议升 Node） |

临时上游克隆：`docs/设计/agents-to-system-design/.tmp-rea-upstream/`

---

## 1. 权威文档范围（Web 能力真源）

| 文档 | 角色 |
|------|------|
| `README.md` | Websites / Saved network captures / JS·Electron |
| `docs/browser-observation.md` | CDP 被动观察 |
| `docs/browser-scenario-contract.md` | 受控 scenario |
| `docs/web-network-captures.md` | HAR / SAZ / mitmproxy / qlog |
| `docs/web-runtime.md` / `website-script-export.md` / `website-module-trace.md` / `web-source-location.md` | 运行时 / 导出 / 追踪 |
| `docs/javascript-*.md`（应用图/工作流/恢复/路由/运行时等） | JS 静态与 Inspector |
| `docs/electron-*.md` / `desktop-applications.md` | Electron 壳 |
| `docs/pcap-analysis.md` / `packet-captures.md` / `process-capture.md` | 旁路流量 / 进程 |
| `docs/reconstruction-*.md` | 重建覆盖 / 义务账本 |
| `docs/agent-environments.md` / `cli.md` | **AgentEnv**（build/export/serve/compare） |
| `docs/mcp-contracts.md` / `docs/index.md` | 契约与索引 |

---

## 2. 锁定：Web 系统逆向技术手段全表（**46**）

> 本机 **rea 6.8.0** 终验：下列 **46** 条 CLI 均存在且 `--help` 通过。  
> MCP 总目录 229；本表为 Web 受控逆向相关子集。

### A. 浏览器 CDP · 被动观察（14）

| # | CLI | 技术手段 |
|---|-----|----------|
| 1 | `list-browser-targets` | 发现 loopback CDP 页 |
| 2 | `inspect-web-page` | 被动检 DOM/无达/脚本/资源/网络元数据等（不导航、不点、不 eval） |
| 3 | `analyze-web-bundle` | 静态拆包：路由/端点候选、vendor、WebMCP 声明 |
| 4 | `observe-web-session` | 时间窗观察用户导航/失败等 |
| 5 | `observe-web-execution` | 精确执行观察 |
| 6 | `discover-webmcp-tools` | 发现页内 WebMCP（永不 invoke） |
| 7 | `inspect-web-event-listeners` | 控件 listener 源位置 |
| 8 | `capture-web-screenshot` | 可视区截图 |
| 9 | `compare-web-captures` | 捕获/场景对比 |
| 10 | `compare-web-screenshots` | 截图像素对比 |
| 11 | `export-web-scripts` | 导出脚本供静态分析 |
| 12 | `trace-web-module-imports` | 模块导入追踪 |
| 13 | `trace-web-source-location` | source map 定位 |
| 14 | `inspect-web-network-capture` | 检视 HAR/SAZ/mitmproxy/qlog |

### B. 受控交互 · 操作核实（1）

| # | CLI | 技术手段 |
|---|-----|----------|
| 15 | `capture-browser-scenario` | 声明式 click/type/navigate + 录 network/DOM 等 Evidence |

### C. JavaScript 静态 / Inspector（11）

| # | CLI | 技术手段 |
|---|-----|----------|
| 16–26 | `analyze-javascript-application` · `recover-javascript-sources` · `trace-application-feature` · `trace-javascript-semantics` · `compare-application-versions` · `compare-javascript-export-shapes` · `compare-source-to-bundle` · `list-javascript-runtime-targets` · `observe-javascript-runtime` · `reconcile-javascript-runtime` · `inspect-analysis-view` | 静态图 / 恢复 / 追踪 / 版本对比 / 运行时和解 / Evidence 投影 |

### D. Electron 壳（4）

| # | CLI | 技术手段 |
|---|-----|----------|
| 27–30 | `list-electron-targets` · `inspect-electron-page` · `capture-electron-scenario` · `inspect-electron-fuses` | 桌面壳 Web 目标 |

### E. 旁路流量 / 进程（6）

| # | CLI | 技术手段 |
|---|-----|----------|
| 31–36 | `inspect-pcap-capture` · `inspect-pcap-client` · `inspect-packet-capture` · `inspect-packet-fields` · `capture-process` · `compare-process-captures` | CDP 不够时的旁路 |

### F. Evidence / 重建（6）

| # | CLI | 技术手段 |
|---|-----|----------|
| 37–42 | `evidence-export` · `evidence-import` · `inspect-evidence-bundle` · `compare` · `build-reconstruction-obligation-ledger` · `evaluate-reconstruction-coverage` | 证据包与 fail-closed 覆盖率 |

### G. AgentEnv · 录包后假环境（4 · **6.8.0 新纳入**）

| # | CLI | 技术手段 |
|---|-----|----------|
| 43 | `environment-build` | HAR/场景 Evidence → 一键离线环境包 |
| 44 | `environment-export` | manifest+Evidence 导出为 agent-env 可跑目录 |
| 45 | `environment-serve` | 本地 MCP：**只根据录包状态回答**，不打真站 |
| 46 | `environment-compare` | 环境回答 vs 探针捕获，测保真 |

**作用分层**：A–F = 对真站受控采集与可执行绑定；G = 采集之后的回放/训练/保真沙箱（不替代真站逆向）。

---

## 3. 明确排除（数据依据）

| 排除项 | 原因 |
|--------|------|
| 原生/APK/Frida/Ghidra 等 | 非 Web 主路径；客户端阶段 |
| `inspect-kernel-module` | 6.8.0 CLI 关键词误伤；属内核，非 Web |
| 文档中未在本机 `--help` 出现的其它 `environment-*` 别名 | 以本机实有四条为准 |

**安全边界**：被动观察不 eval；WebMCP 不 invoke；scenario 密钥仅环境变量名引用。

---

## 4. 现网 ARW vs 终锁火力

| 项 | 数据 |
|----|------|
| 终锁 Web+Env CLI | **46** |
| MCP 总工具（本机） | **229** |
| ARW 已调用 | **2** |
| 未用 | **44** |
| 金蝶自研 CDP EQ/FormManager | 训练补丁，**不得**进通用主路径 |

---

## 5. 终锁「最强可落地」编排

### 5.1 一句话

**任意 Web：REA 46 项（采集 42 + AgentEnv 4）受控编排 → Evidence → 自动绑定 → 可执行单元；录包后可 build/serve 假环境训练；厂商零耦合。**

### 5.2 默认编排

```text
输入: base_url, credentials(secret refs), optional op_manifest
  │
  ├─ 【真站采集 A–B–C】
  │   list-browser-targets → inspect-web-page
  │   analyze-web-bundle → export-web-scripts → recover/trace/analyze-javascript-*
  │   discover-webmcp-tools / inspect-web-event-listeners
  │   FOR each op:
  │       capture-browser-scenario（点+录网）
  │       失败 → observe-web-session
  │   inspect-web-network-capture
  │   capture-web-screenshot / compare-web-*（可选）
  │   evidence-export + evaluate-reconstruction-coverage
  │       （可选）build-reconstruction-obligation-ledger
  │   → 机器写出 unit_bindings → R5
  │
  └─ 【录包后沙箱 G · 默认开】
      environment-build（或 export）
      environment-serve（本地回放 MCP）
      environment-compare（有探针时测保真）
```

Electron（D）/ pcap·process（E）：按目标形态按需挂载，不挡通用 Web 默认路径。

### 5.3 分层

| 层 | 必选 | 内容 |
|----|------|------|
| L0 | 是 | 看页 + scenario 录网 + HAR 检视 + evidence 基础 |
| L1 | 是 | A 全 + C 静态主链 |
| L2 | 默认 | 运行时和解 + compare-* + 覆盖率 |
| L3 | 按目标 | Electron |
| L4 | 按需 | pcap/process |
| L5 | **默认开（已印证）** | AgentEnv ×4 |

### 5.4 ARW 改造要点（确认后动码）

1. Web 受控编排器调用 **46** 项中 L0–L2+L5（非金蝶命名）。  
2. `adapters/rea` 扩成 Web 能力总线；bindings = 编排产物。  
3. 输入：`url` + 凭证；`op_manifest` 可空。  
4. R1：L0 未完成不得宣称行为证据齐；L5 产物写入叶目录供训练/对照。  
5. `plugins/kingdee/` 仅训练增强，主路径零耦合。

### 5.5 验收维度

| 维度 | 度量 |
|------|------|
| 火力 | 报告列出 46 中已用/跳过；L0+L1+L5 默认应覆盖 |
| 无关厂商 | 非金蝶夹具跑通同一编排 |
| 可执行 | 有网证操作 → unit_verified |
| 可复核 | evidence 包 +（可选）environment-compare |
| 回放训练 | environment-serve 不访问真站即可应答 |

---

## 6. 最终锁定结论

1. 本机已是 **rea-agents / MCP 6.8.0**（CLI 175 · MCP 229 · healthy）。  
2. Web 最强组合终锁为 **46 CLI = 原 42 + AgentEnv 4**，终验 **46/46 help OK**。  
3. 中枢仍是：scenario 录操作 + 被动观察/拆包/追踪 + HAR 检视 + Evidence；**AgentEnv 是采后最强增益层**。  
4. ARW 现仅 **2/46**，差距仍在编排落地，不在 REA 版本。  
5. 确认本文后，开「ARW Web 受控编排」按 §5 落码。

---

## 7. 关联

- 前序对照：[`架构落地-分析-REA能力上限与现网对照.md`](./架构落地-分析-REA能力上限与现网对照.md)  
- **全量语料印证**：[`架构落地-印证-R1R5全量语料对REA-Web策略.md`](./架构落地-印证-R1R5全量语料对REA-Web策略.md)（17 文件 / 10164 行闭包）  
- **系统先验 / 规则升格（可发布）**：[`架构落地-锁定-系统先验知识与规则升格最强策略.md`](./架构落地-锁定-系统先验知识与规则升格最强策略.md)（P0–P2 喂 R1；confirmed → CT）

---

## 8. R1～R5 现网功能实梳（代码全量 · 2026-10-28）

> 真源：`reverse_jobs.py`（1973 行）· `adapters/rea/*`（~2633 行）· `capability_units` / `unit_evidence` / `unit_adapters`。  
> 相位锁死：`r1_evidence_skeleton` →（人）`r2_adjudicated` → `advance`→`r3_*`/`r4_capability_draft` → `run_r5`→`r5_code_verified|r5_blocked`；**禁 `succeeded`**；R6 未做。

| 阶段 | 现有能力（实作） | 边界 / 红线 |
|------|------------------|-------------|
| **R1** | 重置叶目录；待命包；业务流 inject/checked/reference；schema；**capture_form_scenario**（CDP 登录+开单+EQ）；HAR 绑定/`confirm_har`；黄金 compare；**expand+bind units** | 无 FormId 跳过浏览器；取证失败可回退主粮 HAR；**REA CLI 仅 2 调用**；登录文案/EQ **偏金蝶** |
| **R2** | `adjudicate_reverse_job` 人确裁决落 R2 | 人闸；不写业务码 |
| **R3** | `advance`：黄金拷贝+verify；不够样则 `r3_gold_blocked` | `GOLD_SAMPLES_MIN=2` |
| **R4** | 功能注册草稿+units 索引；代码包占位 | `awaiting_r5_*` |
| **R5** | write_mvc 叶壳+CT；units 全遍历；local_db / live EQ；**硬闸全 unit_verified** | 并列无绑→`r5_blocked`；noop 可绿；CT integrity；禁假绿 |

**上下游**：预核 profile/业务流 → R1 证据 → R2 人确 → R3/R4 草稿 → R5 包与 live_verify →（R6 AI）。  
**现网 REA 缺口（数据）**：46 锁定中 ARW 只用 **2**（`inspect-web-network-capture`、`capture-browser-scenario`）。

---

## 9. 全量回归（本轮实测）

| 套件 | 结果 |
|------|------|
| 核心批（排除 live_gold / gwt_smart / landed_chain / hitl 易挂） | **90 passed** · ~19s |
| R1–R5+units+flow 聚焦批 | **41 passed** · ~1.7s |
| 已知排除 | GWT registry 19≠18、`rea.shutil`（与本切片无关）；live/HITL 可挂起 |

结论：现网主线回归绿；**不能**据此说 Web-REA 46 已落地。

---

## 10. 三轮综合推演（对照本文 §2–§5 × 现网 §8）

### 轮 1 · 能力对齐

| 命题 | 数据判断 |
|------|----------|
| 46 项是否覆盖「任意 Web 受控」 | 是（6.8.0 help 全过）；AgentEnv 为采后层 |
| 直接替换 R1 capture 是否可行 | **否**：现网依赖 CDP EQ/FormManager 与金蝶文案；硬切会断训练场主链 |
| 结论 | 策略正确；落地必须 **旁路编排器 + 适配器**，保留现网 capture 为 fallback |

### 轮 2 · 主线与上下游

| 命题 | 数据判断 |
|------|----------|
| 改 R5 硬闸/units？ | **否**：已与「全 unit_verified」一致；Web 编排应向 R1 产 binding，不松闸 |
| 改 CT / write_mvc？ | **否**：叶壳 lookup 独立；Web 增强不进 MVC 生成器 |
| 改预核业务流？ | **否**：仍只提供 op 发现；REA 负责核实怎么调 |
| 结论 | 插入点 = **R1 取证段之后 / bind 之前**（或并行 `web_orchestrate`），写出 `unit_bindings`+Evidence；R2–R5 契约字段保持 |

### 轮 3 · 泛化 vs 金蝶训练

| 命题 | 数据判断 |
|------|----------|
| URL+账密通用入口 | 已有 `_load_project_web_creds`；缺的是 **vendor-neutral 编排** |
| 无 FormId 的纯 Web | 现网跳过 capture → 新编排须支持「仅 URL+manifest」 |
| 一次开满 46 项风险 | 时长/脆度上升；须 **L0 必选、L1–L5 可开关**，失败记 reason 不假绿 |
| 结论 | 文档可优雅落地；须补 **加固条款 §11**（本轮写入） |

**三轮总判**：方案合理正确，可全量落地；**条件**是保护 R1–R5 相位与硬闸，Web-REA 以可插拔编排增强 R1 证据面。

---

## 11. 落地场景加固（健壮性 · 扩展性 · 不破主线）

> 确认前 **禁止改码**。确认后按下列顺序实施。

### 11.1 架构插入（保护主线）

> **全量语料钉死（2026-10-28）**：现网 R1 中 `capture_form_scenario` 在 L588 一带，`ensure_chain_pack` 随取证；`expand_capability_units`+`bind_units_evidence` 在管线**后段** L819+。  
> 印证见 [`架构落地-印证-R1R5全量语料对REA-Web策略.md`](./架构落地-印证-R1R5全量语料对REA-Web策略.md)。

```text
现网 R1 顺序（事实）:
  capture_form_scenario → ensure_chain_pack/confirm/gold…
  → … → expand_capability_units → bind_units_evidence → 写 capability_units.json

增强后（默认）:
  [可选 vendor=kingdee] capture_form_scenario → pack/gold 路径保持
  → web_rea_orchestrate(L0..L5) → 写 R1/web_rea/** + 投影 unit_bindings.json
  → expand_capability_units → bind_units_evidence（消费新 bindings）
  R2–R5 / CT / units 硬闸不变
```

- 新模块：`adapters/rea/web_orchestrate.py`，**禁止**在 `reverse_jobs` 堆 46 分支。  
- 默认 **off**：开关关闭时行为 ≡ 现网（41/90 回归不得回退）。  
- 金蝶 EQ/FormManager：S4 迁 `plugins/kingdee/`；此前双轨并存。

### 11.2 健壮性

| 项 | 设计 |
|----|------|
| 分级执行 | `ARW_WEB_REA_TIERS=L0,L1,L5`（默认）；L3/L4 显式开 |
| 单步失败 | 记 `web_rea/report.json` reasons；**不**把失败当成功；不阻断「有 HAR 仍可走旧绑定」除非 L0 全灭且无回退 |
| 超时/重试 | scenario 按操作隔离；一操作失败不影响其它 op 继续 |
| 无头/无 CDP | L0 失败 → 显式 `web_rea_unavailable`；允许主粮 HAR 回退（与现网一致） |
| AgentEnv | 仅在有有效 capture Evidence 后跑；失败不影响 R5 绑定已成功的路径 |
| 凭证 | 只走 secret store；scenario JSON 不写明文密码 |

### 11.3 扩展性（任意 Web）

| 项 | 设计 |
|----|------|
| 输入 | `base_url` + secrets + 可选 `op_manifest`（选择器/角色/文本）；无 FormId 也可跑 |
| 发现 | 优先 manifest；否则 `inspect-web-page`/`analyze-web-bundle` 候选；**禁止**写死厂商 API path 生成器 |
| 输出合同 | 稳定 schema：`R1/web_rea/v1/{page,bundle,scenarios[],network[],env?,report}` → 投影 `unit_bindings.json` |
| 插件 | `VendorPlugin.discover_ops` / `enrich_scenario`；金蝶可选实现 |
| 开关 | 项目级 `web_rea.enabled`；训练场可 `vendor=kingdee` |

### 11.4 不破坏清单（验收必勾）

- [x] 相位名与 R2/R3/R4/R5 入口条件不变（未改 advance/r5 闸）  
- [x] `units_not_all_verified` 硬闸不撤销  
- [x] CT / write_mvc / local_db 路径行为不变（无 Web 证据时与今相同）  
- [x] 无 `web_rea` 开关时行为 = 现网（两轮回归：聚焦 46 / 核心 95 全绿；默认 off smoke 通过）  
- [x] 金蝶训练：capture_scenario 双轨仍在（S4 未迁插件）

### 11.5 落码切片（已实施 · 2026-10-28）

1. **S0** ✅ `adapters/rea/web_rea_config.py` + `web_orchestrate.py` report schema + 默认 off  
2. **S1** ✅ L0：list/inspect-page + network-capture + HAR→bindings + 可选 scenario  
3. **S2** ✅ L1 拆包/export/discover/analyze（无 CDP 则显式 skip）  
4. **S3** ✅ L5 AgentEnv dry-run→build（有 capture 才跑；serve 不进 Job）  
5. **S4** ⏸ 金蝶仍双轨 `capture_scenario`；`plugins/kingdee/` 未建（结构门禁待另确认）  
6. **钩子** ✅ `reverse_jobs` expand/bind 前调用；异常不打穿 R1  
7. **自测** ✅ 两轮：聚焦 46 / 核心 95（原 41/90 + web_rea 5）  

开启：`ARW_WEB_REA_ENABLED=1` 或 `工作区-workspace/meta/web_rea/{project_id}.json`。

---

## 12. 落地方案评价（文档级 · 未改码）

| 问 | 答（据 §8–§11 数据） |
|----|----------------------|
| 文档是否可落地 | **可以**，且须按 §11 插入，不可吞掉现网 R1 |
| 落地后提升 | REA 调用面 2→最多 46；并列绑定自动化；任意 URL 泛化；AgentEnv 回放训练；厂商解耦 |
| Web×REA 水准 | **工具层：上游 Web 能力面开满（本机 6.8.0 印证）**；**产品层：仍属设计终锁，工程未接（2/46）** → 接完 L0–L2+L5 后达到「业界 REA Web 受控火力在 ARW 内可用」的目标态，而非仅文档态 |
| 风险 | 编排时长、选择器脆、Node 引擎告警；用分级与 fallback 控 |

### 落地完成说明

**§11 S0–S3 已写入** `07-工程实现/后端-api/adapters/rea/web_*.py` + `reverse_jobs` 钩子；默认 off。  
S4（`plugins/kingdee/`）待结构门禁确认后再迁。开启训练：`ARW_WEB_REA_ENABLED=1`。
