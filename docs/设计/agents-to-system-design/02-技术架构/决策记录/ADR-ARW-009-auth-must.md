# ADR-ARW-009：Must 鉴权

- Status: Accepted  
- Context: SoD 需要 actor_id，原架构无用户模型。  
- Decision: Must 使用本地 `actors` 表 + 请求头 `X-Actor-Id`（或开发态固定会话）；角色枚举 business|it|audit|admin；不做 SSO（Should）。  
- Consequences: 服务端强制校验；UI 藏菜单不算授权。
