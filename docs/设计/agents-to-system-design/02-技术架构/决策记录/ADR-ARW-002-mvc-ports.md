# ADR-ARW-002：MVC + Ports

- Status: Accepted  
- Context: 产品硬约束 MVC；外部工具多变。  
- Decision: 模块内 Controller→Service→Repository；对外 SchemaCrawler/REA/DB/Cursor/FS/Secret 仅经 Ports。  
- Consequences: 可测假适配器；禁止 Service import 具体 Adapter 类。
