# 03-机读契约

前后端与 Agent **禁止手写第二套**。

| 文件 | 用途 |
|------|------|
| [`状态码.yaml`](./状态码.yaml) | ARW_* 真源；启动加载 + 前端生成 |
| [`能力元模型.schema.json`](./能力元模型.schema.json) | Capability 发布前校验 |
| [`capability.ct.schema.json`](./capability.ct.schema.json) | R5 功能 CT 通用模版（≥1.2.0；全属性中文 title/description） |
| [`capability.ct.ANNOTATION.md`](./capability.ct.ANNOTATION.md) | **CT 注释绝对门禁**（人机双读；每次逆向必过 G_DOC） |
| [`capability.ct.example.bd_operator.json`](./capability.ct.example.bd_operator.json) | 业务员列表 CT 金样实例 |
| [`Cursor编码协议.md`](./Cursor编码协议.md) | CodingAgentPort + 磁盘工件 + 幂等 |
| [`前端自动路由.md`](./前端自动路由.md) | react-router + 模块注册表（唯一方案） |
