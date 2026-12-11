# 双灯塔私有化 MVP · 完整功能列表（适配版）

- **日期**：2026-07-23
- **口令**：`【PM模式启动】`
- **情报基线**：两厂 OA=钉钉；厂 A=金蝶 ERP；厂 B=疑似无 ERP（Path C 待调研终裁）
- **目标窗**：2026-11 私有化可部署、可验收
- **关联**：`pm-1401-*.md` · `pm-1417-path-fork-survey.md`

---

## 0. 一句话定义

> **同一套 Ax OS 私有化制品**，用 **钉钉 H5** 做统一入口；**厂 A 走金蝶 Path A**、**厂 B 走内置账本 Path C**；交付 D1 通病五项 + 报工闭环 + Studio 配置 + Shadow/开写治理 + Package 资产化——财务侧「能对账、能追、能撤」，行政侧「能配置、能双签」，车间侧「30 秒报工」。

```text
共用层：Silo 安装 · L0 内核 · Studio · 钉钉 · H5 · 审计/对账/撤回 · 人审三门
分叉层：厂 A = conn-erp-kingdee-*    |    厂 B = conn-mes-builtin
```

---

## 1. 功能总表（P0 必须 / P1 增强 / OUT 不做）

图例：`共用` = 两厂都要 · `仅A` · `仅B` · `平台` = 研发交付物（两厂部署复用）

### 1.1 私有化与运维（优雅部署的底盘）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| DEP-01 | Silo 拓扑安装包 | 平台 | **P0** | 每厂独立：API + PG16 + Redis（+可选 OSS）；**禁止** App 与 DB 同机 |
| DEP-02 | 一键/脚本安装 + 健康检查 | 平台 | **P0** | 安装、启停、探针、版本号可见 |
| DEP-03 | 运维 Runbook | 平台 | **P0** | 备份恢复、升级、密钥轮换、drift 处置、熔断 |
| DEP-04 | secrets_ref 凭证注入 | 共用 | **P0** | 界面无明文密钥；金蝶/钉钉凭证均走密钥引用 |
| DEP-05 | Edge Agent（私网出站） | 仅A（条件） | **P0*** | 金蝶在私网时阻塞；公有云金蝶可降为 P1 |
| DEP-06 | 单租户也强制 tenant_id | 共用 | **P0** | 两厂各 Silo 各一 tenant；License 硬拒绝 |
| DEP-07 | 实例健康面板 | 共用 | **P1** | API/Audit/Connector/Edge 状态（五域·平台治理） |
| DEP-08 | 离线/弱网车间策略说明 | 共用 | **P1** | 文档级；不做完整断网 Edge 产线 |

### 1.2 平台信任内核（L0 · 两厂相同）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| CORE-01 | Graph 版本与 Freeze | 共用 | **P0** | draft→freeze；未 freeze 禁 L2 写 |
| CORE-02 | Rule 引擎 deny-default | 共用 | **P0** | 报工/撤回绑定 Graph 版本 |
| CORE-03 | Execution 唯一写路径 | 共用 | **P0** | 幂等键 · Saga/Compensator · Shadow/dry_run |
| CORE-04 | Audit append-only | 共用 | **P0** | 全链路事件可检索可导出 |
| CORE-05 | ExecutionEvidence | 共用 | **P0** | 按 Execution ID 下钻证据 |
| CORE-06 | WORK_REPORT_REVERT（≤24h） | 共用 | **P0** | 演示级撤回；A 撤 ERP / B 撤 builtin |
| CORE-07 | 对账 Job + drift 告警 | 共用 | **P0** | A 对金蝶 read-back；B 对 builtin |
| CORE-08 | Agent 只出 DSL 计划 | 平台 | **P0** | 禁止直写 Legacy/builtin |
| CORE-09 | License 按 Pack 硬拒绝 | 共用 | **P0** | 未购 connector 返回 403 |

### 1.3 配置面 · Studio / Registry / Package

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| STU-01 | 登录 V4（含租户 ID） | 共用 | **P0** | 底注：私有化部署 · 多租户 SaaS |
| STU-02 | 五域 IA 壳 | 共用 | **P0** | 制造全景/产业连接/资产与复制/运营与合规/平台治理 |
| STU-03 | Studio 六步真 API | 平台 | **P0** | Connect→Discover→Map→Prove→Freeze→Export；零改 Git |
| STU-04 | Path 模板：Path A / Path C | 平台 | **P0** | A=金蝶+钉钉；C=builtin+钉钉 |
| STU-05 | G-FREEZE 上屏 | 共用 | **P0** | business_owner 冻结；Audit 留痕 |
| STU-06 | Shadow 看板（≥14 天） | 共用 | **P0** | simulated 不调写连接器 |
| STU-07 | G-WRITE-APPROVE 双签 | 共用 | **P0** | admin + business_owner；解锁生产写 |
| STU-08 | Package export | 共用 | **P0** | 每厂结案必须 export（资产化） |
| STU-09 | Package import | 平台 | **P0** | **同 Path 可复用**；A↛B 直拷金蝶映射 |
| STU-10 | Override 差量（租户级 connector） | 共用 | **P1** | D1 够用最小差量；完整可视化可后置 |
| STU-11 | 制造全景 KPI 轻页 | 共用 | **P1** | 今日报工/待确认/漂移/Shadow 天数 |

