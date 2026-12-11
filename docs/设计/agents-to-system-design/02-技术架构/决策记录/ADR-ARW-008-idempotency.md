# ADR-ARW-008：幂等

- Status: Accepted  
- Context: Cursor 协议曾与 v0.2.1 §D 冲突。  
- Decision: `idempotency_key=job_id:stage`；succeeded 后再提 → ARW_CONFLICT（admin+force 除外）；HTTP Idempotency-Key 映射到 job_id。  
- Consequences: 协议已回写。
