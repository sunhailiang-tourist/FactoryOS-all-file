# ADR-ARW-006：Workspace Root

- Status: Accepted  
- Context: 架构曾写 workspace/，Cursor 协议曾相对设计目录，双根。  
- Decision: `ARW_WORKSPACE_ROOT` 唯一；默认 `apps/workspace/`；pool/evidence 均相对此根。  
- Consequences: 协议与架构已对齐。