### 1.4 钉钉 OA 入口（两厂共用红利）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| DT-01 | conn-dingtalk Pack | 平台 | **P0** | **新建落仓**（当前仅 SKU 名） |
| DT-02 | 企业内部 H5 容器接入 | 共用 | **P0** | 工人/主管入口 |
| DT-03 | 主管待办推送 | 共用 | **P0** | 确认/驳回 |
| DT-04 | 开写/驳回结果通知 | 共用 | **P1** | 工人可知终态 |
| DT-05 | 钉钉组织与租户映射 | 共用 | **P0** | actor ↔ 钉钉 userid |
| DT-06 | 泛微/致远 OA 读写 | — | **OUT** | 仍预留；不进本 MVP |

### 1.5 终端 · h5-worker（车间轻松）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| H5-01 | H-00～H-07 报工闭环页 | 共用 | **P0** | 入口/首页/输入/确认/待审/审批/历史/结果 |
| H5-02 | 顶栏三态 | 共用 | **P0** | Shadow / 未批准开写 / 已批准 |
| H5-03 | 语音主路径 + 扫码/大按钮 fallback | 共用 | **P0** | 低置信不执行 |
| H5-04 | Harness 确认门 | 共用 | **P0** | 未确认不写 |
| H5-05 | 工人 P50≤30s · 10 分钟上岗 | 共用 | **P0** | UX 度量 |
| H5-06 | H-04 文案门禁 | 共用 | **P0** | **禁止**「ERP/Connector 已成功」过早叙事 |
| H5-07 | 拍照留证（不直写） | 共用 | **P1** | 进 Evidence/OSS，不跳确认 |
| H5-08 | 独立原生 App | — | **OUT** | Phase1 不做 |

### 1.6 厂 A · 金蝶 Path A（ERP 打通）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| KA-01 | conn-erp-kingdee-read | 仅A | **P0** | QUERY_WO 等 |
| KA-02 | conn-erp-kingdee-write | 仅A | **P0** | WORK_REPORT 落账 |
| KA-03 | WORK_REPORT_REVERT → 金蝶 | 仅A | **P0** | 与 CORE-06 联通 |
| KA-04 | 对账 read-back vs 金蝶 | 仅A | **P0** | 零 unexplained drift 或可解释告警 |
| KA-05 | Blueprint + 字段映射（Registry） | 仅A | **P0** | Studio Map 落库 |
| KA-06 | 金蝶连通性检测（Connect） | 仅A | **P0** | 失败可读原因 |
| KA-07 | 样例→真实版本适配 | 仅A | **P0** | 调研后锁定 Cloud/星空等 |
| KA-08 | 金蝶财务总账/付款 | — | **OUT** | 禁止自动财务 |
| KA-09 | 用友等其他 ERP | — | **OUT** | 本季不扩厂商 |

### 1.7 厂 B · B-Lite Path C（无 ERP）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| BL-01 | conn-mes-builtin | 仅B | **P0** | 内置 PG 账本读写 |
| BL-02 | builtin_ledger 最小表集 | 仅B | **P0** | 物料/工单/工作中心/报工行 |
| BL-03 | CSV/导入模板 + import 工具 | 仅B | **P0** | 种子工单；非全量主数据治理 |
| BL-04 | B0 编码 workshop 产物落库 | 仅B | **P0** | 物料码/工单号/工序规则书面签字 |
| BL-05 | QUERY_WO / WORK_REPORT / REVERT | 仅B | **P0** | 与 A 同动词，目标不同 |
| BL-06 | 对账 Job vs builtin | 仅B | **P0** | AC-B-LITE BL-07 |
| BL-07 | 访问未配置 erp-* → 403 | 仅B | **P0** | 防止误配 Path A |
| BL-08 | Shadow 不写 builtin | 仅B | **P0** | 与 A 同纪律 |
| BL-09 | 「财务」只读运营视图 | 仅B | **P1** | 对内置账本的审计/对账；**不宣称 ERP 打通** |
| BL-10 | 把 B-Lite 当完整 ERP 销售 | — | **OUT** | 规格明确禁止 |
| BL-11 | 无编码规范强上 | — | **OUT** | 准入不接 |

### 1.8 运营与合规（财务/行政轻松）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| OPS-01 | 审计时间线（筛选工单/人/动词） | 共用 | **P0** | 运营与合规域 |
| OPS-02 | 审计导出 | 共用 | **P0** | 财务/合规留存 |
| OPS-03 | 对账中心 + drift 列表 | 共用 | **P0** | A=金蝶；B=builtin |
| OPS-04 | Evidence 下钻页 | 共用 | **P0** | 跨系统追踪的「单点真相」 |
| OPS-05 | Revert 操作台（授权角色） | 共用 | **P0** | 财务敢用的前提 |
| OPS-06 | 开写/冻结写运维动作 | 共用 | **P0** | drift 时冻结写 → 再 Prove |
| OPS-07 | 角色：工人/主管/integrator/admin/owner | 共用 | **P0** | 最小 RBAC |
| OPS-08 | 老板经营看板 / 全厂问数 | — | **OUT** | D2+ |
| OPS-09 | 计件工资定稿 | — | **OUT** | D2 |

