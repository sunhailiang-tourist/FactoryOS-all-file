# adapters — 外部工具真适配（禁止 Stub 充数）

| 计划目录 | 切片 | Port |
|----------|------|------|
| `schemacrawler/` | S2 | SchemaCrawlPort |
| `rea/` | S2 | ReaPort（不可达→显式失败码，禁止静默成功） |
| `db_readonly/` | S1–S2 | DbReadonlyPort |
| `coding_cursor/` | S5 | CodingAgentPort |
| `browser_use/` | Chrome 摸路 | browser-use × Google Chrome（PLAT-BU-v1.0.2 已落地 Port + 中转仓） |
| `flow_suggest/` | 业务流 A | 描述→FormOperation 候选（本刀 heuristic） |
| `function_profile/` | 预核 | 档案卡 + 业务流构图/核查 |

S0 不实现 Adapter，只保留本 README。
