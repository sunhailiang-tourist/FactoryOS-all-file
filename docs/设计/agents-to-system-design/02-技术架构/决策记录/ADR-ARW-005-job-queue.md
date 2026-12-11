# ADR-ARW-005：Job 队列

- Status: Accepted  
- Context: Must 避免强依赖 MQ。  
- Decision: 同进程 asyncio Worker + jobs 表。  
- Consequences: 单 worker；Should 可外置队列。
