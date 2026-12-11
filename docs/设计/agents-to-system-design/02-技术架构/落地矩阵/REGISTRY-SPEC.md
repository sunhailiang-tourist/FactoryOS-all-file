# 九大注册表规格（产品 §10.3 ↔ 架构）

每条登记强制四字段：`summary` · `problem` · `usage` · 标识符（与 FactoryOS 注册表门禁同构）。

| Registry 标识 | 存储 / 加载 | 写者 | 读者 | summary | problem | usage |
|---------------|-------------|------|------|---------|---------|-------|
| `API_ROUTER_REGISTRY` | `features/*/controller` 挂载表 + `main.py` include | 平台启动 | 网关 | HTTP 域路由清单 | 防止散落 include | `register_router(domain, router)` |
| `PIPELINE_STAGE_REGISTRY` | `platform/pipeline_stages.yaml` 或代码常量 0–10 | 平台 | pipeline / gates | 阶段定义与前置 | 跳步无据 | `assert_can_enter(stage)` |
| `TOOL_ADAPTER_REGISTRY` | DI：Port→Adapter 绑定 | 启动/settings | evidence/coding/verify | 外部工具适配器 | 可替换探测 | `get_adapter("schemacrawler")` |
| `CODING_AGENT_REGISTRY` | `agent_registry` 表 + 适配器类名 | agents_registry | coding | 编码 Agent 实现 | Cursor 可换 | `resolve_coding_agent(id)` |
| `AGENT_REGISTRY` | `agent_registry` 表 | agents_registry | coding/runtime | Coding+Consumer 治理档案 | 无主 Agent | CRUD `/api/v1/agents` |
| `TOOL_REGISTRY` | `tool_registry` 表（不可变行） | publish | runtime/pool | 已发布功能包 | 无版本治理 | 调用前 `get(cap, ver)` |
| `STATUS_CODE_REGISTRY` | `03-机读契约/状态码.yaml` | 契约变更流程 | 全栈 | 状态码真源 | 前后端分叉 | 启动加载 + codegen |
| `FRONTEND_MODULE_REGISTRY` | `web/src/registry/modules.ts` | 前端模块作者 | router/菜单 | 菜单与路由 | 路由漂移 | 见 `前端自动路由.md` |
| `DOMAIN_TEMPLATE_REGISTRY` | `platform/domain_templates/*.json` | 平台/IT | wizard | 制造域模板（销售价等） | 空白草案难写 | 向导选模板预填 capability |

**依赖规则**：业务 Service 只通过 Registry API 解析适配器/Agent；禁止 `from adapters.coding_cursor import X`。
