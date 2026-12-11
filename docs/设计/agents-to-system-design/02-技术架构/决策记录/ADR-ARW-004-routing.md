# ADR-ARW-004：前端路由

- Status: Accepted  
- Context: AUTO-ROUTING 曾二选一。  
- Decision: 唯一方案 = react-router + FRONTEND_MODULE_REGISTRY；页面在 `modules/<id>/pages/**`。  
- Consequences: 契约已回写；禁止 glob 无登记路由。
