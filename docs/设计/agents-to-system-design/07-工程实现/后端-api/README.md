# 后端-api（D1）

**是什么**：ARW FastAPI 模块化单体 —— 编排 + Ports/Adapters + Job + Meta(SQLite)。  
**不负责**：React UI；REA/SchemaCrawler 本体（经 Adapter 调用）。

## 子路径

| 路径 | 用途 |
|------|------|
| `app/platform/` | envelope · status_codes · sqlite · actors |
| `app/features/` | 阶段模块（S1+ 填充；S0 仅占位 README） |
| `adapters/` | schemacrawler / rea / db_readonly / coding_cursor（S2+） |
| `tests/` | pytest |
| `scripts/` | 从 yaml 生成状态码常量 |

## 门禁

```bash
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --port 8787
# GET /health → code=ARW_OK
```

## 文档

架构 v1.2 · API-MUST · 状态码.yaml
