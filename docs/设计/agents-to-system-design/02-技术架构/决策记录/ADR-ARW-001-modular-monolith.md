# ADR-ARW-001：模块化单体

- Status: Accepted  
- Context: Must 团队小，审计与阶段状态需同库事务。  
- Decision: 单进程 FastAPI 模块化单体；模块边界按域；未来可 strangler 拆出。  
- Consequences: 共享 Meta DB；须逻辑表前缀/模块所有权；用 import-linter 防环。
