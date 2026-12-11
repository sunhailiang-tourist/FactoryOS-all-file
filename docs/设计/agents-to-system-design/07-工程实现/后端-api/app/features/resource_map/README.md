# resource_map · 项目资料预处理总线

**一句话**：叶级 Agent 粗提议 → Map 精确升格 → pack 软挂逆向/Web-REA；缺料只提醒不挡开整。

## 边界

| 负责 | 不负责 |
|------|--------|
| 提案/包/报告 落盘于叶 `先验/资源图/v1/` | 改 R2–R5 / 金样 / verified binding |
| **gap_ledger / capture_plan**（缺口账本 · 一动作一观测） | 把观察/OpenAPI path 升 binding |
| **gold_from_capture**（活证抽金样） | 编造金样行 |
| P-1 确定性补料（export / DOC_FETCH 替键） | 硬编码厂商 URL/表名公式 |
| M1 缺则补 op_manifest；M3 field_notes 标注 | 新增必填 UI；假绿放行 |

## 入口

- `ensure_leaf_resource_map(...)`（唯一对外编排；永不 raise 打穿 R1）
- 挂钩：`reverse_jobs.run_leaf_reverse_pipeline`（reset 后尽早；Web-REA 前合并；bind 后 M3）

## 门禁 / 验证

```bash
cd 07-工程实现/后端-api
pytest tests/test_resource_map_*.py -q
```

环境闸：`ARW_RESOURCE_MAP_ENABLED`（默认开）· `ARW_RESOURCE_MAP_AUTOFILL`（默认开）· `ARW_RESOURCE_MAP_LLM_PROPOSER`（默认关）

## 变更纪律

- 实现真源：策略 v0.4 + FD-v0.4.4（`02-技术架构/`）
- 冲突时以升格三态 / G11–G14 / M1 合并为准
- 禁止把样例仓品牌路径/表名公式写入默认分支

## 文档链接

- [`仓库资源映射-平台能力设计方案-2026-11-06.md`](../../../../02-技术架构/仓库资源映射-平台能力设计方案-2026-11-06.md)
- [`项目资料预处理总线-功能设计-Agent与Map-v0.4-2026-11-09.md`](../../../../02-技术架构/项目资料预处理总线-功能设计-Agent与Map-v0.4-2026-11-09.md)
