# 架构落地 · 分析 — REA 能力上限与现网对照

**登记日**：2026-10-28  
**状态**：已被锁定稿取代口径 · 详见 [`架构落地-锁定-REA-Web系统逆向最强策略.md`](./架构落地-锁定-REA-Web系统逆向最强策略.md)  
**绝对门禁**：结论均来自本机 `rea` CLI / `rea mcp doctor`、GitHub `morluto/rea` 文档与源码树、以及本仓 `adapters/rea` 调用点；**无捏造工具名**。  
**更新**：2026-10-28 已全量克隆上游 docs + 本机 42 Web CLI 逐条 `--help` 印证；Web 最强策略以锁定稿为准。

---

## 0. 取证来源（可复核）

| 来源 | 实测/拉取结果 |
|------|----------------|
| 本机 CLI | `rea --version` → **6.7.0**；`rea --help` → **153** 条子命令（不含 completions/mcp） |
| 本机 MCP | `rea mcp doctor --json` → `healthy:true`；**tools expected=207 observed=207**；prompts=6 |
| npm 最新 | `npm view rea-agents version` → **6.8.0**（本机落后一小版本） |
| GitHub 真源 | https://github.com/morluto/rea · `docs/` 下 **92** 个 `.md`（API `contents/docs`） |
| 官方能力声明 | README「What you can analyze」+ `docs/browser-observation.md` + `docs/browser-scenario-contract.md` + `docs/web-network-captures.md` + `docs/javascript-application-workflows.md` |
| 现网适配 | `07-工程实现/后端-api/adapters/rea/{__init__.py,capture_scenario.py,local_config.py}` + `reverse_jobs.py` 引用 |

**产品共识（本分析前提）**：受控逆向应**一次动用 REA 全套相关能力**，不是「你指一块做一块」；并列操作证据应在 REA/R1 自动核实，而不是等人填 `unit_bindings.json`。

---

## 1. REA 能力上限清单（按域）

> 下列为 **官方 CLI/MCP 已发布表面**（本机 6.7.0 / doctor 207 tools）。金蝶云星空主路径是 **Web + HAR + 可选 JS 静态**；原生/APK/固件等列全是为「上限诚实」，落地排期按相关度切。

### 1.1 网站 / CDP 被动观察（与 K3 强相关）

| 能力（CLI） | 官方用途（据 docs） | 与并列功能关系 |
|-------------|---------------------|----------------|
| `list-browser-targets` | 发现 loopback CDP 页 | 选中已登录 K3 页 |
| `inspect-web-page` | DOM/无达/脚本/资源/附加窗口网络与 console 元数据等（**不导航、不点、不 eval**） | 界面结构与脚本清单 |
| `analyze-web-bundle` | 静态解析页脚本：chunk、路由/端点候选、vendor、WebMCP 声明 | 从前端代码挖 API 候选 |
| `observe-web-session` | 给定时间窗观察**用户**导航/重载/失败等 | 人点并列按钮时旁路录行为时间线 |
| `observe-web-execution` | 精确执行观察（重置计数、临时关优化） | 跟调用栈/热点 |
| `inspect-web-event-listeners` | 主文档 CSS 匹配节点上的原生 listener 源位置 | 按钮 → 处理器定位 |
| `discover-webmcp-tools` | CDP WebMCP 声明发现（**永不 invokeTool**） | 若页声明工具则入库 |
| `capture-web-screenshot` | 可视区截图 | 对照/回归 |
| `compare-web-captures` / `compare-web-screenshots` | 两次捕获对比（缺证据≠相等） | 回归门禁 |
| `export-web-scripts` | 导出保留脚本到本地目录 | 下游静态 JS |
| `trace-web-module-imports` / `trace-web-source-location` | 模块导入 / source map 定位 | 从 UI 跟到实现 |
| `inspect-web-network-capture` | 检 HAR/SAZ/mitmproxy/qlog（**不回放 URL**） | API 合同核验 |

官方明确：被动观察 **不是**通用浏览器遥控；凭证/Cookie/授权头/原始 payload **默认不保留**（见 browser-observation）。

### 1.2 受控浏览器场景（与「操作核实」强相关）

| 能力 | 官方用途 | 要点（据 browser-scenario-contract） |
|------|----------|--------------------------------------|
| `capture-browser-scenario` | Playwright **声明式**动作序列 + Evidence | 可 click/type/navigate；launch 或 connect CDP；可录 screenshot/DOM/network/storage/events；`--dry-run` 可先验 |
| （对比）被动族 | 不点不改 | 场景族才是「代点并列操作」的官方入口 |

