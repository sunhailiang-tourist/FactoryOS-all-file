# 可行性落地：A+B+C（Cursor 代跑）

**决策**：采用对方最小方案。Cursor = 组件 B 的编码 Agent。  
**范围**：只验证 1 条制造业业务链 → 1 个可调用功能包。  
**工作根**：仅本目录 `agents-to-system-design/`（不越界）。  
**连库铁律**：即使账号有写权限，也 **只读**；唯一入口 `scripts/mysql_readonly_guard.py`（见 `REDLINE-MYSQL-READONLY.md`）。

---

## 1. Cursor 能否充当编码 Agent？

**能。**

| 角色 | 谁做 |
|------|------|
| 组件 B · 编码 Agent | **本窗口 Cursor（我）**：读证据、定 capability、写实现与测试 |
| 组件 A · SchemaCrawler | 我代跑 CLI；你提供只读库连接 |
| 组件 B · REA | 可选 MCP；仅当「表结构+文档仍说不清实现」时启用 |
| 组件 C · 对照验收 | 我写自动化测试；你提供原系统样例输入/输出（或只读查询权限） |

本机已具备：Java 21（SchemaCrawler）、Node 22 + `rea-agents@6.5.0`（可装 REA）、Docker。  
当前 Cursor MCP 仅见 Figma，**REA 尚未注册**——需要时再 `npx rea-agents setup`（须你批准）。

---

## 2. 工具综合分析（只保留 A/B/C）

| 组件 | 工具 | 作用 | 何时必须 | 风险/成本 |
|------|------|------|----------|-----------|
| A | **SchemaCrawler** | JDBC 抽表/字段/FK/视图 → 文本/JSON 底稿 | 有真库时 **必须** | 需 Java17+；只要只读账号；输出可能很大，要按模块 grep 收窄 |
| B1 | **Cursor Agent** | 业务动词、规则、最小代码、测试 | **必须** | 消耗对话/API 额度；需你确认边界 |
| B2 | **REA** | 无源码客户端/二进制/Electron 行为证据 | **按需**（SQL+文档不够时） | 原生分析可能要 Ghidra/IDA/Hopper；合法授权软件；setup 改 MCP 配置 |
| C | **pytest/脚本 + 原系统对照** | 同输入对比字段/计算/权限/异常 | **必须** | 需要原系统可复现样例；无样例则无法宣称「可商用」 |

**明确不做（可行性阶段）**：多 Agent 平台、dbhub/OpenAPI 全家桶、写操作网关、Agent 编排调度。

---

## 3. 精简怎么落地（Cursor 代跑全程）

### 阶段 0 · 你提供材料（我无法凭空连库）

1. **只读库**：类型（PG/MSSQL/Oracle/MySQL）+ 连接串或导出的 schema DDL  
2. **选 1 条链**（建议：价格/可销，或你指定）  
3. **铁律/文档**：该功能的业务规则（半页也行）  
4. **对照样例**：≥3 组「输入 → 原系统真实输出」（可截图/导出表）  
5. （可选）客户端安装包路径——仅当要开 REA  

### 阶段 1 · A 抽结构

```
SchemaCrawler → 本目录 evidence/schema/
按业务关键词收窄表清单 → evidence/schema/focus.md
```

### 阶段 2 · B 定能力 + 出码

```
输入: focus schema + 铁律/文档 (+ REA 证据若需要)
输出: capability.json + 最小实现 + commands
停机点: 你确认「业务动词与边界」后再写实现
```

### 阶段 3 · C 对照验收

```
自动化测试: 同输入打新功能包 vs 原系统黄金结果
绿 = 可行性通过；红 = 修规则/加证据，不扩工具
```

### 目录约定（仅本根下）

```
agents-to-system-design/
  FEASIBILITY-ABC-PLAN.md          ← 本说明
  evidence/schema/                 ← A 产出
  evidence/rea/                    ← B2 按需
  pool/<capability_id>/            ← capability + code + tests
  verify/                          ← C 对照用例与报告
```

---

## 4. 成本说明（量级，非报价单）

| 项 | 量级 | 说明 |
|----|------|------|
| 软件许可 | **$0**（A/B 开源路径） | SchemaCrawler、Cursor 已有、REA MIT；若用 IDA/Hopper 另计你已有授权 |
| 人力（你） | **0.5～1 天** | 备库账号、铁律、3+ 对照样例、2 次确认（边界 / 验收） |
| 人力（Cursor 代跑） | **约 1～2 个专注工作日** | 单链：抽库→能力→实现→对照；卡在缺样例/缺库时会停 |
| LLM/Cursor 用量 | **中等** | 单链通常数十次工具调用级；开 REA 深挖会明显增加 |
| 基础设施 | **可忽略** | 本机 Java/Node 已有；无需云集群 |
| 失败成本 | **低** | 不建平台；最坏是单链证据不足，换链或补 REA/样例 |

**通过标准（花钱/花时间的验收线）**：同 3 组样例，功能包输出与原系统一致（允许你书面接受的字段差）。

---

## 5. 你一句话即可开工

回复例如：

`可以开始 ABC：业务链=价格可销；库=…；样例稍后给`

缺库/缺样例时我只搭目录与 capability 草稿，**不假装对照通过**。
