# 状态码发射矩阵（21/21）

真源：`../../03-机读契约/状态码.yaml`。架构与实现禁止发明未登记码。

| code | http | 主责模块 | 典型触发 | 前端处理建议 |
|------|------|----------|----------|--------------|
| ARW_OK | 200 | platform | 同步成功 | 展示 data |
| ARW_ACCEPTED | 202 | jobs | 异步 Job 入队 | 轮询 job |
| ARW_VALIDATION_ERROR | 400 | 各 controller | Pydantic/业务入参失败 | 字段级提示 |
| ARW_UNAUTHORIZED | 401 | platform.auth | 无会话/令牌无效 | 跳转登录 |
| ARW_FORBIDDEN | 403 | platform.auth / runtime | 角色不足；非只读策略 | 无权限页 |
| ARW_NOT_FOUND | 404 | 各 repository | id 不存在 | 404 |
| ARW_CONFLICT | 409 | pipeline / jobs / publish | 跳步；成功后同幂等键；阶段冲突 | 说明当前 stage |
| ARW_GATE_BLOCKED | 409 | gates | 人审未过却 encode/publish | CTA→审批台 |
| ARW_SOD_VIOLATION | 409 | platform.sod / gates | 同一 actor 违禁动作对 | 换人操作 |
| ARW_AGENT_FAILED | 502 | coding | Cursor/测试失败/超时 | 重跑或改计划 |
| ARW_VERIFY_FAILED | 422 | verify | Golden/负例未过 | Diff 台 |
| ARW_EVAL_INCOMPLETE | 422 | verify / publish | 缺 Negative/Boundary | 补套件 |
| ARW_READONLY_VIOLATION | 403 | adapters.db_readonly | 非 SELECT/写红线 | 安全告警 |
| ARW_AUTHZ_MISSING | 403 | authorization / targets | 无有效授权连 Target | 去备案 |
| ARW_TARGET_UNREACHABLE | 503 | targets | probe 失败 | 检查网络/凭据 |
| ARW_UPSTREAM_TIMEOUT | 504 | evidence / coding / verify | SchemaCrawler/DB/Agent 超时 | 重试 |
| ARW_FIDELITY_MISMATCH | 422 | capabilities / publish | F2/F3 证据不足 | 降级或补 rule_sources |
| ARW_PUBLISH_FROZEN | 409 | publish / pool | 改已发布不可变版本 | 升版 |
| ARW_TOOL_DEPRECATED | 410 | runtime / pool | 调用退役工具 | 换版本 |
| ARW_DESENSITIZE_REQUIRED | 403 | audit | 未脱敏导出 | 开脱敏或提权 |
| ARW_INTERNAL_ERROR | 500 | platform | 未分类异常 | 带 request_id 报障 |
