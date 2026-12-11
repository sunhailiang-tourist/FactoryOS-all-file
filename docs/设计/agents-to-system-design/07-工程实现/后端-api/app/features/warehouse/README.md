# warehouse · 资料仓库只读通道

**一句话**：项目总仓 HTTP 观察面；**只读**已落盘资料，不接管先验资料台 / 地图 / 抓取写路径。

## 边界

| 负责 | 不负责 |
|------|--------|
| `GET .../warehouse/*` 只读投影；`POST .../github/file` 仅读仓内文件 | 改 `prior_*` 写接口、PriorDesk、discover、L1 |
| `POST .../sql-schema/export`：**独立**整库结构导出（无行数据） | 清空库、入库、爬取、上传、菜单抓取 |

## 路由前缀

`/api/v1/projects/{project_id}/warehouse`

## SQL识库相关

| 路径 | 说明 |
|------|------|
| `GET /sql-recognition` | 全量功能抓取素材（只读 map_nodes / catalog_phase） |
| `GET /sop-precheck` | 映射 + 汇总壳 + 模块首页 |
| `GET /sop-precheck/modules` | 二级①模块分页（`grade`/`q`/`limit`/`offset`） |
| `GET /sop-precheck/leaves` | 二级②功能分页（建议 `module_id`） |
| `GET /sop-precheck/leaves/{id}` | 单叶 `structure_json` 真源 |
| `GET /sop-precheck/materials/{id}` | 汇总壳正文（或叶 id 兼容） |

**映射（通用）**：模块=>功能；汇总壳=`catalog/{project_id}/structure_precheck_*.json`；真源=`meta.map_nodes`。换项目只换 `project_id`。
| `GET|POST /sql-schema*` | 完整sql结构：列表 / 正文 / **导出** → `完整sql库表结构/` |

## 变更纪律

- 新增观察槽：本目录 service + controller；禁止去改 prior controller 语义。
- 结构导出仅 `sql_schema_export.py`；禁止掺入 discover / catalog_jobs。
- 测试：`tests/test_warehouse_observe.py`（只测本通道）。