**限制（官方 + 本仓注释一致）**：场景是**固定动作词表**，不是任意 `Runtime.evaluate`。本仓 `capture_scenario.py` 文件头写明：官方 scenario **无页内 evaluate**，故开单/EQ 另用自研 CDP。

### 1.3 JavaScript / Electron 静态与运行时

| 能力 | 用途 |
|------|------|
| `analyze-javascript-application` | 本地 JS/Electron 静态重构 |
| `recover-javascript-sources` | 恢复可读模块 + 溯源 |
| `trace-application-feature` / `trace-javascript-semantics` | 在已认证 Application Graph 上追特性 |
| `compare-application-versions` / `compare-javascript-export-shapes` / `compare-source-to-bundle` | 版本/导出形状/源码对照 |
| `list-javascript-runtime-targets` / `observe-javascript-runtime` / `reconcile-javascript-runtime` | Node/Electron Inspector 运行时 |
| `list-electron-targets` / `inspect-electron-page` / `capture-electron-scenario` / `inspect-electron-fuses` | Electron 专用 |

K3Cloud **浏览器版**优先 Web 族；若客户是桌面壳再开 Electron 族。

### 1.4 流量 / 包 / 进程（旁路证据）

| 能力 | 用途 |
|------|------|
| `inspect-web-network-capture`（已列） | HAR 等 |
| `inspect-pcap-capture` / `inspect-packet-capture` / `inspect-packet-fields` | pcap / TShark |
| `capture-process` / `compare-process-captures` | 进程场景 |

### 1.5 原生二进制 / 移动 / 固件 / 托管代码（上限全量，K3 Web 次优先）

含：`open`/`function`/`decompile`/`trace`、Hopper/Ghidra/IDA 绑定、`inspect-macho`、Frida、`instrument-with-frida`、ADB 全家桶、APK/Flutter/Harmony、.NET managed、WASM/EVM、固件提取、SQLite（本机 capabilities：**sqlite unavailable**，Node 版本不满足 DatabaseSync.limits）等。  
本机 `rea capabilities --json`：`ghidra` **not_configured**；macOS native 部分 available。

### 1.6 证据与重建工程化

| 能力 | 用途 |
|------|------|
| `evidence-export` / `evidence-import` / `inspect-evidence-bundle` / `compare` | Evidence 包生命周期 |
| `build-reconstruction-obligation-ledger` / `evaluate-reconstruction-coverage` | 重建义务账本与覆盖率（fail-closed） |
| `inspect-analysis-view` | 对已有 Evidence 做投影视图 |

---

## 2. 现网 ARW 实际使用了什么（代码事实）

| 现网调用 | 位置 | 用途 |
|----------|------|------|
| `rea inspect-web-network-capture <har> har --json` | `adapters/rea/__init__.py` → `confirm_har_with_rea` | HAR 是否含 FormId/端点标记 |
| `rea capture-browser-scenario <scenario.json> --json` | `capture_scenario.py` | 登录/开单场景（有限） |
| **自研 CDP**（非 REA 工具） | `capture_scenario.py` | `Network.enable`、`Runtime.evaluate`、`FormManager.ShowClientDynamicForm`、**硬编码** `ExecuteBillQuery` |
| Python 自解析 HAR 抽金行 | `__init__.py` `extract_gold_rows_from_har` / `enrich_auto_gold_rows_from_har` | 查询黄金样例 |
| `resolve_rea_bin` / Chrome CDP 拉起 | `local_config.py` | 工具可达性 |

**未在适配器中调用的、但对「全量受控逆向」关键的官方能力（抽样对照，非臆造）**：

- `list-browser-targets` / `inspect-web-page`
- `analyze-web-bundle` / `export-web-scripts` / `recover-javascript-sources`
- `observe-web-session` / `observe-web-execution` / `inspect-web-event-listeners`
- `trace-web-module-imports` / `trace-web-source-location`
- `compare-web-captures`
- **按每个 FormOperation 生成** `capture-browser-scenario`（点保存/导出…并收 network Evidence）
- JS Application Graph / reconstruction ledger 全家桶
- pcap / Frida / 原生反编译（K3 Web 非刚需）

**数量级对照（客观）**：

| 维度 | REA 上限 | 现网接入 |
|------|----------|----------|
| MCP tools | **207** | 实际子进程调用约 **2** 个 CLI 命令 + 大量自研 CDP |
| CLI commands | **153** | 同上 |
| 与 K3 Web 直接相关（§1.1–1.3 粗算 ≥25） | 大部分未接线 | 仅 HAR 确认 + 部分 scenario + EQ 旁路 |

---

## 3. 对照表：能力域 × 现网 × 缺口

