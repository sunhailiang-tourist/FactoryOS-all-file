# ADR-ARW-003：Meta SQLite

- Status: Accepted  
- Context: 本地可演示优先。  
- Decision: Must 用 SQLite；Repository 接口 Postgres 友好；单 Job worker。  
- Consequences: 并发有限；生产 Should 升 Postgres。
