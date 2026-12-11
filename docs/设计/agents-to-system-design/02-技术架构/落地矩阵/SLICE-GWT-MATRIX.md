# 实施切片 × GWT × SMART 验收矩阵

| 切片 | 交付 | GWT# | SMART | DoD（可勾选） |
|------|------|------|-------|----------------|
| S0 | platform envelope、status 加载、sqlite、actors 假用户、空模块 README、依赖铁律 CI 骨架 | 1,2 | M4 | `/health`→ARW_OK；status-codes 与 yaml 一致；import 边界测试可跑 |
| S1 | authorization + targets + Guard probe + work_item 创建 | 4 | M3 | probe 可达；UPDATE/DELETE 探测→ARW_READONLY_VIOLATION；无授权→ARW_AUTHZ_MISSING |
| S2 | evidence + **SchemaCrawler + REA 双 Adapter（均真实现）** | 5 | — | 结构证据与 REA 证据均可产出非空产物；禁止 REA Stub 当成功 |
| S3 | capabilities + schema + DOMAIN_TEMPLATE 预填 | 1 | — | 合法 JSON 过 schema；缺 eval_suite_ref 失败；F2 无 rule_sources→FIDELITY_MISMATCH |
| S4 | gates + SoD + HITL snapshot | 9 | M5 | sod.on 时 Gate 后人同 encode→SOD_VIOLATION；未 Gate encode→GATE_BLOCKED/CONFLICT |
| S5 | jobs + coding + Cursor 模式 A + agent-complete | 6 | — | 生成 agent_plan.md+agent_job.json；成功后再同键→CONFLICT |
| S6 | verify + 试金石夹具 + Eval 五类检查 | 7 | M1,M2,M6 | Golden≥3；Neg≥2；Bound≥2；失败 ARW_VERIFY_FAILED；lookup p95 记录 |
| S7 | publish + tool_registry + MCP 描述 + audit export | 8,10 | — | 不可变行+MCP 文件；导出含哈希；未脱敏→DESENSITIZE_REQUIRED |
| S8 | Web 全 IA 路由 + FRONTEND_MODULE_REGISTRY | 3 | — | 13 路由可导航；IT 见目标系统菜单 |

**首期完成定义**：上表全部 DoD 勾满 = 产品 Must + GWT + SMART。
