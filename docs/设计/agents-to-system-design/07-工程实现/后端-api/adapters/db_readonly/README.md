# adapters/db_readonly

**是什么**：DbReadonlyPort 真实现，委托 `06-工具脚本/mssql_readonly_guard.py`。  
**不负责**：改写铁律、直连未校验 SQL。

用法：`probe_readonly()` · `query(sql)` · `assert_write_forbidden(sql)`。
