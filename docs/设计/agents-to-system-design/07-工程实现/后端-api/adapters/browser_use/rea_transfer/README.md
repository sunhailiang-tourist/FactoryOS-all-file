# rea_transfer — browser-use → REA 对接中转站

本目录是摸路产物交给 REA 消费的 **唯一中转面**（PLAT-BU-v1.0.2 §1.4）。

| 做 | 不做 |
|----|------|
| 契约占位、样例、将来导出/校验脚本 | 调用 REA CLI / 写 scenario |
| 叶盘镜像 `{leaf}/browser_use/v1/rea_transfer/` | 直读 browser-use workspace 私有路径（REA 禁止） |

本版：建仓 + 本 README + `handoff.schema.json` 草稿。REA 未接时主链路仍可单独绿；中转可空包。
