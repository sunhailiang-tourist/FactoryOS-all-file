# projects — 项目 / 地图 HITL / 按叶开拆

**是什么**：ARW 产品 V1 主聚合根——双凭证项目、功能地图草案与确认、叶子逆向 Job。

**负责**：建项探测、discover 草案、节点编辑、confirm 门禁、leaf reverse（R0–R4）、Job 观测。

**真逆向 API**：`POST .../nodes/{id}/reverse` → `POST .../jobs/{id}/adjudicate` → `POST .../jobs/{id}/advance`  
终态落盘：`工作区-workspace/项目组/{真实系统项目}/系统模块/{模块}/{功能}/`（叶根 README + 注册文档；`R1`…`R6`；代码在 `R5/代码包/`）。  
项目级固定目录：`先验资料数据/` · `系统规则文档/`（跟项目走）。

**不负责**：旧 Target pipeline 全链路编码（仍走 capabilities/coding）；Chat 调精度。

**上下游**：上游 Web UI；下游 `secret_store` · `web_probe` · `db_readonly` · `map_discover`。

**文档**：`07-工程实现/产品设计-V1-项目地图HITL.md`  
**先验 WebAPI 双轨通用性**：[`PRIOR-WEBAPI-双轨通用性-落地方案.md`](./PRIOR-WEBAPI-双轨通用性-落地方案.md)（有/无 connect.env 开抓合同 · 开修口令见文内）
