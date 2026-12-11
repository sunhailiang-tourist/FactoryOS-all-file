# REA + 传统 Web 逆向 · 认知壁垒（联网实据沉淀）

**用途**：后续逆向实践发现问题，据此提醒/纠正。  
**主轴**：最强反馈 = **逆向结果**（证据→契约→可复核单元），不绑死任一业务样例叶。  
**来源日期**：2026-11-10 · 官方 REA docs + 业内 Web API 逆向公开实践（非臆造）。

## 绝对口径

1. 平台工作主线是 **逆向产线结果**，不是某个 ERP 菜单案例叙事。
2. 资料/Agent 只做增强与缺口指引；**活证（HAR/CDP/scenario）定案**。
3. 禁止：把「只读查询通了」说成「整功能逆向完成」；禁止无证据假绿。

## REA 官方最强实施策略（morluto/rea · rea.tools · rea-agents）

| 原则 | 内容 |
|------|------|
| 证据导向 | 分析返回 Evidence + limitations/coverage；结论须可指回证据 |
| Web 双能力 | **被动**：CDP 观察页面/脚本/网络；**主动**：`capture-browser-scenario` 声明式动作（非通用遥控） |
| 静态 JS/Electron | `analyze-javascript-application` 不执行目标代码，出模块/路由/IPC 图 |
| 捕获→环境 | HAR/录制 → `environment-build` / AgentEnv；环境能力 ≤ 录制确认过的效果 |
| 工作流 | `investigate` / `compare` / guided reconstruction；一问一证据链 |
| 边界 | 二进制引擎（Ghidra/IDA/Hopper…）与 Web 轨分离；缺引擎不等于 Web 逆向失败 |
| 安装真源 | `npx rea-agents@latest setup`；doctor 对账 skill/MCP 版本漂移 |

## 传统 Web/API 逆向顶级实践（公开共识）

| 原则 | 内容 |
|------|------|
| 授权优先 | 仅对授权目标；写操作须另授权 |
| **一动作一观测** | 每次只做一件用户动作再停网，避免因果混淆（顶级纪律） |
| 库存化 | 按 resource×operation 建清单：method/path/入参/出参/依赖/证据日期 |
| HAR/CDP | 真浏览器会话；HAR 作主粮；注意 Worker/异步漏捕时可双源合并 |
| 读先于写 | 先只读回放验证契约；写路径单独取证 |
| 图先于码 | 先 API 流图/依赖边，再生成客户端；密钥脱敏 |
| 会话真实 | 连真实 Chrome CDP 保指纹/登录态，慎用可检测的无头栈 |

## 对本平台逆向的纠偏清单（发现问题就对照）

- [ ] 本轮产出是不是 **R1+ 可复核逆向结果**，而不是「资料看起来很多」？
- [ ] 是否违反「一动作一观测」导致只拿到查询类 HAR？
- [ ] Web-REA 被动档与 scenario 主动档是否分开验收？
- [ ] 单元绿是否都有 binding+金样？noop 绿能否冒充业务通？
- [ ] 结案口径是否显式（全单元 vs 切片），有无偷换？
- [ ] Agent/资料是否越权定案或假补 OpenAPI path 进 binding？

## 联网索引（核实用）

- https://github.com/morluto/rea
- https://rea.tools/
- https://rea.tools/guides/rl-environments/
- REA docs: browser observation / capture-browser-scenario / agent-environments / javascript-artifact-reconstruction
- 传统：authorization-first API RE；HAR→client；CDP 真浏览器发现
