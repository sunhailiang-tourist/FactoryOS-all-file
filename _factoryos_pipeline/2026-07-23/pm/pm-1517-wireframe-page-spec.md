# MVP 线框页清单 · 管理端 + 终端（宣讲版）

- **日期**：2026-07-23
- **Figma**：https://www.figma.com/design/EABqp85gpgYnQ2CTC6tpw1  
  - 保留：A 流程 / B·C 示意  
  - **新增功能线框**：D 映射 · E 管理端 F-W* · F 终端 F-H*（见 `FIGMA-MVP-WIREFRAMES.md`）
- **情报**：钉钉双厂 · 厂A金蝶 Path A · 厂B Path C
- **用途**：PM 宣讲 · 后端拆表/接口 · 前端实现 · 设计还原

## 设计约定（每帧强制）

| 区域 | 内容 |
|------|------|
| 左/上 UI | 可点击线框（五域 / H5） |
| 右栏「业务闭环」 | 入口→步骤→出口→失败分支 |
| 底栏「工程契约」 | API · 关键实体 · 状态机 · 角色权限 |
| 角标 | Path A / Path C / 共用 · P0 |

## 管理端帧（W）

| ID | 帧名 | 闭环 | 关键 API（示意） | 关键实体 |
|----|------|------|----------------|----------|
| W-00 | 总览·业务链路图 | 全链路地图 | — | — |
| W-01 | 登录 V4 | 鉴权进租户 | POST /auth/login | Tenant, User |
| W-02 | 制造全景 KPI | 运营感知 | GET /kpi/summary | Aggregation |
| W-03 | Studio·Connect | 连通+Path选型 | POST /integration/connect/test | ConnectorInstance |
| W-04 | Studio·Discover | CMV发现 | POST /integration/discover | BlueprintCandidate |
| W-05 | Studio·Map | 四动词映射 | PUT /integration/mappings/{packId} | FieldMapping |
| W-06 | Studio·Prove | Shadow+契约测 | POST /integration/prove/run | ProveReport |
| W-07 | Studio·Freeze | G-FREEZE | POST /graphs/{id}/freeze | GraphVersion |
| W-08 | Studio·Export | Package资产 | POST /packages/export | ImplementationPackage |
| W-09 | 开写双签台 | G-WRITE-APPROVE | PUT /tenants/{id}/settings | TenantSettings |
| W-10 | 对账中心 | 每日对账闭环 | POST /reconciliation/run | ReconciliationReport |
| W-11 | 审计+Evidence | 全链路追责 | GET /audit/events · /executions/{id}/evidence | AuditEvent, Evidence |
| W-12 | Revert台 | ≤24h撤回 | POST /execute (REVERT) | ExecutionRecord |
| W-13 | 平台治理 | 租户/License/健康 | GET /tenants · /health | License, Instance |
| W-14 | Import第二厂 | 同Path复制 | POST /packages/import | Package |

## 终端帧（H）

| ID | 帧名 | 闭环 | 关键 API | 关键实体 |
|----|------|------|---------|----------|
| H-00 | 入口 | 钉钉容器进租户 | SSO | Session |
| H-01 | 首页 | 选报工意图 | GET skills | — |
| H-02 | 输入 | 说/扫/点→Perception | POST /perception | PerceptionOutput |
| H-03 | 确认草稿 | Harness门 | POST /agent/plan · /harness/confirm | DslPlan |
| H-04 | 待主管 | **禁ERP成功叙事** | — | PendingApproval |
| H-05 | 主管审批 | 确认才写 | POST /harness/confirm | Approval |
| H-06 | 历史 | 本人工单 | GET QUERY_WO/HISTORY | — |
| H-07 | 结果 | 开写后才展示落账 | GET /executions/{id} | ExecutionRecord |
| H-S | 三态条 | shadow/未开写/已开写 | tenant settings | TenantSettings |

## 两条垂直闭环（必须可指认）

### 闭环 α · 厂A Path A（金蝶）
Connect(金蝶+钉钉)→…→Freeze→Shadow≥14d→双签→工人报工→主管确认→WORK_REPORT→金蝶→对账→可Revert

### 闭环 β · 厂B Path C（builtin）
编码workshop→Connect(builtin+钉钉)→…→Freeze→Shadow→双签→报工→builtin→对账（**不宣称ERP**）