| 能力域 | REA 上限 | 现网 | 缺口结论 |
|--------|----------|------|----------|
| 操作核实（点按钮） | `capture-browser-scenario` 声明式 click + network 录制 | 只开单/EQ；并列 Save 等 **无** 逐操作 scenario | **主缺口**：并列功能证据未自动化 |
| 界面结构 | `inspect-web-page` DOM/a11y/脚本 | 无 | 未做 UI 结构证据 |
| 前端代码分析 | `analyze-web-bundle` + export/trace/recover | 无 | 未从 JS 挖端点 |
| 流程/会话观察 | `observe-web-session` / execution | 无 | 未录人机操作时间线 |
| API/流量分析 | `inspect-web-network-capture` + scenario network | 有 HAR 确认 + 自研 EQ | **只用了确认层**；未用 bundle/对比/监听器 |
| 回归对比 | `compare-web-captures` | 无 | 无捕获级 diff |
| 查询真源 | （无专用 EQ API） | 自研 CDP ExecuteBillQuery | 合理补丁；应标明「REA 场景词表不足时的受控扩展」 |
| SQL/表结构 | REA 非主路径（sqlite 工具另册） | SchemaCrawler | 正确并行；**不能替代** FormOperation HTTP 合同 |
| 人工 bindings | — | R5 硬闸依赖 `unit_bindings`/noop | **与「全量受控逆向」冲突**；应被 REA 自动证据取代 |

---

## 4. 全量落地怎么做（综合分析 · 仍不落码）

### 4.1 原则

1. **一轮叶逆向 = 编排整组相关 REA 能力**，输出统一 Evidence → 再生成 Unit；禁止再开「人填 path」主路径。  
2. **SQL/元数据 = 发现「有什么功能」**；**REA 场景+网络+JS = 核实「怎么调」**。两者并联，不互相冒充。  
3. 自研 CDP 仅保留官方 scenario **做不到**的缺口（如页内 evaluate / 金蝶 FormManager），并逐步收敛到「scenario 能表达则 scenario」。

### 4.2 建议管线（R1 受控阶段一次跑完）

```text
CDP 就绪
  → list-browser-targets + inspect-web-page（界面/脚本基线）
  → analyze-web-bundle（端点/路由候选）→ 可选 export-web-scripts + recover/trace
  → 对 checked_actions 中每个非 noop FormOperation：
        capture-browser-scenario（connect 已登录页 · click 操作 · 录 network）
     或 observe-web-session（人点 · 旁路窗）当自动化选择器不稳定
  → inspect-web-network-capture 对每份 HAR/场景产物
  → （可选）compare-web-captures 与基线
  → 机械写出 R1/unit_bindings.json（机器生成，非人填）
  → expand/bind → R5 全 unit_verified
```

### 4.3 优先级（只做与 K3 叶全量可执行相关的）

| 优先级 | 项 | 依据 |
|--------|----|------|
| P0 | 并列 FormOperation × `capture-browser-scenario` + network → 自动 binding | 直接消灭 7/10 blocked |
| P0 | `inspect-web-network-capture` 批处理场景产物（已有单 HAR 确认，需批量化） | 现网已验证 CLI 可用 |
| P1 | `inspect-web-page` + `analyze-web-bundle` | 无 HAR 时仍可能出端点候选；辅助选 CSS/按钮 |
| P1 | `observe-web-session` 作自动化失败时的 HITL 受控窗 | 官方为人操作设计 |
| P2 | export/trace/recover JS、compare captures、reconstruction ledger | 加深 F2/F3 与回归 |
| P3 | Electron/原生/ADB/Ghidra | 非当前 K3 Web 叶路径 |
| 工程 | 升级 `rea-agents` 6.7.0→6.8.0；评估 sqlite Node 要求 | doctor/npm 事实 |

### 4.4 明确不做 / 慎做

- **不把** Schema 表结构直接 codegen 成「假 Save」SQL 写库（绕过金蝶插件规则 = 假逆向）。  
- **不**调用 WebMCP.invokeTool（官方永不暴露）。  
- **不**在未授权环境对生产乱点写操作；scenario 须沙箱/测试账套策略（产品另锁）。

---

## 5. 一句话结论

**REA 本机上限约 207 MCP 工具 / 153 CLI；现网实质只用了「HAR 网络检视 + 有限 browser scenario」，查询靠自研 CDP。**  
并列功能失败的根因不是「SQL 没认出」，而是 **从未用 REA 受控能力把每个操作的网络合同采全**。  
全量落地 = 在 R1 编排 §1.1–1.2 相关能力自动产 binding，废除人填主路径。

---

## 6. 下一步（需你确认）

确认本分析无异议后，再单独立项写「REA 受控全量编排」落地步骤并改 `adapters/rea` + R1 Job——**本文不改业务码**。
