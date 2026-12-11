# PM 功能树：双灯塔私有化 MVP（2026-11）

- **日期**：2026-07-23
- **口令**：`【PM模式启动】`
- **Path**：A（双厂默认）· 第二厂可评估 Path B
- **竖切边界**：私有化 Silo 可安装运行 + Studio 零仓库接入 + 钉钉报工闭环写 ERP + 对账/审计/撤回全链路；第二家以 Package import 复制

---

## 0. MVP 定义（可靠口径）

### 0.1 成功画面（2026-11）

| 角色 | 体验 | 系统落点 |
|------|------|----------|
| **车间工人** | 钉钉打开 H5，说/扫/点 30 秒报工；看得到本单状态 | `h5-worker` + 感知 fallback |
| **车间主管** | IM 待办确认/驳回；未确认不落账 | Harness confirm + 钉钉待办 |
| **财务/对账岗** | 每日对账、drift 告警、Evidence 可点开；可演示 Revert | 运营与合规：对账/审计/证据 |
| **行政/实施顾问** | 浏览器走完 Studio 六步；Freeze / Shadow / 开写双签；凭证 secrets_ref | 产业连接 + 平台治理 |
| **厂 IT** | 一台（套）私有化栈：API + PG + Redis +（可选）OSS；Edge 出站接内网 ERP | Silo + Edge Agent |

### 0.2 「OA 与 ERP 链路打通」在本方案中的精确含义

```text
OA（MVP）  = 钉钉（IM/待办/H5 入口/通知）——不是泛微/致远审批替换
ERP（MVP） = 客户账本权威（金蝶样例优先）——报工读单 + 受控写 + 对账 read-back
中枢      = Ax OS：Graph/Rule/Execution/Audit 唯一写路径 + Studio 配置
```

跨系统全链路追踪 = **ExecutionRecord + ExecutionEvidence + AuditEvent + ReconciliationReport**（Data-L1），账本事实仍在 ERP（Data-L0）。

### 0.3 双灯塔分工（对齐 08 §5）

| 灯塔 | 角色 | 周期预期 | 交付物 |
|------|------|----------|--------|
| **灯塔 A** | 第一次考古：七步完整 D1 | 客户窗 ≤90 天（含 Shadow≥14d） | Playbook v1 · Package v1 · D1 签字 |
| **灯塔 B** | 验证复制：import + 差量 workshop | 目标 **4–8 周** 全量 D1（同 ERP Silver 可压到 2–3 周 import + UAT） | Package 差量 · 复制 KPI |

两厂均为**内部灯塔**，须按外部客户标准验收（铁律 R5）。

---

## 1. 五域归属（MVP 必须上屏）

| 域 | 本轮是否涉及 | 页面/能力（最小集） |
|----|--------------|---------------------|
| **制造全景** | 是（轻） | 今日报工 / 待确认 / 对账漂移 / Shadow 倒计时（KPI 级，非 APS） |
| **产业连接** | **核心** | Studio 六步 · Connector 实例 · Path A 模板 · Edge 状态 |
| **资产与复制** | **核心** | Pack 目录 · Package export/import · 第二家复制清单 |
| **运营与合规** | **核心** | 审计时间线 · Evidence · 对账/drift · Revert 操作台 |
| **平台治理** | 是 | 租户/License · 人审三门状态 · 角色权限 · 私有化实例健康 |

**禁止**采用废止 IA：工作台 / 集成工作室 / 资产中心（旧 dashboard PNG）。

---

## 2. Studio / Import（必须）

| 步 | 涉及 | 人审 Gate | 备注 |
|----|------|-----------|------|
| Connect | ✅ | — | 测 ERP + 钉钉连通；禁生产写按钮 |
| Discover | ✅ | — | CMV 候选：QUERY_WO / WORK_REPORT / REVERT / HISTORY |
| Map | ✅ | — | 字段映射落 Registry（非改 Git YAML） |
| Prove | ✅ | G-SHADOW 准备 | Contract Test + 对账样例 |
| Freeze | ✅ | **G-FREEZE** | business_owner 冻结报工 Graph |
| Export | ✅ | — | Implementation Package（第二家入口） |
| （开写） | ✅ | **G-WRITE-APPROVE** | Shadow≥14d 后 admin+business_owner 双签 |

> 语义序：`G-FREEZE → G-SHADOW → G-WRITE-APPROVE`；向导 UI 仍可 Connect…Export，但 Freeze/开写语义不得颠倒。

