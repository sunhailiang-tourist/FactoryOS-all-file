# 07-工程实现 — ARW 代码真源

**是什么**：Agent Reverse Workbench 的可运行工程（对齐架构 v1.2）。  
**不是什么**：资料文档、对话逆向剧本、FactoryOS `src/`。

## 子路径

| 路径 | 用途 |
|------|------|
| `后端-api/` | D1：FastAPI 模块化单体 · Ports/Adapters · Job · Meta(SQLite) |
| `前端-web/` | D2：React + MUI + Registry 自动路由 |
| `工作区-workspace/` | `ARW_WORKSPACE_ROOT`：evidence / pool / reports |
| `PROGRESS.md` | S0–S8 对照矩阵进度 |

## 切片顺序（禁止跳）

见 `../02-技术架构/落地矩阵/SLICE-GWT-MATRIX.md`：**S0 → S8**（已按矩阵落地，进度见 PROGRESS.md）。

## 门禁 / 命令

```bash
# 后端（在 后端-api/）
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest -q
PYTHONPATH=. uvicorn app.main:app --reload --port 8787

# 前端（在 前端-web/）
npm install && npm run dev   # http://127.0.0.1:5177 ，代理到 :8787
```

身份头：`X-Actor-Id: actor_it|actor_biz|actor_audit|actor_admin`

## 变更纪律

- 新业务模块：先目录 `README.md`，再写实现。  
- 状态码只改 `../03-机读契约/状态码.yaml`，由生成脚本同步前后端。  
- REA Adapter **禁止 Stub 当成功**（架构 v1.2）。  
- 主线是平台切片；Cursor 对话手工逆向不计入 DoD。

## 文档链接

- [`../00-开工入口/平台落地线-ARW界面化.md`](../00-开工入口/平台落地线-ARW界面化.md)  
- [`../01-产品说明/产品规格-现行-v0.2.1.md`](../01-产品说明/产品规格-现行-v0.2.1.md)  
- [`../02-技术架构/架构说明书-现行-v1.2-最强逆向.md`](../02-技术架构/架构说明书-现行-v1.2-最强逆向.md)