### 1.9 报工业务资产（Graph / Skill）

| ID | 功能 | 范围 | 优先级 | 说明 |
|----|------|------|--------|------|
| BIZ-01 | graph-work-report（可 freeze） | 共用 | **P0** | 两厂同模板，Connector 分叉 |
| BIZ-02 | skill-work-report-v1 | 共用 | **P0** | 意图→DSL |
| BIZ-03 | CMV：QUERY_WO / WORK_REPORT / REVERT / HISTORY | 共用 | **P0** | 动词稳定 |
| BIZ-04 | 通病五项机制验收清单 | 共用 | **P0** | 只读·受控写·审计·撤回·每日对账 |
| BIZ-05 | 质量/排产/WMS 写 | — | **OUT** | D2 / Phase2+ |

---

## 2. 按角色的「最小可用」切片

| 角色 | 必须会用的功能（P0） |
|------|----------------------|
| **车间工人** | 钉钉打开 H5 → 说/扫/点报工 → 看待审/历史 |
| **车间主管** | 钉钉待办确认/驳回 |
| **财务/对账** | 对账中心 · drift · Evidence · 审计导出 · Revert（授权） |
| **业务 owner** | Freeze Graph · 开写双签 · UAT 签字 |
| **实施顾问** | Studio 六步 · Package · 凭证配置 · Path 模板选型 |
| **厂 IT** | Silo 安装/备份 · 健康检查 ·（A）Edge |

---

## 3. 两厂部署清单（优雅私有化）

### 3.1 每厂共通交付物

1. Silo 运行实例（已安装）  
2. 钉钉应用已发布 + 租户映射  
3. frozen 报工 Graph + Rule  
4. Shadow≥14d 报告  
5. 开写双签记录  
6. UAT 签字 + D1 五项勾选  
7. Implementation Package export  
8. Runbook 交接  

### 3.2 厂 A 增量

- 金蝶 read/write Connector 已 Prove  
- Edge（若私网）online  
- 对账对象 = 金蝶  

### 3.3 厂 B 增量

- 编码 workshop 书面结案  
- builtin 表 + CSV 种子数据  
- License 含 `conn-mes-builtin`  
- 对账对象 = builtin（话术不得写「已接 ERP」）  

---

## 4. 验收锚点（功能 → 正式套件）

| 功能簇 | 验收 |
|--------|------|
| 内核 + 负向 | BASE-001 P0 |
| Studio / Package / 双签 | STU-001 P0 |
| H5 / 钉钉体验 | UX-001 P0 |
| 厂 A 金蝶闭环 | MVP-001 Path A |
| 厂 B 内置账本 | B-LITE-001 |
| 私有化安装 | PM-AC-01/02（见 ac-draft）+ Runbook 演习 |

**单厂可宣告 D1**：

```text
BASE + STU + UX + (MVP-A 或 B-LITE) + Shadow报告 + UAT + Package
```

**2026-11 推荐结案态**：

| 厂 | 状态 |
|----|------|
| A | Path A **D1 结案** |
| B | B-Lite **编码结案 + Shadow/UAT**；冲刺则同步 D1 |

---

## 5. OUT 清单（防膨胀 · 写进合同/宣讲）

- 传统 OA（泛微/致远）替换  
- 自动财务过账 / 付款 / 成本结转  
- 计件工资定稿、APS、质量全链、WMS/PLM  
- Data-L3 全厂数仓、跨厂汇总  
- 独立 App、MCP 对外开放、Experience Graph  
- AI 自动 freeze / 静默开写  
- 无 Shadow 直接生产写  
- 把厂 B 宣传成「ERP 已打通」  

---

## 6. 平台研发优先序（功能依赖）

```text
① DEP 安装包 + CORE 保持绿
② STU-UI（1b）收口
③ DT 钉钉 Pack + H5 主路径
④ KA 金蝶真实化（厂 A）∥ BL builtin 增量（厂 B，+2～4 周）
⑤ 厂 A Shadow→开写→Package
⑥ 厂 B workshop→Shadow→（冲刺）开写→Package
```

---

## 7. 调研后可能微调的开关

| 调研结论 | 功能列表调整 |
|----------|--------------|
| 厂 B 实为半套金蝶且 11 月前有 API | 评估改 Path A；BL-* 降级或取消 |
| 厂 B 有 MES 无 ERP | 引入 Path B 功能簇（替换 BL） |
| 金蝶公有云 | DEP-05 Edge 降 P1 |
| 钉钉待办 API 不可用 | DT-03 改「H5 主管台轮询」应急；仍 P0 要有确认门 |
| 厂 B 无编码规范 | **BL 整簇停工**；该厂不进 11 月硬承诺 |

---

**本表即当前情报下「适配 · 完整 · 优雅私有化」的 MVP 功能全集：P0 做完可部署可验收；P1 锦上添花；OUT 一律不进 11 月范围。**