---

## 3. H5（必须 · 阶段 2）

| 页 | 顶栏三态 | 关键文案门禁 |
|----|----------|--------------|
| H-00 入口 | shadow / 未批准 / 已批准 | 钉钉容器 |
| H-01 首页 | 同上 | 大按钮报工 |
| H-02 输入 | 同上 | 说/扫/拍/点；低置信不执行 |
| H-03 确认草稿 | 同上 | 未确认不写 |
| H-04 待主管 | 同上 | **禁「ERP 已成功」/过早 Connector 成功叙事** |
| H-05 主管审批 | 同上 | 驳回不写 |
| H-06 历史 | 同上 | 本人工单 |
| H-07 结果/证据 | 同上 | 仅开写后展示落账/对账结果 |

---

## 4. 竖切 MVP：必须实现的功能清单（优雅私有化）

> 判定标准：**缺任一项则不可对两厂承诺「11 月私有化上线」**。

### 4.1 P0 · 平台底座（已有/须保持绿）

| # | 能力 | 说明 | 验收锚点 |
|---|------|------|----------|
| P0-1 | L0 信任内核 | Graph freeze · Rule deny-default · Execution 唯一写 · Audit · Revert · 幂等 · Evidence | BASE-001 P0 |
| P0-2 | Registry 真源 | 配置 published = DB + Studio API；禁日常改 YAML 上线 | ADR-008 · STU |
| P0-3 | OpenAPI + Schema | v1.1.x 与 CMV 对齐 | 契约 Gate |

### 4.2 P0 · 私有化交付工程（「优雅」的硬条件）

| # | 能力 | 说明 | 为何必须 |
|---|------|------|----------|
| P0-4 | **Silo 安装拓扑** | 每厂：`apps/api` + PG16 + Redis +（可选 OSS）；App 与 DB **分机**；对齐 10 拓扑映射 | 04「数据不出厂」+ 10「禁止同机回退」 |
| P0-5 | **一键/脚本化安装 + Runbook** | 安装、备份、升级、健康检查、密钥注入（secrets_ref） | 无此则「私有化」= 研发驻场手工 |
| P0-6 | **Edge Agent**（私网） | 客户内网出站 WSS/HTTPS 代理 ERP | 灯塔 ERP 在私网时阻塞项 |
| P0-7 | 单租户也强制 `tenant_id` | 两厂 Silo 各一 tenant；License 硬拒绝 | ADR-003/007 |
| P0-8 | 可观测最小集 | 健康探针 · 审计可导出 · drift 告警通道 | 运维 Runbook · 可观测规格 |

### 4.3 P0 · 配置与复制（平台先行 1b）

| # | 能力 | 说明 | 验收锚点 |
|---|------|------|----------|
| P0-9 | Studio 六步 **浏览器真 API** | 零仓库 onboard | STU-001 · 阶段 1b |
| P0-10 | Path A 模板 | ERP write/read + 钉钉 | STU Path 模板 |
| P0-11 | Freeze / 开写 **上屏+Audit** | 双签可见 | STU-04/05 |
| P0-12 | Package export/import | 灯塔 B 复制单元 | STU-07 · ADR-003 |

### 4.4 P0 · 连接器与垂直闭环

| # | 能力 | 说明 | 验收锚点 |
|---|------|------|----------|
| P0-13 | **conn-erp-{vendor}-read/write** | 金蝶样例升级为两厂真实厂商（同厂商复用） | MVP A-01～A-04 |
| P0-14 | **conn-dingtalk**（新建） | H5 入口 · 待办确认 · 通知 | MVP A-06 · UX |
| P0-15 | 报工 Graph + Rule（frozen） | 通病模板 → workshop 差量 freeze | Gate 0' |
| P0-16 | Shadow≥14d | simulated 不调 Connector.write | Shadow 规格 · A-05 |
| P0-17 | 每日对账 Job | 零 unexplained drift 或告警 | K-01/K-02 · A-03 |
| P0-18 | WORK_REPORT_REVERT ≤24h 演示 | 财务敢用的前提 | A-04 · 08 及格线 |

### 4.5 P0 · 终端体验

| # | 能力 | 说明 | 验收锚点 |
|---|------|------|----------|
| P0-19 | h5-worker 主路径 | plan→confirm→execute | UX-001 Harness |
| P0-20 | 多模态 fallback | 语音主路径 + 扫码/大按钮；低置信不执行 | UX M-* |
| P0-21 | 工人 P50≤30s · 10 分钟上岗 | 车间「轻松」的可度量定义 | UX T-01/T-02 |

### 4.6 P0 · 财务 / 行政「轻松」最小集（非第二套系统）

| # | 能力 | 角色 | 说明 |
|---|------|------|------|
| P0-22 | 对账中心 + drift 列表 | 财务 | 与 ERP read-back；异常→冻结写→再 Prove |
| P0-23 | 审计时间线 + Evidence 下钻 | 财务/合规 | 工单号/执行人/Execution ID 可追 |
| P0-24 | 开写双签台 + Shadow 看板 | 行政/业务 owner | 人审三门可视化 |
| P0-25 | 登录 V4 + 五域壳 | 全体 | 品牌与部署态（私有化 · SaaS）可见 |

### 4.7 四 Gate 结案公式（锁死）

```text
单厂 D1 可宣告 =
  BASE-001 P0 绿
+ STU-001 P0 绿（含 UI）
+ UX-001 P0 绿
+ MVP-001 Path A P0 绿
+ Shadow≥14d 报告 + UAT 签字 + Package export
```

**双灯塔 11 月及格线（建议拍板）**：

| 等级 | 定义 |
|------|------|
| **推荐目标（可承诺）** | 灯塔 A：**D1 书面结案**；灯塔 B：**Package import 完成 + Shadow 进行中或 UAT 中**（最迟 B 在 12 月上旬结案） |
| **冲刺目标（资源充足）** | A+B **双 D1 结案**（要求：同 ERP 厂商、B 少差量、1b/UX 不延期） |
| **不可接受** | 仅 Demo/mock、无 Shadow、无 Package、改 YAML 实施、自动财务话术 |

---

## 5. 明确不做（防膨胀 · 11 月红线）

- 泛微/致远 **OA 读写替换**；行政流程引擎全家桶  
- 自动财务过账 / 付款 / 成本结转 / 无确认库存调整  
- 计件工资定稿、APS、质量全链、WMS 写、老板全链问数  
- Data-L3 全厂数仓 / 跨厂汇总  
- Path C B-Lite 作为灯塔主路径  
- AI 自动 freeze / 静默开写 / Agent 直写 Legacy  
- 为单厂硬编码内核 `if tenant/vendor`  
- 跳过阶段 1b 直接驻场改配置  

---

## 6. 时间盒（对齐 PLATFORM-FIRST · 倒推 2026-11）

```text
今（2026-07）     收口 1b STU-UI（Studio 真 API）
2026-08           阶段 2：h5-worker + conn-dingtalk + Edge PoC
2026-09           灯塔 A：Connect～Freeze · 进入 Shadow
2026-10 上旬      灯塔 A：Shadow≥14d 满 · 开写双签 · UAT
2026-10 下旬      灯塔 A：D1 签字 · Package export
2026-10～11       灯塔 B：import + 差量 · Shadow/UAT
2026-11 末        推荐：A 结案 + B 进入/完成 UAT；冲刺：双结案
```

**风险**：若 1b 延至 8 月底，则 11 月只保 **灯塔 A D1**，灯塔 B 降级为「复制启动」。

---

## 7. 私有化「优雅」检查清单（实施顾问视角）

- [ ] 安装文档 ≤1 天可完成 Silo 拉起（不含 ERP 联调）  
- [ ] 凭证全部 secrets_ref，界面无明文密钥  
- [ ] Studio 内完成两厂接入，**不发 Git 权限给客户**  
- [ ] 第一家 export 的 Package 在第二家可 import 出健康实例  
- [ ] 演示链路：报工 → 主管确认 → ERP 有单 → 对账一致 → Revert 拉回  
- [ ] 故障：drift 告警 → 冻结写 → Runbook 可执行  

---

## 8. 决策确认项（请用户拍板）

1. 两厂 ERP 是否 **同一厂商/版本**？（决定 B 是否 4–8 周可达成）  
2. IM 是否统一 **钉钉**（还是一家企微）？Phase1 只认证一个 IM。  
3. 11 月目标选 **推荐（A 结案 + B UAT）** 还是 **冲刺（双结案）**？  
4. 是否接受「OA = 钉钉」口径（传统 OA 进 2027 D2）？  
